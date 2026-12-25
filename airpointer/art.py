"""Original scalable outline icons, gesture illustrations and viewfinder."""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QIcon, QImage, QPainter, QPen, QPixmap,
                           QRadialGradient)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QWidget
from .config import MIN_AREA_SPAN
from .tracking import EDGES

CYAN = "#59e4e0"
PATHS = {
    "dashboard": "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    "studio": "M7 13V5a1.5 1.5 0 013 0v6-8a1.5 1.5 0 013 0v8-6a1.5 1.5 0 013 0v7-4a1.5 1.5 0 013 0v7q0 7-6 7h-1q-3 0-5-3l-4-6q-1-3 2-2z",
    "calibrate": "M3 9V4h5 M16 4h5v5 M21 15v5h-5 M8 20H3v-5 M12 8v8 M8 12h8",
    "settings": "M3 6h5 M12 6h9 M3 12h11 M18 12h3 M3 18h3 M10 18h11 M8 4v4h4V4z M14 10v4h4v-4z M6 16v4h4v-4z",
    "diagnostics": "M2 12h5l3-8 4 16 3-8h5",
    "camera": "M3 6h12v12H3z M15 10l6-3v10l-6-3",
    "stop": "M5 5h14v14H5z", "pause": "M6 5h4v14H6z M14 5h4v14h-4z",
    "play": "M6 4l13 8-13 8z", "cursor": "M4 3l6 18 3-8 8-3z",
    "arrow": "M4 12h16m-6-6 6 6-6 6", "time": "M12 4a8 8 0 110 16 8 8 0 110-16 M12 8v5l3 1",
    "shield": "M12 2l8 3v6q0 7-8 11-8-4-8-11V5z M8 12l3 3 5-6",
    "import": "M12 3v12 M7 10l5 5 5-5 M4 15v5h16v-5",
    "export": "M12 15V3 M7 8l5-5 5 5 M4 15v5h16v-5",
    "reset": "M4 5v6h6 M4 11a8 8 0 118 9q-4 0-6-3",
    "keys": "M2 5h20v14H2z M6 9h.5 M10 9h.5 M14 9h.5 M18 9h.5 M8 15h8",
    "down": "M6 9l6 6 6-6",
}
# Each small diagram is a hand outline with the active fingertips highlighted.
HANDS = {
    "point": ("M12 39L4 26Q3 21 8 23L13 28V7Q16 2 19 7V21Q21 17 25 20Q28 18 31 22Q37 20 37 26V34L34 40", [(16, 6)]),
    "two": ("M13 40L4 26Q4 21 9 24L14 29L9 9Q10 4 15 7L20 21L23 6Q27 2 29 7L26 23Q29 19 32 23Q37 21 38 27L37 34L34 40", [(12, 7), (26, 5)]),
    "fist": ("M11 39L5 27V18Q6 13 12 15Q14 10 20 13Q24 10 28 15Q35 13 36 19V30L32 39M12 15V22M20 13V21M28 15V22M6 24Q8 20 14 22L25 24Q28 29 19 29H15", []),
    "palm": ("M12 40L3 25Q2 19 7 21L13 27L9 10Q11 6 14 9L18 20L17 5Q20 1 23 5L24 19L26 7Q30 4 31 9L30 22L35 14Q39 12 40 16L36 33L33 40", []),
    "index": ("M12 39L5 27Q3 21 7 17L13 14Q17 14 16 18L11 23L17 26Q21 22 17 18Q13 14 17 12Q23 11 25 19L26 8Q30 4 31 10L31 20L35 14Q40 12 39 18L36 34L33 40", [(15, 16)]),
    "middle": ("M12 39L5 28Q3 22 8 19L18 16Q23 16 20 20L12 25L19 28Q24 26 20 21Q17 17 21 15Q26 14 27 21L30 12Q34 10 34 16L34 22Q38 18 39 22L36 34L33 40M11 18L10 7Q13 2 16 7L18 15", [(20, 18)]),
}
LOGO = '<path d="M4 3L38 16 22 21 17 38Z" fill="#59e4e0"/><path d="M4 3L22 21 17 38Z" fill="#20a9bc"/><path d="M26 26L35 35" stroke="#59e4e0" stroke-width="4" stroke-linecap="round"/>'


def graphic(name, size=20, color="#c1cad4"):
    name = name.removeprefix("alt_")
    view = 24
    if name == "logo":
        body, view = LOGO, 42
    elif name in HANDS or name == "hold":
        view = 44
        path, points = HANDS["index" if name == "hold" else name]
        body = f'<path d="{path}" stroke="{color}" stroke-width="2"/>'
        for x, y in points:
            body += f'<circle cx="{x}" cy="{y}" r="3.2" fill="{CYAN}"/>'
        if name == "hold":
            body += f'<circle cx="15" cy="16" r="7" stroke="{CYAN}" stroke-width="1.5"/>'
    else:
        body = f'<path d="{PATHS[name]}" stroke="{color}" stroke-width="1.75"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {view} {view}" fill="none" stroke-linejoin="round" stroke-linecap="round">{body}</svg>'
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


def icon(name, color="#c1cad4"):
    return QIcon(graphic(name, 20, color))


class View(QWidget):
    calibrated = Signal(tuple)

    def __init__(self, calibration=False):
        super().__init__()
        self.calibration = calibration
        self.start = None
        self.box = None
        self.frame = None
        self.aspect = 4 / 3
        self.overlay = True
        self.area = (0., 0., 1., 1.)
        self.message = "Camera is off"
        self.setMinimumSize(260, 220)
        if calibration:
            self.setCursor(Qt.CrossCursor)

    def frame_rect(self):
        scale = self.frame.width() / self.frame.height() if self.frame else self.aspect
        w = min(self.width(), self.height() * scale)
        h = w / scale
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def show_frame(self, result):
        data = result.frame
        h, w = data.shape[:2]
        self.frame = QImage(data.data, w, h, data.strides[0], QImage.Format_BGR888).copy()
        self.hands = result.hands
        self.update()

    def clear(self, message="Camera is off"):
        self.start = self.box = None
        self.frame, self.message = None, message
        self.hands = []
        self.update()

    def normalized(self, pos):
        r = self.frame_rect()
        return (min(1., max(0., (pos.x() - r.x()) / r.width())),
                min(1., max(0., (pos.y() - r.y()) / r.height())))

    def mousePressEvent(self, event):
        if self.calibration and event.button() == Qt.LeftButton:
            self.start = self.normalized(event.position())

    def mouseMoveEvent(self, event):
        if self.start:
            x, y = self.normalized(event.position())
            a, b = self.start
            self.box = min(a, x), min(b, y), max(a, x), max(b, y)
            self.update()

    def mouseReleaseEvent(self, event):
        if self.start and event.button() == Qt.LeftButton:
            self.mouseMoveEvent(event)
            x, y, r, b = self.box
            if min(r - x, b - y) >= MIN_AREA_SPAN:
                self.calibrated.emit(self.box)
            self.start = self.box = None
            self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#0b1015"))
        r = self.frame_rect()
        def point(x, y):
            return QPointF(r.x() + x * r.width(), r.y() + y * r.height())
        if self.frame:
            p.drawImage(r, self.frame)
            if self.overlay:
                for hand in self.hands:
                    dots = [point(x, y) for x, y, _ in hand.points]
                    color = QColor(CYAN if hand.side == "Right" else "#ffbf79")
                    p.setPen(QPen(color, 2))
                    for i, j in EDGES:
                        p.drawLine(dots[i], dots[j])
                    p.setBrush(QColor("#10202b"))
                    for i, xy in enumerate(dots):
                        radius = 4 if i in (4, 8, 12, 16, 20) else 2.6
                        p.drawEllipse(xy, radius, radius)
                    p.drawText(dots[0] + QPointF(9, -4), hand.side)
        else:
            center = QPointF(self.width() / 2, self.height() / 2 - 40)
            glow = QRadialGradient(center, min(self.width(), self.height()) * .64)
            glow.setColorAt(0, QColor("#11282e"))
            glow.setColorAt(1, QColor("#0b1015"))
            p.fillRect(self.rect(), glow)
            p.setPen(QPen(QColor("#243239"), 1.5))
            for x in range(self.width() // 2 % 22, self.width(), 22):
                for y in range(self.height() // 2 % 22, self.height(), 22):
                    p.drawPoint(x, y)
            if not self.calibration:
                p.setPen(QPen(QColor("#24515a"), 1.2))
                p.setBrush(QColor("#102329"))
                p.drawEllipse(center, 37, 37)
                p.setPen(QPen(QColor("#19383e"), 1))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(center, 47, 47)
                p.drawPixmap(center - QPointF(17, 17), graphic("camera", 34, CYAN))
                for line, dy, px, color in ((self.message, 58, 19, "#edf3f7"),
                                           ("Start a preview to check your framing." if self.message == "Camera is off"
                                            else "Camera access stays local.", 88, 13, "#a5b3c3")):
                    font = QFont("Segoe UI")
                    font.setPixelSize(px)
                    font.setWeight(QFont.DemiBold if px > 14 else QFont.Normal)
                    p.setFont(font)
                    p.setPen(QColor(color))
                    p.drawText(QRectF(0, center.y() + dy, self.width(), 26), Qt.AlignCenter, line)
        if self.calibration:
            l, t, a, b = self.box or self.area
            box = QRectF(point(l, t), point(a, b))
            p.setPen(QPen(QColor(CYAN), 1.5, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(r)
            p.fillRect(box, QColor(50, 210, 210, 32))
            p.drawRect(box)
            if not self.frame:
                p.drawText(r, Qt.AlignCenter, "Drag to select the active area")
        else:
            box = r.adjusted(16, 16, -16, -16) if self.frame else QRectF(self.rect()).adjusted(20, 20, -20, -20)
        p.setPen(QPen(QColor(CYAN if self.calibration else "#59727b"), 2))
        for x, y, dx, dy in ((box.left(), box.top(), 1, 1), (box.right(), box.top(), -1, 1),
                             (box.left(), box.bottom(), 1, -1), (box.right(), box.bottom(), -1, -1)):
            p.drawLine(QPointF(x, y + 14 * dy), QPointF(x, y))
            p.drawLine(QPointF(x, y), QPointF(x + 14 * dx, y))
        p.end()
