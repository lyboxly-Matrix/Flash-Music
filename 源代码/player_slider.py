"""Horizontal player sliders with a full-height hit area and position preview."""

from PySide6.QtCore import QEvent, QPoint, Qt, Signal
from PySide6.QtWidgets import QSlider, QStyle, QStyleOptionSlider, QToolTip


class PlayerSlider(QSlider):
    # Mouse seeking is committed by the existing sliderReleased handler.
    # Only keyboard and wheel seeks need a separate commit signal.
    seekRequested = Signal(int)

    def __init__(self, *, volume=False):
        super().__init__(Qt.Orientation.Horizontal)
        self._volume = volume
        self._grab_offset = 0
        self._last_x = None
        self._wheel_delta = 0
        self.setAccessibleName("音量" if volume else "播放进度")
        self.setSingleStep(2 if volume else 5000)
        self.setPageStep(10 if volume else 30000)
        self.setMinimumHeight(26)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _handle(self, value=None):
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        if value is not None:
            opt.sliderPosition = value
        return self.style().subControlRect(
            QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderHandle, self
        )

    def _at(self, x):
        # The QSS border and handle dimensions differ among themes.
        low, high = self._handle(self.minimum()), self._handle(self.maximum())
        start = min(low.left(), high.left()) + low.width() // 2
        span = max(1, abs(high.left() - low.left()))
        return QStyle.sliderValueFromPosition(
            self.minimum(), self.maximum(), x - start, span, high.left() < low.left()
        )

    def _preview(self, x, value):
        if not self.isEnabled() or self.maximum() <= self.minimum():
            return
        if self._volume:
            text = f"{value}%"
        else:
            minutes, seconds = divmod(value // 1000, 60)
            hours, minutes = divmod(minutes, 60)
            text = f"{minutes}:{seconds:02d}"
            if hours:
                text = f"{hours}:{minutes:02d}:{seconds:02d}"
        x = min(self.width(), max(0, x))
        anchor = QPoint(x - self.fontMetrics().horizontalAdvance(text) // 2, -52)
        QToolTip.showText(self.mapToGlobal(anchor), text, self)

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            x = event.pos().x()
            self._preview(x, self.value() if self.isSliderDown() else self._at(x))
            return True
        return super().event(event)

    def leaveEvent(self, event):
        self._wheel_delta = 0
        if not self.isSliderDown():
            QToolTip.hideText()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self.maximum() <= self.minimum():
            event.ignore()
            return
        x = event.position().toPoint().x()
        handle = self._handle()
        on_thumb = handle.left() <= x <= handle.right()
        self._grab_offset = x - handle.left() - handle.width() // 2 if on_thumb else 0
        self._last_x = x
        self.setSliderDown(True)
        if not on_thumb:
            self.setSliderPosition(self._at(x))
        self._preview(x, self.value())
        event.accept()

    def _drag_to(self, x):
        if x != self._last_x:
            self._last_x = x
            self.setSliderPosition(self._at(x - self._grab_offset))

    def mouseMoveEvent(self, event):
        x = event.position().toPoint().x()
        if self.isSliderDown():
            self._drag_to(x)
            self._preview(x - self._grab_offset, self.value())
        else:
            self._preview(x, self._at(x))
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.isSliderDown():
            event.ignore()
            return
        self._drag_to(event.position().toPoint().x())
        self.setSliderDown(False)
        QToolTip.hideText()
        event.accept()

    def _adjust(self, target):
        if self.isSliderDown():
            return
        old = self.value()
        self.setValue(target)
        if self.value() != old and not self._volume:
            self.seekRequested.emit(self.value())
        self._preview(self._handle().center().x(), self.value())

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Down):
            self._adjust(self.value() - self.singleStep())
        elif key in (Qt.Key.Key_Right, Qt.Key.Key_Up):
            self._adjust(self.value() + self.singleStep())
        elif key in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
            self._adjust(self.value() + (-1 if key == Qt.Key.Key_PageDown else 1) * self.pageStep())
        elif key in (Qt.Key.Key_Home, Qt.Key.Key_End):
            self._adjust(self.minimum() if key == Qt.Key.Key_Home else self.maximum())
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def wheelEvent(self, event):
        # Precision wheels can split a single 120-unit notch over many events.
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta * self._wheel_delta < 0:
            self._wheel_delta = 0
        self._wheel_delta += delta
        steps = int(self._wheel_delta / 120)
        if steps:
            self._wheel_delta -= steps * 120
            self._adjust(self.value() + steps * self.singleStep())
        event.accept()
