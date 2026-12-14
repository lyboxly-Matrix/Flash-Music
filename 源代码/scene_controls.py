"""Compact scene switcher and controls for the floating playlist."""
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QRectF, QPoint, QPointF, Signal
from PySide6.QtGui import (QPainter, QPainterPath, QIcon, QPixmap, QPen, QColor,
                           QImageReader, QLinearGradient, QKeySequence, QShortcut)
from PySide6.QtWidgets import (QWidget, QToolButton, QMenu, QWidgetAction,
                               QGridLayout, QHBoxLayout, QLineEdit, QLabel)

from art_theme import SCENES, THEMES


def symbol(kind, shade="#e8f3fc", size=19):
    icon = QPixmap(size*3, size*3)
    icon.fill(Qt.GlobalColor.transparent)
    p = QPainter(icon)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size/8, size/8)
    pen = QPen(QColor(shade), 1.75)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    if kind == "search":
        p.drawEllipse(QPointF(10,10), 6.7, 6.7)
        p.drawLine(15,15,21,21)
    elif kind == "queue":
        for y in (5,11,17):
            p.drawLine(3,y,13 if y==17 else 20,y)
        p.drawLine(17,15,21,18)
        p.drawLine(21,18,17,21)
    elif kind == "folder":
        line = QPainterPath()
        line.moveTo(2.5,18)
        for x,y in ((2.5,5),(9,5),(12,8),(20,8),(20,10),(6,10),(3,19),(19,19),(22,10),(19,10)):
            line.lineTo(x,y)
        p.drawPath(line)
    elif kind == "add":
        p.drawLine(4,12,20,12)
        p.drawLine(12,4,12,20)
    elif kind == "close":
        p.drawLine(6,6,18,18)
        p.drawLine(6,18,18,6)
    p.end()
    icon.setDevicePixelRatio(3)
    return QIcon(icon)


def tool(parent, kind, tip):
    button = QToolButton(parent)
    button.setObjectName("sceneTool")
    button.setFixedSize(32,32)
    button.setIcon(symbol(kind))
    button.setIconSize(QSize(18,18))
    button.setToolTip(tip)
    button.setAccessibleName(tip)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


class QueueHeader(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("queueHeader")
        row = QHBoxLayout(self)
        row.setContentsMargins(6, 0, 0, 0)
        row.setSpacing(3)
        self.title = QLabel("播放列表")
        self.title.setObjectName("queueTitle")
        self.count = QLabel()
        self.count.setObjectName("queueCount")
        self.search = QLineEdit()
        self.search.setObjectName("queueSearch")
        self.search.setAccessibleName("搜索歌曲或歌手")
        self.search.setPlaceholderText("搜索歌曲或歌手")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(32)
        self.find = tool(self, "search", "搜索歌单  Ctrl+F")
        self.folder = tool(self, "folder", "打开文件夹  Ctrl+O")
        self.add = tool(self, "add", "添加文件  Ctrl+Shift+O")
        row.addWidget(self.title)
        row.addWidget(self.count, 1)
        row.addWidget(self.search, 1)
        for b in (self.find, self.folder, self.add):
            row.addWidget(b)
        self.find.clicked.connect(lambda: self.show_search(self.search.isHidden()))
        self.escape = QShortcut(QKeySequence("Escape"), self.search)
        self.escape.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.escape.activated.connect(lambda: self.show_search(False))
        self.show_search(False)

    def show_search(self, enabled):
        self.search.setVisible(enabled)
        self.title.setVisible(not enabled)
        self.count.setVisible(not enabled)
        self.find.setIcon(symbol("close" if enabled else "search"))
        tip = "退出搜索  Esc" if enabled else "搜索歌单  Ctrl+F"
        self.find.setToolTip(tip)
        self.find.setAccessibleName(tip)
        if enabled:
            self.search.setFocus()
            self.search.selectAll()
        else:
            self.search.clear()


def thumbnail(name):
    width, height = 248, 136
    pix = QPixmap(width, height)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(pix.rect()), 15, 15)
    p.setClipPath(path)
    if name == "original":
        bg = QLinearGradient(0,0,width,height)
        for x, c in ((0,"#183851"),(.48,"#0c162d"),(1,"#361a53")):
            bg.setColorAt(x,QColor(c))
        p.fillRect(pix.rect(),bg)
        for i in range(18):
            wave = QPainterPath()
            wave.moveTo(-8, 55+i*2)
            wave.cubicTo(85, 190-i*4, 136, -40+i*4, 260, 50+i*2)
            p.setPen(QPen(QColor(50+8*i,224-6*i,255,175),1.4))
            p.drawPath(wave)
    else:
        ext = "png"
        reader = QImageReader(str(Path(__file__).resolve().parent/"theme_assets"/f"{name}.{ext}"))
        reader.setScaledSize(QSize(width, height))
        p.drawImage(0,0,reader.read())
    p.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


class ScenePicker(QToolButton):
    chosen = Signal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("scenePicker")
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setIconSize(QSize(58,32))
        self.setFixedSize(168,46)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("切换外观  ·  Alt+→ 下一幅背景")
        self._icons = {}
        self._menu = None
        self.clicked.connect(self.open_gallery)

    def _thumb(self, key):
        if key not in self._icons:
            self._icons[key] = thumbnail(key)
        return self._icons[key]

    def select(self, key):
        self.key = key
        self.setText("  " + THEMES[key][0])
        self.setAccessibleName("外观 " + THEMES[key][0])
        self.setIcon(self._thumb(key))

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#ced8e8"), 1.5))
        p.drawLine(148,25,152,21)
        p.drawLine(152,21,156,25)
        p.end()

    def _build_gallery(self):
        self._menu = menu = QMenu(self)
        menu.setObjectName("sceneGallery")
        panel = QWidget()
        panel.setObjectName("galleryGrid")
        grid = QGridLayout(panel)
        grid.setContentsMargins(10,10,10,10)
        grid.setSpacing(4)
        self._tiles = {}
        for i,key in enumerate((*SCENES, "original")):
            button = QToolButton(panel)
            button.setObjectName("galleryTile")
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setCheckable(True)
            button.setText(THEMES[key][0])
            button.setIcon(self._thumb(key))
            button.setIconSize(QSize(114,62))
            button.setFixedSize(128,98)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, name=key: self._choose(name))
            grid.addWidget(button, i // 4, i % 4)
            self._tiles[key] = button
        action = QWidgetAction(menu)
        action.setDefaultWidget(panel)
        menu.addAction(action)

    def open_gallery(self):
        if self._menu is None:
            self._build_gallery()
        for name, tile in self._tiles.items():
            tile.setChecked(name == self.key)
        point = self.mapToGlobal(QPoint(0, -self._menu.sizeHint().height()-8))
        self._menu.popup(point)

    def _choose(self, key):
        self._menu.close()
        self.chosen.emit(key)

