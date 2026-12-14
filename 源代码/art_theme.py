"""Artwork and audio-reactive rendering for the optional player themes."""
from math import sqrt, sin
from time import monotonic

import numpy as np
from aurora_layer import AuroraLayer
from nebula_layer import NebulaLayer
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QImage, QPen, QPainterPath, QRadialGradient, QCursor
from PySide6.QtWidgets import QWidget


AURORAS = ("aurora", "forest", "coast", "ruby")

NEBULAE = ("tarantula", "carina", "reef", "pillars", "cliffs", "vela", "trio")
SCENES = AURORAS + NEBULAE

THEMES = {
    "tarantula": ("蜘蛛星云", "#a3caff", "#0a101f", "#263552", "#cad9ef"),
    "carina": ("船底座星云", "#ffd097", "#18120e", "#493429", "#e9d5bc"),
    "pillars": ("创生之柱", "#ffcf76", "#0e1322", "#3c3a50", "#ede1cc"),
    "cliffs": ("宇宙悬崖", "#82dfff", "#081423", "#193651", "#d4e6fc"),
    "vela": ("船帆座遗迹", "#f5a1cf", "#150f20", "#422d47", "#efd7eb"),
    "trio": ("三大星云", "#ffc39e", "#191419", "#4b3335", "#f3ded3"),
    "reef": ("宇宙礁", "#ff9ab3", "#140e1d", "#44263e", "#edd0e5"),
    "original": ("原版", "", "", "", ""),
    "aurora": ("极光峡湾", "#55debd", "#08151d", "#1a3840", "#c1dfde"),
    "forest": ("紫夜雪林", "#c08ffd", "#121027", "#302842", "#ebd9fa"),
    "coast": ("碧潮黑沙", "#55debd", "#08151d", "#1a3840", "#c1dfde"),
    "ruby": ("绯光冰湖", "#ec7491", "#160f20", "#402335", "#f5d9e2"),
}


class MusicArtwork(QWidget):
    """Displace the artwork in two dimensions, with a different field per theme."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(145)
        self.theme = "original"
        self.image = QImage()
        self._surface = None
        self._sidebar = None
        self._audio = np.zeros(4, dtype=np.float32)
        self._target = self._audio.copy()
        self._phase = 0.0
        self._clock = monotonic()
        self._swell = np.zeros(4)
        self._beat = 0.0
        self._bass_floor = 0.0
        self._last_signal = 0.0
        self._playing = False
        self.motion = 1.0
        self.setMouseTracking(True)
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._animate)

    def set_theme(self, theme):
        if theme != self.theme:
            self.theme = theme
            self.image = QImage(str(Path(__file__).resolve().parent / "theme_assets" / f"{theme}.png"))
            self._surface = None
            self._beat = 0
            self.update()

    def set_bands(self, bass, mid, high, level):
        if self.motion and self._playing and self.isVisible():
            self._last_signal = monotonic()
            # The bands are relatively normalized by the decoder. Gate them with
            # the absolute level so that quiet tails don't drive full motion.
            self._target[:] = bass, mid, high, level
            np.clip(self._target, 0, 1, out=self._target)
            self._target[:3] *= min(1.0, sqrt(level * 9)) if level > 0 else 0
            self._target[:3] *= self.motion
            if level < 0.008:
                self._target.fill(0)

    def set_motion(self, intensity):
        self.motion = intensity
        if not intensity:
            self._audio.fill(0)
            self._beat = self._bass_floor = 0
            self._swell.fill(0)
            self._timer.stop()
        self.set_playing(self._playing)
        self.update()

    def mouseMoveEvent(self, event):
        if self._sidebar is not None and self.motion:
            self.update()
        super().mouseMoveEvent(event)

    def set_playing(self, playing):
        self._playing = playing
        self._target.fill(0)
        if self.isVisible() and self.motion:
            self._timer.start(33)

    def showEvent(self, event):
        super().showEvent(event)
        if (self._playing or self.theme in SCENES) and self.motion:
            self._timer.start(33)

    def hideEvent(self, event):
        self._timer.stop()
        self._target.fill(0)
        self._audio.fill(0)
        self._swell.fill(0)
        self._beat = 0
        super().hideEvent(event)

    def set_sidebar(self, sidebar):
        self._sidebar = sidebar
        if sidebar is not None:
            sidebar.setParent(self)
            self.position_sidebar()
            sidebar.raise_()

    def meter(self):
        # Use the decoder's envelope, including silence, for the current row.
        return [round(4 + 13*float(v)) for v in self._audio]

    def inset(self):
        return max(22,round(self.width()*.026))

    def position_sidebar(self):
        if self._sidebar is None:
            return
        w, h = self.width(), self.height()
        if w < 690 or h < 285:
            return
        inset = self.inset()
        width = max(322, min(round(w * .303), 470))
        top = min(h - 350, round(h * .05))
        bottom = round(h * .05)
        right_margin = inset if self._sidebar.isHidden() else width + inset*2
        left = self.theme == "pillars"
        side_x = inset if left else w-width-inset
        text_margin = max(12, round(w*.037)-15)
        self.layout().setContentsMargins(right_margin if left else text_margin, 21,
                                        text_margin if left else right_margin, 20)
        if self._sidebar.property("emptyQueue"):
            self._sidebar.setGeometry(side_x,top,width,102)
        else:
            self._sidebar.setGeometry(side_x,top,width,h-top-bottom)

    def resizeEvent(self, event):
        if self.theme not in SCENES:
            self._surface = None
        self.position_sidebar()
        super().resizeEvent(event)

    def _animate(self):
        if monotonic() - self._last_signal > 0.28:
            self._target.fill(0)
        self._audio += (self._target - self._audio) * np.where(self._target > self._audio, 0.47, 0.12)
        bass, mid, _, level = self._audio
        attack = max(0.0, float(bass - self._bass_floor) - 0.07)
        self._beat = max(self._beat * 0.82, attack * min(2.2, level * 13))
        self._bass_floor += (bass - self._bass_floor) * 0.10
        if self.theme in SCENES:
            now = monotonic()
            dt = min(.07, now - self._clock)
            self._clock = now
            # Separate the breathing period from transients in the audio stream.
            self._swell += (self._audio - self._swell) * (1 - np.exp(-dt * 3.6))
            self._phase += dt * (.56 + .29*self.motion + .32*self._swell[1])
            self.update()
            return
    def _frost(self, p, image, crop):
        # Box-filter the actual frame twice, then interpolate it under the panel.
        rect = QRectF(self._sidebar.geometry()).adjusted(.5, .5, -.5, -.5)
        if rect.isEmpty():
            return
        path = QPainterPath()
        path.addRoundedRect(rect, 18, 18)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipPath(path)
        sample = rect.adjusted(-16, -16, 16, 16)
        small = QImage(max(2, int(sample.width()/6)), max(2, int(sample.height()/6)),
                       QImage.Format.Format_RGB32)
        small.fill(QColor(THEMES[self.theme][2]))
        q = QPainter(small)
        q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        sx, sy = crop.width()/self.width(), crop.height()/self.height()
        q.drawImage(QRectF(small.rect()), image,
                    QRectF(crop.x()+sample.x()*sx, crop.y()+sample.y()*sy,
                           sample.width()*sx, sample.height()*sy))
        q.end()
        blurred = small.scaled(max(2, small.width()//4), max(2, small.height()//4),
                               Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        p.drawImage(sample, blurred)
        tint = QColor(THEMES[self.theme][2])
        tint.setAlpha(165 if self.theme in SCENES else 155)
        p.fillPath(path, tint)
        sheen = QLinearGradient(rect.topLeft(), rect.bottomRight())
        sheen.setColorAt(0, QColor(215, 232, 255, 41))
        sheen.setColorAt(.42, QColor(200, 211, 255, 8))
        sheen.setColorAt(1, QColor(106, 164, 189, 23))
        p.fillPath(path, sheen)
        if self.motion:
            spot = QRadialGradient(QPointF(self.mapFromGlobal(QCursor.pos())), 190)
            spot.setColorAt(0, QColor(202, 222, 255, 38))
            spot.setColorAt(1, QColor(202, 222, 255, 0))
            p.fillPath(path, spot)
        p.setClipping(False)
        rim = QLinearGradient(rect.topLeft(), rect.bottomRight())
        rim.setColorAt(0, QColor(217, 247, 255, 160))
        rim.setColorAt(.3, QColor(170, 202, 255, 32))
        edge = QColor(THEMES[self.theme][1]).lighter(145)
        edge.setAlpha(145)
        rim.setColorAt(.67+.19*sin(.69*self._phase), edge)
        rim.setColorAt(1, QColor(210, 223, 255, 38))
        p.setPen(QPen(rim, 1))
        p.drawPath(path)
        p.restore()

    def lighting(self):
        # Follow the low-frequency envelope instead of flashing on every attack.
        return self._phase, float(self._swell[0])

    def _landscape(self):
        if self._surface is None:
            layer = NebulaLayer if self.theme in NEBULAE else AuroraLayer
            self._surface = layer(self.image, self.theme)
        return self._surface.render(self._phase, self.motion, self._swell)

    def paintEvent(self, event):
        painter = QPainter(self)
        w, h = self.width(), self.height()
        _, _, base, _, _ = THEMES[self.theme]
        painter.fillRect(self.rect(), QColor(base or "#0b1220"))
        if self.image.isNull() or not w or not h:
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        image = self._landscape() if self.motion else self.image
        # Preserve sky and reflection at ultrawide aspect ratios.
        scale = max(.82, min(1.18, w / (2*h)))
        cw = min(image.width(), image.height()*w/h/scale)
        ch = min(image.height(), image.width()*h/w*scale)
        if self.theme in ("cliffs", "pillars", "vela", "trio"):
            # Uniform cover, including the very top of the first pillar.
            cw = min(image.width(), image.height()*w/h)
            ch = min(image.height(), image.width()*h/w)
            focus = {"pillars": (.82,0), "cliffs": (.46,.47), "vela": (.47,.46), "trio": (.5,.5)}
            fx,fy = focus[self.theme]
            crop = QRectF((image.width()-cw)*fx, (image.height()-ch)*fy, cw, ch)
        else:
            crop = QRectF((image.width()-cw)*.34, (image.height()-ch)*.54, cw, ch)
        target = QRectF(self.rect())
        if self.theme == "trio" and self._sidebar is not None and self._sidebar.isHidden():
            crop = QRectF(image.rect())
            factor = min(w/image.width(),h/image.height())
            target.setSize(crop.size()*factor)
            target.moveCenter(QRectF(self.rect()).center())
        painter.drawImage(target, image, crop)
        shade = QLinearGradient(0, h * 0.64, 0, h)
        shade.setColorAt(0, QColor(0, 0, 0, 0))
        shade.setColorAt(1, QColor(5, 5, 10, 210))
        painter.fillRect(self.rect(), shade)
        if self._sidebar is not None and self._sidebar.isVisible():
            self._frost(painter, image, crop)
def themed_style(theme):
    _, accent, base, surface, muted = THEMES[theme]
    style = f"""
        QWidget#chromeRoot, QWidget#mainPanel, QStatusBar {{ background: {base}; }}
        QFrame#sidebar {{ background: {base}; border: 1px solid {surface}; }}
        QLabel#titleBarBrand {{ color: #ffffff; }}
        QWidget#artTransport {{ background: {base}; border: none; }}
        QWidget#progressRow {{ background: {base}; }}
        QWidget#artImportBar, QWidget#queueHeader {{ background: transparent; }}
        QLabel#volumeValue, QLabel#queueCount, QLabel#noMatches {{
            color: {muted}; background: transparent; font-size: 12px; }}
        QLabel#queueTitle {{
            font-weight: 600; font-size: 16px; color: #f5f8ff; background: transparent; }}
        QLineEdit#queueSearch {{
            padding: 3px 9px; border-radius: 7px; color: white;
            border: 1px solid rgba(200,227,245,86); background: rgba(2,8,19,105); }}
        QLineEdit#queueSearch:focus {{ border-color: {accent}; }}
        QToolButton#sceneTool, QToolButton#scenePicker {{
            color: #edf2fa; background: transparent; border: 1px solid transparent;
            border-radius: 8px; font-size: 13px; padding: 0px; }}
        QToolButton#scenePicker {{ text-align: left; padding-right: 24px; }}
        QToolButton#sceneTool:checked {{ background: rgba(196,221,245,24); }}
        QToolButton#sceneTool:hover, QToolButton#scenePicker:hover {{
            background: rgba(204,231,255,32); border-color: rgba(200,224,255,50); }}
        QToolButton#sceneTool:pressed, QToolButton#scenePicker:pressed {{
            background: rgba(204,231,255,58); }}
        QMenu#sceneGallery {{ padding: 0; background: {base}; border: 1px solid {surface}; }}
        QWidget#galleryGrid {{ background: {base}; }}
        QToolButton#galleryTile {{ background: transparent; color: #e6edf9;
            padding: 1px; border: 1px solid transparent; border-radius: 9px; }}
        QToolButton#galleryTile:hover {{ background: rgba(211,228,255,32); }}
        QToolButton#galleryTile:checked {{ background: {surface}; border-color: {accent}; }}
        QToolTip {{ background: #132032; color: #f0f5ff; border: 1px solid #374655; padding: 4px; }}
        QListWidget#playlist {{ padding: 0; }}
        QSlider, QWidget#qt_scrollarea_vcontainer {{ background: transparent; }}
        QSlider::groove:horizontal {{ height: 5px; border: none; border-radius: 2px; }}
        QSlider::handle:horizontal {{ width: 13px; margin: -5px 0; border-radius: 7px; }}
        QSlider#volumeSlider::handle:horizontal {{ width: 11px; margin: -4px 0; border-radius: 6px; }}
        QMenuBar#titleMenuBar::item {{ color: #c0d1e0; }}
        QMenuBar#titleMenuBar::item:selected {{background: rgba(225,239,255,25); color:white;}}
        QWidget#titleBar, QLabel#titleBarBrand {{ background: transparent; }}
        QFrame#glassCard {{ background: transparent; border: none; }}
        QLabel#subtitleLabel, QLabel#nowMeta, QLabel#timeLabel {{ color: {muted}; background: transparent; }}
        QLabel#sidebarHeading, QLabel#nowPlaying {{ color: #ffffff; background: transparent; }}
        QLabel#nowPlaying {{ font-size: 32px; }}
        QLabel#nowMeta {{ font-size: 16px; }}
        QPushButton#primaryBtn, QPushButton#ghostBtn {{ background: {surface}; border: 1px solid {surface}; border-radius: 5px; }}
        QPushButton#primaryBtn:hover, QPushButton#ghostBtn:hover {{ border-color: {accent}; }}
        QLabel#timeLabel {{ min-height: 22px; font-size: 16px; }}
        QSlider::groove:horizontal {{ background: {surface}; }}
        QSlider::handle:horizontal {{ background: #f6f1ee; border: 1px solid {accent}; }}
        QSlider::sub-page:horizontal {{ background: {accent}; }}
        QListWidget#playlist {{ background: {base}; }}
    """ + ("""
        QFrame#sidebar, QListWidget#playlist, QLabel#sidebarHeading,
        QFrame#sidebar QLabel#subtitleLabel { background: transparent; border: none; }
        QPushButton#primaryBtn, QPushButton#ghostBtn {
            background: rgba(221,233,255,22); color: #f8faff;
            border: 1px solid rgba(222,236,255,58); border-radius: 9px; padding: 7px 10px; }
        QPushButton#primaryBtn:hover, QPushButton#ghostBtn:hover { background: rgba(221,233,255,44); }
        QPushButton#primaryBtn:pressed, QPushButton#ghostBtn:pressed { background: rgba(185,202,248,66); }
        QSlider::groove:horizontal { background: rgba(195,205,255,44); }
        QScrollBar:vertical {background: transparent; width: 7px;}
        QScrollBar::handle:vertical {background: rgba(224,235,255,85); border-radius: 3px;}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
    """) + ("""
        QSlider::sub-page:horizontal {background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #48bacc,stop:0.47 #5fedc2,stop:0.8 #a2f5b1,stop:1 #dcffed);}
        QLabel#nowPlaying {font-size: 36px; font-weight: 600;}
        QLabel#nowMeta {font-size: 16px;}
        QSlider, QLabel#titleBarBrand {background: transparent;}
        QWidget#titleBar {background: #08151d;}
        QMenuBar#titleMenuBar::item {color: #c0dbe0;}
        QMenuBar#titleMenuBar::item:selected {background: rgba(92,218,188,43);color:white;}
        QMenu::item:selected {background: #1a534f;}

    """ if theme in SCENES else "")

    if theme == "forest":
        style = (style.replace("#48bacc", "#8477dd").replace("#5fedc2", "#c28aed")
                 .replace("#a2f5b1", "#f7a7e0").replace("#dcffed", "#ffdfef")
                 .replace("#08151d", base).replace("#1a534f", "#493366"))
    if theme == "ruby":
        style = (style.replace("#48bacc", "#9277cc").replace("#5fedc2", "#ef6084")
                 .replace("#a2f5b1", "#ff9a91").replace("#dcffed", "#ffdfca")
                 .replace("#08151d", base).replace("#1a534f", "#643044"))
    if theme in NEBULAE:
        start, end = {"tarantula": ("#6a91fa","#f5ccb4"), "carina": ("#e38c56","#bdece1"),
                      "pillars": ("#659dfa","#ffedb1"), "cliffs": ("#607eff","#ffc07c"),
                      "vela": ("#7abaff","#fc937e"), "trio": ("#cb7486","#ffe8bf"),
                      "reef": ("#548cff","#ffba83")}[theme]
        for old, new in zip(("#48bacc","#5fedc2","#a2f5b1","#dcffed","#08151d","#1a534f"),
                            (start,accent,end,muted,base,surface)):
            style = style.replace(old,new)
    return style
