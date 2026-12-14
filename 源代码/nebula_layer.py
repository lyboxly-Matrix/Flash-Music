"""Illumination moving through a fixed astronomical mosaic. Never resample stars in time."""
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PIL import Image, ImageFilter


class NebulaLayer:
    def __init__(self, photo, theme):
        self.plate = photo.convertToFormat(QImage.Format_RGB32)
        thumb = photo.scaledToWidth(288, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGBA8888)
        size = (thumb.width(), thumb.height())
        rgb = Image.frombytes("RGBA", size, bytes(thumb.constBits())).convert("RGB")
        # Reject isolated bright points. Keep only extended emission for the moving light.
        gas = rgb.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
        # Integrate three moving layers of translucent gas over fixed stellar detail.
        color = np.asarray(gas, dtype=np.float32)
        strength = np.max(color, axis=2)
        self.density = np.clip((strength-10)/67,0,1)**.8
        self.color = np.clip(color*1.32+38,0,255)
        y,x = np.mgrid[:size[1],:size[0]].astype(np.float32)
        x /= size[0]
        y /= size[1]
        across = None
        if theme == "pillars":
            a = .32*x-.53*y+.028*np.sin(12*x+4*y)
            b, across = 15*x+7*y, .55*x+.26*y
        elif theme == "cliffs":
            edge = y-.42-.085*np.sin(5*x-.5)-.04*np.cos(15*x)
            a = -.52*edge+.08*x
            b, across = 13*x+3*edge, .63*x+.08*y
            self.density *= .18+.82*np.clip(3*edge+.68,0,1)
        elif theme == "vela":
            a = .54*x+.32*y+.061*np.sin(7*y-4*x)
            b, across = 17*y-9*x, .57*y-.35*x
        elif theme == "trio":
            a = .69*x+.046*np.sin(8*x+5*y)
            b, across = 8*y+5*x, .36*y-.06*x
        elif theme == "tarantula":
            # Light fans out from the central young star cluster.
            a = np.hypot(x-.57, .62*(y-.53))
            b = np.arctan2(y-.53, x-.57)*3
        elif theme == "carina":
            a = .58*x-.28*y+.044*np.sin(11*x+6*y)
            b = 9*x+12*y
        else:
            a = .38*y+.08*np.sin(6*x-2*y)
            b = 4*np.arctan2(y-.43,x-.49)
        if theme in ("tarantula", "reef"):
            self.density *= np.clip(np.hypot(x-(.57 if theme=="tarantula" else .49),
                                              y-(.53 if theme=="tarantula" else .43))*24,0,1)
        # Turbulence at several scales in local coordinates along the cloud.
        rng = np.random.default_rng(7301)
        self.layers = []
        for z, speed in enumerate((.62, 1., 1.52)):
            u = (a + .019*np.sin(b+7*a+z) + .008*np.cos(3*b-12*a))*size[0]
            if across is not None:
                v = across*size[0]
            elif theme == "carina":
                v = (x*.26+y*.48)*size[0]
            else:
                v = b * (256/(2*np.pi*(3 if theme=="tarantula" else 4)))
            v = v + 6*np.sin(20*a+2*b+z)
            # Periodic, seeded fractal density field. Cubic interpolation avoids grid edges.
            field = np.zeros((256,512),np.float32)
            for n,weight in ((8,1.),(16,.64),(32,.35),(64,.19),(128,.09)):
                noise = rng.standard_normal((n,n*2)).astype(np.float32)
                tile = Image.fromarray(np.tile(noise,(3,3))).resize((1536,768),Image.Resampling.BICUBIC)
                field += weight*np.asarray(tile)[256:512,512:1024]
            field = (field-field.mean())/field.std()
            self.layers.append((field,u+z*121,v+z*53,speed))
        self.path = 24*a+.53*np.sin(b+5*a)
        self.cross = b
        self.last = None

    def render(self, t, motion, bands):
        bass, mid, treble, _ = map(float, bands)
        key = (t, motion, bass, mid, treble)
        if key == self.last:
            return self.frame
        if not motion:
            return self.plate
        t *= .65+.35*motion
        depth = np.zeros_like(self.path)
        for i,(field,u,v,speed) in enumerate(self.layers):
            # A steady current with slower transverse eddies. Stars never enter this sampler.
            x = u - (7.2*speed*t) + (2.1+mid)*np.sin(self.cross+.65*t+i)
            y = v + 3.3*np.sin(self.path*.54-.61*t+i)+1.7*np.cos(self.cross+t*.4)
            ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
            dx, dy = x-ix.astype(np.float32), y-iy.astype(np.float32)
            x0,x1,y0,y1 = ix&511,(ix+1)&511,iy&255,(iy+1)&255
            top = field[y0,x0]*(1-dx)+field[y0,x1]*dx
            bottom = field[y1,x0]*(1-dx)+field[y1,x1]*dx
            depth += ((1-dy)*top+dy*bottom)*(.57,.39,.26)[i]
        wave = np.cos(self.path-1.22*t+.72*np.sin(self.cross-.37*t))
        radiance = np.tanh(depth*1.21+wave*.7)
        # Premultiplied emission and extinction in one paint pass.
        opacity = self.density*np.clip((.33+.13*abs(radiance))*motion+.12*bass,0,.72)
        light = np.clip(.64+.59*radiance+.17*mid+.15*treble,0,1.26)
        rgba = np.empty((*opacity.shape,4),np.uint8)
        rgba[:,:,3] = opacity*255
        rgba[:,:,:3] = np.minimum(255,self.color*light[:,:,None])*opacity[:,:,None]
        glow = QImage(rgba.data,rgba.shape[1],rgba.shape[0],QImage.Format_RGBA8888_Premultiplied)
        frame = self.plate.copy()
        with QPainter(frame) as painter:
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawImage(frame.rect(),glow)
        self.frame, self.last = frame, key
        return frame
