"""Windows entry point. Start the release watchdog before loading GUI libraries."""
import os
import sys


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--watch":
        from airpointer.guard import watch
        return watch(sys.argv[2], sys.argv[3])

    checking = sys.argv[1:2] == ["--self-test"]
    os.environ["MPLBACKEND"] = "Agg"
    if "LOCALAPPDATA" in os.environ:
        os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.environ["LOCALAPPDATA"], "AirPointer", "cache"))
    if checking:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication
    from airpointer.app import Window
    app = QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    app.setApplicationName("AirPointer")
    if checking:
        from airpointer.selftest import run
        return run(app, sys.argv[2:])
    window = Window()

    def handle_error(kind, exc, tb):
        window.fail(f"{kind.__name__} · {exc}")
        if sys.stderr:
            sys.__excepthook__(kind, exc, tb)

    sys.excepthook = handle_error
    app.aboutToQuit.connect(window.shutdown)
    window.show()
    try:
        return app.exec()
    finally:
        window.shutdown()


if __name__ == "__main__":
    sys.exit(main())
