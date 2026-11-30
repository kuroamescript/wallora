"""Application entry point: single instance, window, clean shutdown."""
import atexit, fcntl, signal, sys, traceback
from pathlib import Path

from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtGui import QFont, QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from .backend import Backend, monitor_list
from .config import cache_home

PACKAGE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_DIR / "assets"
LOCK_FILE = cache_home() / "wallora/instance.lock"
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256, 512)


def single_instance(path=LOCK_FILE):
    """Hold a lock file; None if another instance is running (two would fight over the services)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def install_excepthook():
    # Without this, PyQt aborts on an exception in a slot and skips the cleanup below.
    sys.excepthook = lambda kind, value, tb: traceback.print_exception(kind, value, tb)


def main():
    install_excepthook()
    lock = single_instance()
    qt_app = QGuiApplication(sys.argv)
    qt_app.setFont(QFont("Fira Sans"))   # the one typeface of the UI
    if lock is None:
        print("Wallora is already running.", file=sys.stderr)
        return 0
    qt_app.setApplicationName("Wallora")
    qt_app.setDesktopFileName("wallora")
    icon = QIcon()
    for size in ICON_SIZES:
        icon.addFile(str(ASSETS_DIR / f"wallora-{size}.png"))
    qt_app.setWindowIcon(QIcon.fromTheme("wallora", icon))

    if not monitor_list(qt_app.screens()):
        print("error: no screen with a usable name was found (Wallora needs a graphical session).", file=sys.stderr)
        return 1
    backend = Backend()
    # However the app ends: stop the preview and bring the services back (shutdown() is idempotent).
    atexit.register(backend.shutdown)
    qt_app.aboutToQuit.connect(backend.shutdown)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, lambda *_: qt_app.quit())
    tick = QTimer(interval=300, timeout=lambda: None)   # lets Python handle signals during the Qt loop
    tick.start()

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("app", backend)
    engine.rootContext().setContextProperty("assetsUrl", QUrl.fromLocalFile(str(ASSETS_DIR)).toString())
    engine.load(QUrl.fromLocalFile(str(PACKAGE_DIR / "qml/Main.qml")))
    if not engine.rootObjects():
        return 1
    return qt_app.exec()
