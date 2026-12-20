"""Shared widgets and theme tokens."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)
from .art import graphic, icon, CYAN


def label(text, role="", wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(role)
    w.setWordWrap(wrap)
    return w


def symbol(key, size=20, color="#b4c0cc"):
    w = QLabel()
    w.setPixmap(graphic(key, size, color))
    w.setFixedSize(size, size)
    return w


def button(title, fn, key=None, role=""):
    b = QPushButton(title)
    b.setCursor(Qt.PointingHandCursor)
    b.setObjectName(role)
    if key:
        b.setIcon(icon(key, "#082124" if role == "accent" else CYAN if role == "link" else "#c2cdd8"))
        b.setIconSize(QSize(18, 18))
    b.clicked.connect(lambda: fn())
    return b


def layout(parent=None, pad=0, gap=12, horizontal=False):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    box.setSpacing(gap)
    box.setContentsMargins(*((pad,) * 4 if type(pad) is int else pad))
    return box


def row(*items, pad=0, gap=10):
    box = layout(pad=pad, gap=gap, horizontal=True)
    for item in items:
        if item is None:
            box.addStretch()
        elif isinstance(item, QWidget):
            box.addWidget(item)
        else:
            box.addLayout(item)
    return box


def panel(parent, stretch=0, pad=20, gap=14):
    widget = QFrame()
    widget.setObjectName("panel")
    parent.addWidget(widget, stretch)
    return layout(widget, pad, gap)


def divider(parent):
    line = QFrame()
    line.setObjectName("rule")
    line.setFixedHeight(1)
    parent.addWidget(line)


def scrolling(parent, stretch=1):
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    inner = QWidget()
    scroll.setWidget(inner)
    parent.addWidget(scroll, stretch)
    return layout(inner, (0, 0, 10, 0), 10)


class Choice(QComboBox):
    def __init__(self):
        super().__init__()
        self.arrow = graphic("down", 15)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.drawPixmap(self.width() - 21, (self.height() - 15) // 2, self.arrow)
        painter.end()

    def wheelEvent(self, e):
        e.ignore()


def theme(name):
    bg, side, card, raised, line, muted = {
        "Graphite": ("#101319", "#14181f", "#181d25", "#212832", "#2b333e", "#a0adbd"),
        "Midnight": ("#0a1021", "#11182c", "#151e33", "#1e2c45", "#2c3d57", "#afbed7"),
        "High contrast": ("#000000", "#080808", "#101010", "#181818", "#647078", "#e3eaf1"),
    }[name]
    return f"""
    QWidget {{color:#eef3fa; font:14px 'Segoe UI'; background:transparent;}}
    QMainWindow, QWidget#main, QToolTip {{background:{bg};}}
    QFrame#rail {{background:{side}; border-right:1px solid {line};}}
    QFrame#panel {{background:{card};border:1px solid {line};border-radius:14px;}}
    QFrame#rule {{background:{line};}}
    QLabel#brand {{font-size:23px; font-weight:700;}}
    QLabel#title {{font-size:30px;font-weight:700;}}
    QLabel#heading {{font-size:16px;font-weight:600;}}
    QLabel#metric {{font-size:19px;font-weight:600;}}
    QLabel#text {{font-weight:600;}}
    QLabel#muted {{color:{muted};}}
    QLabel#small {{color:{muted};font-size:12px;}}
    QLabel#overline {{color:{muted};font-size:11px;font-weight:700;letter-spacing:1.4px;}}
    QLabel#cyan {{color:{CYAN};font-weight:600;}}
    QLabel#badge {{color:{CYAN}; font-size:13px;font-weight:600;padding:7px 13px;
                    background:#123334;border:1px solid #225055;border-radius:15px;}}
    QLabel#key {{font-size:12px;padding:4px 9px;border:1px solid {line};border-radius:5px;background:{raised};}}
    QLabel#alert {{color:#ffce90;background:#30251a;padding:9px 12px;border-radius:7px;}}
    QPushButton, QComboBox {{border:1px solid {line};background:{raised};border-radius:8px;
                            min-height:22px;padding:8px 14px;font-weight:600;}}
    QPushButton:hover,QComboBox:hover {{border-color:#57727f;background:#293442;}}
    QPushButton:pressed {{background:#304351;}}
    QPushButton#accent {{background:{CYAN};color:#082124;border-color:{CYAN};}}
    QPushButton#accent:hover {{background:#86efec;}}
    QPushButton:disabled,QPushButton#accent:disabled,QComboBox:disabled {{background:{card};border-color:{line};color:#768390;}}
    QPushButton#nav {{background:transparent;border:none;color:{muted};text-align:left;padding:11px 14px;font-size:15px;}}
    QPushButton#nav:hover {{background:{raised};color:white;}}
    QPushButton#nav:checked {{background:#163539;color:{CYAN};}}
    QPushButton#link {{background:transparent;border:none;color:{CYAN};padding:5px 2px;}}
    QPushButton#link:hover {{color:white;}}
    QPushButton:focus, QComboBox:focus, QCheckBox:focus, QSlider:focus {{outline:none;border:1px solid {CYAN};}}
    QComboBox {{padding:5px 12px;font-weight:400;min-width:118px;}}
    QComboBox::drop-down {{border:none;width:24px;}}
    QComboBox QAbstractItemView {{background:{raised};color:white;selection-background-color:#225055;
                                padding:5px;outline:none;}}
    QCheckBox {{spacing:8px;font-size:13px;}}
    QCheckBox::indicator {{width:15px;height:15px;border:1px solid #58677a;border-radius:5px;background:{side};}}
    QCheckBox::indicator:checked {{background:{CYAN};border:3px solid #246567;width:11px;height:11px;}}
    QSlider::groove:horizontal {{height:4px;border-radius:2px;background:{line};}}
    QSlider::sub-page:horizontal {{background:{CYAN};border-radius:2px;}}
    QSlider::handle:horizontal {{width:14px;margin:-5px 0;background:#ddffff;border-radius:7px;}}
    QScrollArea {{border:none;}}
    QScrollBar:vertical {{background:transparent;width:6px;margin:0;}}
    QScrollBar::handle:vertical {{background:#465464;border-radius:3px;min-height:36px;}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
    QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {{background:none;}}
    QPlainTextEdit {{background:{side};padding:10px;border:1px solid {line};border-radius:8px;
                    font:13px 'Consolas';color:#ccdae8;}}
    """
