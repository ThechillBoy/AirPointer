"""Widget layout for the five workspaces."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QGridLayout, QPlainTextEdit,
                               QScrollArea, QSlider, QStackedWidget, QWidget)
from .art import CYAN, View, graphic
from . import __version__
from .config import BINDINGS, CHOICES, DISABLED, RANGES, Settings
from .diagnostics import Diagnostics
from .style import Choice, button, divider, label, layout, panel, row, scrolling, symbol

PAGES = (
    ("Dashboard", "Preview your camera, then enable desktop control.", "dashboard"),
    ("Gesture Studio", "Edit actions and try gestures with desktop control off.", "studio"),
    ("Calibration", "Set your reach and tune how the pointer responds.", "calibrate"),
    ("Settings", "Changes are saved automatically on this computer.", "settings"),
    ("Diagnostics", "Live measurements from this session.", "diagnostics"),
)


class Pages:
    def build(self):
        self.setWindowTitle(f"AirPointer  {__version__}")
        self.setWindowIcon(QIcon(graphic("logo", 64)))
        available = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1210, available.width() - 18), min(780, available.height() - 44))
        root = QWidget()
        root.setObjectName("main")
        root.setMinimumSize(1000, 630)
        if available.width() < 1040 or available.height() < 706:
            viewport = QScrollArea()
            viewport.setWidgetResizable(True)
            viewport.setWidget(root)
            self.setCentralWidget(viewport)
        else:
            self.setCentralWidget(root)
        shell = layout(root, gap=0, horizontal=True)
        rail = QFrame()
        rail.setObjectName("rail")
        rail.setFixedWidth(208)
        shell.addWidget(rail)
        left = layout(rail, (15, 28, 15, 20), 6)
        left.addLayout(row(symbol("logo", 32), label("AirPointer", "brand"), None,
                           pad=(9, 0, 0, 24), gap=7))
        self.nav = []
        for i, (name, _, key) in enumerate(PAGES):
            if i in (0, 3):
                left.addLayout(row(label("WORKSPACE" if i == 0 else "SYSTEM", "overline"),
                                   pad=(14, 13, 0, 5)))
            nav = button("  " + name, lambda n=i: self.navigate(n), key, "nav")
            nav.setIconSize(QSize(19, 19))
            nav.setCheckable(True)
            self.nav.append(nav)
            left.addWidget(nav)
        left.addStretch()
        self.shortcut = label("", "key")
        left.addLayout(row(symbol("keys", 17), label("Emergency stop", "muted"), None, pad=(9, 0, 0, 3)))
        left.addLayout(row(self.shortcut, None, pad=(9, 0, 0, 17)))
        divider(left)
        left.addLayout(row(symbol("shield", 17, CYAN), label("On-device only", "small"),
                           None, pad=(9, 10, 0, 0)))

        content = layout(pad=(30, 24, 30, 26), gap=19)
        shell.addLayout(content, 1)
        self.title, self.subtitle = label("", "title"), label("", "muted")
        headings = layout(gap=3)
        headings.addWidget(self.title)
        headings.addWidget(self.subtitle)
        self.badge = label("", "badge")
        self.badge.setFixedHeight(34)
        self.quick_stop = button("Stop", self.stop, "stop")
        content.addLayout(row(headings, None, self.quick_stop, self.badge))
        self.alert = label("", "alert", True)
        self.alert.hide()
        content.addWidget(self.alert)
        self.stack = QStackedWidget()
        content.addWidget(self.stack, 1)
        self.views, self.start_buttons = [], []
        self.fields, self.values, self.controls = {}, {}, {}
        for builder in (self.dashboard, self.studio, self.calibration, self.preferences, self.diagnostics):
            page = QWidget()
            self.stack.addWidget(page)
            builder(layout(page, gap=17))

    def preview(self, parent, calibration=False):
        view = View(calibration)
        self.views.append(view)
        parent.addWidget(view, 1)
        return view

    def start_button(self):
        title = ("Start preview", "Start test", "Start preview")[len(self.start_buttons)]
        start = button(title, self.start, "play", "accent")
        self.start_buttons.append(start)
        return start

    def dashboard(self, page):
        columns = layout(gap=16, horizontal=True)
        page.addLayout(columns, 1)
        preview = panel(columns, 1, pad=(1, 1, 1, 1), gap=0)
        self.skeleton = QCheckBox("Skeleton")
        self.skeleton.setChecked(True)
        self.skeleton.toggled.connect(self.toggle_overlay)
        self.primary_hand = Choice()
        self.primary_hand.setAccessibleName("Dominant hand")
        self.primary_hand.setToolTip("Choose the controlling hand. Switching pauses desktop control.")
        self.primary_hand.setStyleSheet("QComboBox {min-width: 88px; padding: 3px 10px;}")
        for side in CHOICES["dominant"]:
            self.primary_hand.addItem(side + " hand", side)
        self.primary_hand.activated.connect(
            lambda i: self.change("dominant", self.primary_hand.itemData(i)))
        preview.addLayout(row(symbol("camera", 19, CYAN), label("Camera preview", "heading"),
                              None, self.primary_hand, self.skeleton, pad=(18, 10, 18, 10), gap=12))
        self.preview(preview)
        stats = layout(pad=(20, 16, 14, 18), horizontal=True)
        self.metrics = []
        for name, stretch in (("ACTIVE GESTURE", 5), ("TRACKING", 3), ("LATENCY", 3)):
            col = layout(gap=5)
            col.addWidget(label(name, "overline"))
            value = label("—", "heading")
            self.metrics.append(value)
            col.addWidget(value)
            stats.addLayout(col, stretch)
        preview.addLayout(stats)

        guide = panel(columns, pad=(19, 16, 19, 14), gap=8)
        guide.parentWidget().setFixedWidth(243)
        guide.addLayout(row(label("Quick guide", "heading"), None))
        self.guide = {}
        for key in ("point", "index", "middle", "hold", "two", "fist", "palm"):
            details = layout(gap=1)
            details.addStretch()
            details.addWidget(label(BINDINGS[key][0], "text"))
            self.guide[key] = label("", "small")
            details.addWidget(self.guide[key])
            details.addStretch()
            guide.addLayout(row(symbol(key, 34), details, gap=13), 1)
        divider(guide)
        guide.addWidget(button("Open Gesture Studio", lambda: self.navigate(1), "arrow", "link"))
        self.enable = button("Enable control", self.arm, "cursor")
        self.pause_btn = button("Pause", self.pause, "pause")
        self.stop_btn = button("Stop", self.stop, "stop")
        page.addLayout(row(self.start_button(), self.enable, None, self.pause_btn, self.stop_btn))

    def choice(self, key, options=None):
        box = Choice()
        box.setAccessibleName(key.replace("_", " ").title())
        self.fields[key] = box
        if options is None:
            options = [(str(v), v) for v in CHOICES[key]]
        for text, value in options:
            box.addItem(text, value)
        box.activated.connect(lambda i: self.change(key, box.itemData(i)))
        return box

    def studio(self, page):
        page.addLayout(row(label("Dominant hand", "text"), self.choice("dominant"), None))
        cols = layout(gap=16, horizontal=True)
        page.addLayout(cols, 1)
        library = panel(cols, 11, pad=16)
        library.addWidget(label("Gesture library", "heading"))
        rows = scrolling(library)
        self.alt_fields = []
        for key, (name, choices) in BINDINGS.items():
            if key == "alt_index":
                divider(rows)
                self.secondary = QCheckBox("Enable secondary hand")
                self.secondary.clicked.connect(lambda checked: self.change("secondary", checked))
                rows.addWidget(self.secondary)
                rows.addWidget(label("Hold the dominant palm open while using the other hand.", "muted", True))
            combo = self.choice(key, [(s, s) for s in (*choices, DISABLED)])
            combo.setMinimumWidth(154)
            if key.startswith("alt_"):
                self.alt_fields.append(combo)
            rows.addLayout(row(symbol(key, 32), label(name), None, combo, gap=8))
        rows.addStretch()
        test = panel(cols, 10, pad=16)
        test.addLayout(row(label("Gesture test", "heading"), None, label("Input off", "cyan")))
        self.preview(test)
        self.test_label = label("Waiting for preview", "heading", True)
        self.test_action = label("Point first, then pinch and release.", "muted", True)
        test.addWidget(self.test_label)
        test.addWidget(self.test_action)
        test.addLayout(row(self.start_button(), None))

    def slider(self, parent, key, text, unit):
        lo, hi = RANGES[key]
        factor = 100 if type(lo) is float else 1
        value = label("", "cyan")
        slider = QSlider(Qt.Horizontal)
        slider.setAccessibleName(text)
        slider.setRange(round(lo * factor), round(hi * factor))
        slider.setMinimumHeight(20)
        slider.setSingleStep(10 if unit == " ms" else 1)
        self.controls[key] = (slider, value, factor, unit)
        slider.valueChanged.connect(lambda v: self.change(key, v / factor if factor != 1 else v))
        parent.addLayout(row(label(text), None, value))
        parent.addWidget(slider)

    def calibration(self, page):
        cols = layout(horizontal=True, gap=16)
        page.addLayout(cols, 1)
        screen = panel(cols, 6, pad=17)
        screen.addLayout(row(label("Tracking area", "heading"), None,
                             button("Reset", lambda: self.change("area", Settings.area), "reset", "link")))
        self.area_view = self.preview(screen, True)
        self.area_view.calibrated.connect(lambda area: self.change("area", area))
        self.area_info = label("", "muted", True)
        screen.addWidget(self.area_info)
        screen.addLayout(row(label("Display"), None, self.choice("display", [])))
        screen.addLayout(row(self.start_button(), None))
        tuning = panel(cols, 5, pad=17)
        tuning.addLayout(row(label("Pointer response", "heading"), None,
                             button("Reset", self.reset_tuning, "reset", "link")))
        sliders = scrolling(tuning)
        for args in (("sensitivity", "Sensitivity", "×"), ("smoothing", "Smoothing", "%"),
                     ("dead_zone", "Dead zone", " px"), ("pinch", "Pinch threshold", "%"),
                     ("scroll", "Scroll speed", "×"), ("cooldown", "Click cooldown", " ms"),
                     ("hold_ms", "Drag delay", " ms")):
            self.slider(sliders, *args)
        sliders.addStretch()

    def preferences(self, page):
        form = scrolling(page)
        camera = panel(form, pad=18, gap=12)
        camera.addLayout(row(symbol("camera", 20, CYAN), label("Camera & tracking", "heading"), None))
        cameras = [("Automatic" if k < 0 else f"Camera {k}", k) for k in CHOICES["camera"]]
        for key, title, opts in (("camera", "Camera", cameras), ("resolution", "Resolution", None),
                                 ("fps", "Requested FPS", None), ("performance", "Performance mode", None)):
            widget = self.choice(key, opts)
            widget.setFixedWidth(190)
            camera.addLayout(row(label(title), None, widget))
        camera.addWidget(label("Efficiency processes smaller frames. Detail keeps more pixels. Device changes stop the preview.", "muted", True))
        self.slider(camera, "confidence", "Minimum tracking confidence", "%")
        general = panel(form, pad=18, gap=12)
        general.addLayout(row(symbol("settings", 19, CYAN), label("Preferences", "heading"), None))
        for key, title in (("theme", "Interface theme"), ("shortcut", "Emergency stop shortcut")):
            box = self.choice(key)
            box.setFixedWidth(190)
            general.addLayout(row(label(title), None, box))
        divider(general)
        general.addLayout(row(button("Import settings", self.import_config, "import"),
                              button("Export settings", self.export_config, "export"), None))
        form.addStretch()

    def diagnostics(self, page):
        metrics = panel(page)
        grid = QGridLayout()
        grid.setSpacing(16)
        self.readouts = {}
        names = ("CPU · AirPointer", "Physical memory", "Camera FPS", "Tracking FPS",
                 "Processing latency", "Skipped frames", "Camera", "Resolution",
                 "Handedness confidence")
        for i, name in enumerate(names):
            cell = layout(gap=4)
            cell.addWidget(label(name, "muted"))
            value = label("—", "heading", True)
            self.readouts[name] = value
            cell.addWidget(value)
            grid.addLayout(cell, i // 3, i % 3)
            grid.setColumnStretch(i % 3, 1)
        metrics.addLayout(grid)
        self.threshold_info = label("", "small", True)
        metrics.addWidget(self.threshold_info)
        log = panel(page, 1)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.diag = Diagnostics(self.log)
        log.addLayout(row(label("Session log", "heading"), None, button("Clear", self.log.clear, role="link")))
        log.addWidget(self.log, 1)
