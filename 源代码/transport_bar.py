# -*- coding: utf-8 -*-
"""Flash Music — control bar with deterministic, overlap-free layout.

Transport group (fixed-size buttons, fixed spacing) is always exactly centred.
Volume block sits at the right: the slider shrinks first (down to SLIDER_MIN),
then hides, leaving only the volume icon.  minimumSizeHint() guarantees the
transport group + volume icon always fit.
"""

from __future__ import annotations

from typing import Sequence
from math import sin

from PySide6.QtCore import QRect, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QRadialGradient, QColor
from PySide6.QtWidgets import QFrame, QSizePolicy, QWidget, QLabel
from scene_controls import ScenePicker, tool


class TransportBar(QFrame):
    MARGIN = 18
    SPACING = 20
    GAP = 16           # transport <-> volume block
    VOL_GAP = 8        # volume icon <-> slider
    SLIDER_MIN = 70
    SLIDER_MAX = 150
    HEIGHT = 84

    def __init__(self, buttons: Sequence[QWidget], vol_btn: QWidget, slider: QWidget,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("playerBar")
        self.setFixedHeight(self.HEIGHT)
        self.buttons = list(buttons)
        self._art = False
        self.picker = ScenePicker(self)
        self.toggle_queue = tool(self, "queue", "显示或隐藏歌单  Ctrl+L")
        self.toggle_queue.setCheckable(True)
        self.percent = QLabel(self)
        self.percent.setObjectName("volumeValue")
        self.percent.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.percent.setText(f"{slider.value()}%")
        slider.valueChanged.connect(lambda v: self.percent.setText(f"{v}%"))
        self.picker.hide()
        self.toggle_queue.hide()
        self.percent.hide()
        self._light = None
        self.vol_btn = vol_btn
        self.slider = slider
        for w in self.buttons + [vol_btn, slider]:
            w.setParent(self)
            w.show()
        for w in self.buttons + [vol_btn]:
            w.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._slider_h = max(22, slider.sizeHint().height())
        self.setMinimumWidth(self.minimumSizeHint().width())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    # geometry helpers --------------------------------------------------------
    def transport_width(self) -> int:
        return sum(b.width() for b in self.buttons) + self.SPACING * (len(self.buttons) - 1)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        side = self.GAP + self.vol_btn.width()
        return QSize(2 * self.MARGIN + self.transport_width() + 2 * side, self.HEIGHT)

    def sizeHint(self) -> QSize:  # noqa: N802
        side = self.GAP + self.vol_btn.width() + self.VOL_GAP + self.SLIDER_MAX
        return QSize(2 * self.MARGIN + self.transport_width() + 2 * side, self.HEIGHT)

    def transport_rect(self) -> QRect:
        b0, b1 = self.buttons[0], self.buttons[-1]
        return QRect(b0.x(), 0, b1.x() + b1.width() - b0.x(), self.height())

    def layout_items(self) -> list[QWidget]:
        return self.buttons + [self.vol_btn, self.slider, self.picker, self.percent, self.toggle_queue]

    def set_light(self, phase, beat):
        self._light = phase
        self._beat = beat
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._light is not None:
            p = QPainter(self)
            p.scale(1, .36)
            palette = {"#a3caff": ("#436eac","#738dcc","#8d5852"),
                       "#ffd097": ("#cd7635","#ac7136","#468885"),
                       "#ffcf76": ("#4368ac","#cb8840","#ab8253"),
                       "#82dfff": ("#4768ad","#3c94bc","#bf773e"),
                       "#f5a1cf": ("#448ec9","#ab618f","#ae557b"),
                       "#ffc39e": ("#a25856","#b77656","#9b454e"),
                       "#ff9ab3": ("#495ace","#c04e68","#754b97"),
                       "#ec7491": ("#90436f", "#c24f63", "#505a9e"),
                       "#c08ffd": ("#6348ae", "#b14db0", "#5e63ae")}
            colors = palette.get(self.buttons[2].property("artAccent"), ("#1a799d", "#299d88", "#3e74a1"))
            for x, color in zip((.24, .48, .78), colors):
                tint = QColor(color)
                tint.setAlpha(int(44 + 50 * self._beat))
                glow = QRadialGradient(self.width() * (x + .12*sin(self._light + x*6)),
                                       self.height() * 2.7, min(self.width() * .28, self.height()*2.65))
                glow.setColorAt(0, tint)
                tint.setAlpha(0)
                glow.setColorAt(1, tint)
                p.fillRect(0, 0, self.width(), self.height()*3, glow)
            p.end()

    def set_appearance(self, theme: str) -> None:
        self._art = theme != "original"
        if self._art:
            self.picker.select(theme)
        self.picker.setVisible(self._art)
        self.toggle_queue.setVisible(self._art)
        self.percent.setVisible(self._art)
        self.setFixedHeight(83 if self._art else self.HEIGHT)
        self.relayout()

    # layout ------------------------------------------------------------------
    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self.relayout()

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self.relayout()

    def relayout(self) -> None:
        W, H = self.width(), self.height()
        if self._art:
            inset = max(28, round(W * .037))
            gap = max(14, min(36, round(W*.021)))
            center_width = sum(b.width() for b in self.buttons) + gap*4
            x = (W - center_width) // 2
            for button in self.buttons:
                button.move(x, (H - button.height()) // 2)
                x += button.width() + gap
            self.picker.move(inset - 6, (H-self.picker.height())//2)
            right = W - inset
            if not self.toggle_queue.isHidden():
                self.toggle_queue.move(right-29, (H-32)//2)
                right -= 48
            self.percent.setGeometry(right-40, (H-24)//2, 40, 24)
            slider_w = min(132, max(80, round(W*.098)))
            left = right - 49 - slider_w
            self.slider.setGeometry(left, (H-self._slider_h)//2, slider_w, self._slider_h)
            self.vol_btn.move(left - self.vol_btn.width()-6, (H-self.vol_btn.height())//2)
            self.slider.show()
            return
        tw = self.transport_width()
        vw = self.vol_btn.width()
        x0 = (W - tw) // 2
        # only below minimum width: slide left rather than overlap the icon
        x0 = max(self.MARGIN, min(x0, W - self.MARGIN - vw - self.GAP - tw))
        x = x0
        for b in self.buttons:
            b.move(x, (H - b.height()) // 2)
            x += b.width() + self.SPACING
        right_start = x0 + tw + self.GAP
        avail = W - self.MARGIN - right_start - vw - self.VOL_GAP
        slider_w = min(self.SLIDER_MAX, avail)
        if slider_w >= self.SLIDER_MIN:
            sx = W - self.MARGIN - slider_w
            self.slider.setGeometry(sx, (H - self._slider_h) // 2, slider_w, self._slider_h)
            self.slider.setVisible(True)
            self.vol_btn.move(sx - self.VOL_GAP - vw, (H - self.vol_btn.height()) // 2)
        else:
            self.slider.setVisible(False)
            self.vol_btn.move(W - self.MARGIN - vw, (H - self.vol_btn.height()) // 2)
