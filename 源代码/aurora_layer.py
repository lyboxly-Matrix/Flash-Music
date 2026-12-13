"""Fixed photographic plate plus a separate, animated auroral emission field."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter, ImageChops
from PySide6.QtCore import QRect
from PySide6.QtGui import QImage, QPainter

# Conservative silhouettes in source coordinates. Never use the window crop as
# the horizon: otherwise resizing can put light on the mountains and trees.
_SKY = {
    "aurora": ([0, .06, .11, .16, .22, .26, .31, .36, .41, .46, .52, .58, .65, .76, 1],
               [.39, .38, .35, .43, .47, .51, .54, .58, .63, .59, .55, .54, .50, .43, .32]),
    "forest": ([0, .1, .13, .15, .19, .22, .26, .33, .42, .58, .74, .85, .89, 1],
               [0, 0, .39, .42, .49, .57, .60, .65, .63, .62, .59, .50, .33, 0]),
    "coast": ([0, .08, .11, .155, .19, .23, .28, .32, .74, .81, .88, 1],
              [.55, .49, .42, .39, .48, .5, .54, .64, .64, .58, .55, .56]),
    "ruby": ([0, .26, .42, .58, .72, 1], [.62, .605, .59, .57, .59, .625]),
}


def _ease(value):
    t = np.clip(value, 0, 1)
    return t*t*(3 - 2*t)


def _sky_mask(theme, u, v):
    return _ease((np.interp(u, *_SKY[theme]) - v) / .078)


def _separate(image, theme):
    """Extract coloured emission, rejecting point sources before resampling."""
    rgb = image.convert('RGB')
    # Morphological opening removes star cores, without dragging white points
    # into the moving rays. A slight blur keeps the fine grain on the plate.
    smooth = rgb.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    field = np.array(smooth.filter(ImageFilter.GaussianBlur(1.15)), dtype=np.float32)
    r, g, b = field.transpose(2, 0, 1)
    if theme == "ruby":
        excess = np.minimum(r - 48, 1.4*(r - .52*b - 16))
    elif theme == "forest":
        excess = np.minimum(.8*r + .2*b - 58, r - .45*g - 16)
    else:
        excess = np.minimum(g - 36, 1.55*(g - .48*b - 12))
    # Separate the additive colour above the local sky floor. Subtracting
    # the same light at rest must leave a monotonically shaded sky plate.
    h, w = excess.shape
    u = np.arange(w, dtype=np.float32) / w
    v = np.arange(h, dtype=np.float32)[:, None] * (.68 / h)
    weight = np.maximum(excess, 0) / np.maximum(field.max(axis=2), 1)
    weight *= _sky_mask(theme, u, v)
    if theme == "forest":
        weight *= _ease((v - .08) / .24)
    light = field * (.84*weight)[:,:,None]
    return Image.fromarray(light.astype(np.uint8)).convert("RGBX")


class AuroraLayer:
    """Only the star-free light texture reaches the moving mesh."""

    def __init__(self, photo, theme):
        self.theme = theme
        width = photo.width()
        bottom = round(photo.height() * .68)
        self.rect = QRect(0, 0, width, bottom)
        self.plate = photo.convertToFormat(QImage.Format.Format_RGB32)
        region = self.plate.copy(self.rect).convertToFormat(QImage.Format.Format_RGBX8888)
        original = Image.frombytes('RGBX', (width, bottom), bytes(region.constBits()))
        small = original.resize((960, round(960*bottom/width)), Image.Resampling.BOX)
        self.source = _separate(small, theme)
        sw, sh = self.source.size
        # Subtract once in source space. The native resolution residual includes
        # every star, even those seen through a bright band of light.
        emitted = self.source.resize((width, bottom), Image.Resampling.BILINEAR)
        fixed = np.frombuffer(self.plate.bits(), np.uint8).reshape(photo.height(), width, 4)[:bottom]
        light = np.asarray(emitted)[:, :, 2::-1]
        fixed[:, :, :3] -= np.minimum(fixed[:, :, :3], light)
        # The high frequency star detail stays in the native plate. Adding
        # light through it keeps stars anchored without pinholes in bright rays.
        xs = np.linspace(0, sw, 48, dtype=int)
        ys = np.linspace(0, sh, 15, dtype=int)
        self.boxes = [(int(x),int(y),int(xx),int(yy)) for y,yy in zip(ys,ys[1:])
                      for x,xx in zip(xs,xs[1:])]
        self.u, self.v = np.meshgrid(xs/sw, ys/sh)
        u, v = self.u, self.v
        self.mask = _sky_mask(theme, u, .68*v+.045)
        self.mask *= _ease(np.minimum(u, 1-u)*8)
        self.vertical = self.mask * _ease(v*5) * _ease((1-v)*6)
        self.a = np.linspace(0, 1, 480, dtype=np.float32)[None,:]
        self.b = np.linspace(0, 1, 100, dtype=np.float32)[:,None]
        self.lut = [min(255, i*2) for i in range(256)]*3 + [255]*256
        self._last = None
        self._frame = None

    def _curtain(self, t, motion, bass, mid):
        u, v = self.u, self.v
        # Slowly travelling folds with a quieter, counter-moving upper edge.
        # Projected ray direction varies across the four photographs.
        lean = {"forest": .16, "ruby": -.09, "coast": .24, "aurora": -.045}[self.theme]
        along = u + lean*(v-.5)
        bend = np.sin(7.3*along + .85*v - .48*t)
        fold = 13*along - .72*t + 1.24*bend + .42*np.sin(5*v + .31*t)
        drift = .78*np.sin(fold) + .22*np.sin(26*along + .45*t + bend)
        dx = self.mask * (.026*motion + .012*mid) * drift
        dy = self.vertical * (.059*motion + .022*bass) * (
            .72*np.sin(10*along - .54*t + .65*bend) + .28*np.cos(fold + 3*v + .27*t))
        sw, sh = self.source.size
        xy = np.stack(((u+dx)*sw, (v+dy)*sh),axis=-1)
        quads = np.concatenate((xy[:-1,:-1],xy[1:,:-1],xy[1:,1:],xy[:-1,1:]),axis=2)
        mesh = list(zip(self.boxes, quads.reshape(-1,8).tolist()))
        return self.source.transform(self.source.size, Image.Transform.MESH, mesh,
                                     Image.Resampling.BILINEAR)

    def render(self, t, motion, bands):
        key = (t, motion, *bands)
        if key == self._last:
            return self._frame
        bass, mid, high, _ = map(float, bands)
        curtain = self._curtain(t, motion, bass, mid)
        # Independent radiance waves. No sampling of the photo or star field.
        a, b = self.a, self.b
        path = a + .018*np.sin(9*a + 3*b - .7*t) + .031*b
        crest = (.5+.5*np.cos(16*path + 1.24*np.sin(6*a-.43*t) - 1.25*t))**2
        filaments = (.5+.5*np.cos(216*path + 3*np.sin(35*path+.48*t) - 1.9*t))**3
        gain = 1 - .22*motion + crest*(.48*motion + .29*mid)
        gain += (.25+.75*crest)*filaments*(.26*motion + .36*high)
        # Multiply the isolated layer in fixed point, with headroom for highlights.
        shade = Image.fromarray(np.clip(gain*128, 0, 255).astype(np.uint8))
        shade = shade.resize(curtain.size, Image.Resampling.BILINEAR)
        rgba = ImageChops.multiply(curtain, shade.convert("RGBX")).point(self.lut).tobytes()
        glow = QImage(rgba, curtain.width, curtain.height, curtain.width*4,
                      QImage.Format.Format_RGBX8888)
        frame = self.plate.copy()
        p = QPainter(frame)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        p.drawImage(self.rect, glow)
        p.end()
        self._frame, self._last = frame, key
        return frame
