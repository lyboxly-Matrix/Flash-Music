# -*- coding: utf-8 -*-
"""Flash Music — frameless dark title bar (drag / min / max / close)."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMenuBar,
    QPushButton,
    QSizePolicy,
    QWidget,
)


class _PulseMark(QWidget):
    """A single continuous waveform with a lightning-shaped centre."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.setStyleSheet("background: transparent;")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.color = QColor("#67e8f9")

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(self.color, 2.25)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        wave = QPainterPath(QPointF(1.5, 13.5))
        for x, y in ((4, 13.5), (6, 8.5), (8, 17), (13, 3),
                     (11.5, 12.5), (16, 10), (14, 21), (19, 10.5), (22.5, 10.5)):
            wave.lineTo(x, y)
        painter.drawPath(wave)


class _Feedback(QWidget):
    """Use only leftover title-bar space, regardless of message length."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.message = ""
        self.setStyleSheet("background: transparent;")
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event) -> None:  # noqa: N802
        if not self.message:
            return
        painter = QPainter(self)
        painter.setPen(QColor("#cdd7e6"))
        rect = self.rect().adjusted(10, 0, -10, 0)
        text = painter.fontMetrics().elidedText(
            self.message, Qt.TextElideMode.ElideRight, max(0, rect.width())
        )
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


class _WindowButton(QPushButton):
    def __init__(self, symbol: str, label: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("winBtnClose" if symbol == "close" else "winBtn")
        self.setFixedSize(42, 32)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.set_symbol(symbol, label)

    def set_symbol(self, symbol: str, label: str) -> None:
        self.symbol = symbol
        self.setToolTip(label)
        self.setAccessibleName(label)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        color = "#ffffff" if self.underMouse() or self.isDown() else "#c3cfdf"
        painter.setPen(QPen(QColor(color), 1.25))
        if self.symbol == "minimize":
            painter.drawLine(QPointF(-5, 0), QPointF(5, 0))
        elif self.symbol == "maximize":
            painter.drawRoundedRect(QRectF(-5, -5, 10, 10), 1, 1)
        elif self.symbol == "restore":
            painter.drawRoundedRect(QRectF(-5, -2.5, 7.5, 7.5), 1, 1)
            back = QPainterPath(QPointF(-2.5, -2.5))
            back.lineTo(-2.5, -5)
            back.lineTo(5, -5)
            back.lineTo(5, 2.5)
            back.lineTo(2.5, 2.5)
            painter.drawPath(back)
        elif self.symbol == "close":
            painter.drawLine(QPointF(-5, -5), QPointF(5, 5))
            painter.drawLine(QPointF(5, -5), QPointF(-5, 5))


class TitleBar(QWidget):
    """Frameless chrome shared by the classic and artwork layouts."""

    minimize_requested = Signal()
    maximize_requested = Signal()
    close_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setFixedHeight(44)
        self._drag_pos: Optional[QPoint] = None
        self._restore_press: Optional[QPoint] = None
        self._window = parent

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 8, 0)
        lay.setSpacing(2)

        self._mark = _PulseMark(self)
        lay.addWidget(self._mark)
        lay.addSpacing(5)
        self.lbl_brand = QLabel("Flash Music")
        self.lbl_brand.setObjectName("titleBarBrand")
        self.lbl_brand.setToolTip("Flash Music")
        self.lbl_brand.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(self.lbl_brand)
        lay.addSpacing(6)

        self.menu_bar = QMenuBar(self)
        self.menu_bar.setObjectName("titleMenuBar")
        self.menu_bar.setNativeMenuBar(False)
        self.menu_bar.setSizePolicy(
            QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed
        )
        lay.addWidget(self.menu_bar, 0, Qt.AlignmentFlag.AlignVCenter)

        self._feedback = _Feedback(self)
        lay.addWidget(self._feedback, 1)

        self.btn_min = _WindowButton("minimize", "最小化", self)
        self.btn_min.clicked.connect(self.minimize_requested.emit)

        self.btn_max = _WindowButton("maximize", "最大化", self)
        self.btn_max.clicked.connect(self.maximize_requested.emit)

        self.btn_close = _WindowButton("close", "关闭", self)
        self.btn_close.clicked.connect(self.close_requested.emit)

        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_max)
        lay.addWidget(self.btn_close)

    def set_accent(self, hex_color: str) -> None:
        color = QColor(hex_color or "#67e8f9")
        self._mark.color = color if color.isValid() else QColor("#67e8f9")
        self._mark.update()

    def set_feedback(self, message: str) -> None:
        text = " ".join((message or "").splitlines()).strip()
        self._feedback.message = text
        self._feedback.setToolTip(text)
        self._feedback.setAccessibleName(text)
        self._feedback.update()

    def set_maximized_state(self, maximized: bool) -> None:
        if maximized:
            self.btn_max.set_symbol("restore", "还原")
        else:
            self.btn_max.set_symbol("maximize", "最大化")

    def _host(self) -> Optional[QWidget]:
        w = self.window()
        return w if w is not None else self._window

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            # Don't start drag from menu / window buttons
            child = self.childAt(event.position().toPoint())
            if isinstance(child, (QPushButton, QMenuBar)) or (
                child is not None and child.parent() is self.menu_bar
            ):
                super().mousePressEvent(event)
                return
            host = self._host()
            if host is not None:
                self._restore_press = event.globalPosition().toPoint() if host.isMaximized() else None
                self._drag_pos = (
                    event.globalPosition().toPoint() - host.frameGeometry().topLeft()
                )
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self._drag_pos is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            host = self._host()
            if host is not None:
                pointer = event.globalPosition().toPoint()
                if host.isMaximized():
                    if self._restore_press is None:
                        return
                    if (pointer - self._restore_press).manhattanLength() < QApplication.startDragDistance():
                        return
                    ratio = self._drag_pos.x() / max(1, host.width())
                    host.showNormal()
                    self._drag_pos.setX(round(host.width() * ratio))
                    self._restore_press = None
                host.move(pointer - self._drag_pos)
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._drag_pos = None
        self._restore_press = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if not isinstance(child, (QPushButton, QMenuBar)):
                self.maximize_requested.emit()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)
