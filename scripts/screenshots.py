#!/usr/bin/env python3
"""Render the README screenshots (docs/screenshots/*.png) with generated demo wallpapers.

Uses the real QML UI with a fake renderer service, so nothing on your desktop changes.
Needs a running graphical session:  python3 scripts/screenshots.py
"""
import json, math, os, random, struct, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PyQt6.QtCore import QEventLoop, QPointF, QRectF, QTimer, QUrl, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QRadialGradient
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickWindow  # noqa: F401  (registers the window type for grabWindow)

DEMO = [  # (title, sky top, sky bottom, motif, type, new)
    ("Aurora Peaks", "#0b1d3a", "#1f6f78", "mountains", "scene", True),
    ("Neon Skyline", "#1a0b2e", "#ff2e88", "city", "scene", False),
    ("Quiet Lake", "#2b3a67", "#f6a46b", "lake", "video", False),
    ("Starfield", "#05060f", "#1b2250", "stars", "scene", False),
    ("Sunset Dunes", "#3d1c4f", "#ff9a3c", "dunes", "scene", False),
    ("Ocean Drift", "#062a43", "#2ec4c6", "waves", "video", False),
    ("Forest Mist", "#13241c", "#7fa88c", "forest", "scene", False),
    ("Violet Hour", "#1c1036", "#b06ab3", "mountains", "scene", False),
]


def draw_preview(path, top, bottom, motif, seed):
    random.seed(seed)
    w, h = 640, 360
    image = QImage(w, h, QImage.Format.Format_RGB32)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    sky = QLinearGradient(0, 0, 0, h)
    sky.setColorAt(0, QColor(top))
    sky.setColorAt(1, QColor(bottom))
    p.fillRect(0, 0, w, h, sky)
    glow = QRadialGradient(QPointF(w * 0.7, h * 0.35), 120)
    glow.setColorAt(0, QColor(255, 240, 220, 170))
    glow.setColorAt(1, QColor(255, 240, 220, 0))
    p.fillRect(0, 0, w, h, glow)
    if motif in ("stars", "mountains", "city"):
        for _ in range(140 if motif == "stars" else 50):
            p.fillRect(QRectF(random.random() * w, random.random() * h * 0.6, 1.6, 1.6), QColor(255, 255, 255, 200))
    p.setPen(Qt.PenStyle.NoPen)
    if motif in ("mountains", "dunes", "forest", "lake"):
        for layer, alpha in ((0, 120), (1, 200), (2, 255)):
            shape = QPainterPath(QPointF(0, h))
            for x in range(0, w + 40, 40):
                peak = h * (0.55 + 0.12 * layer) - (math.sin(x / (60 + 40 * layer) + seed + layer) * 40 + random.random() * 25)
                shape.lineTo(x, peak)
            shape.lineTo(w, h)
            p.setBrush(QColor(10 + 15 * layer, 12 + 10 * layer, 30 + 10 * layer, alpha))
            p.drawPath(shape)
    if motif == "city":
        x = 0
        while x < w:
            bw, bh = random.randint(30, 70), random.randint(80, 220)
            p.setBrush(QColor(15, 8, 30))
            p.drawRect(QRectF(x, h - bh, bw, bh))
            for _ in range(bh // 14):
                p.fillRect(QRectF(x + random.randint(4, bw - 8), h - random.randint(10, bh - 6), 4, 4), QColor(255, 120, 200, 220))
            x += bw + 4
    if motif in ("waves", "lake"):
        for i in range(6):
            p.setBrush(QColor(255, 255, 255, 18 + i * 6))
            p.drawRect(QRectF(0, h * 0.62 + i * 22, w, 6))
    p.end()
    image.save(str(path))


def write_demo_pkg(path, size_mb):
    """Minimal scene.pkg with a 4K resolution; padded (sparse) so the size column looks realistic."""
    def pascal(text):
        data = text.encode()
        return struct.pack("<I", len(data)) + data
    scene = json.dumps({"general": {"orthogonalprojection": {"width": 3840, "height": 2160}}}).encode()
    path.write_bytes(pascal("PKGV0020") + struct.pack("<I", 1) + pascal("scene.json")
                     + struct.pack("<II", 0, len(scene)) + scene)
    os.truncate(path, size_mb * 1024 * 1024)


def pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class FakeService:
    def __init__(self, monitor):
        self.preview_active = False

    def preview(self, wallpaper_id):
        self.preview_active = True
        return True

    def preview_running(self):
        return True

    def cancel(self):
        self.preview_active = False

    def apply(self, wallpaper_id=None, flags=None):
        return True


def main():
    from wallora.backend import Backend
    qt_app = QGuiApplication(sys.argv)
    work = Path(tempfile.mkdtemp())
    workshop = work / "workshop"
    ids = []
    for i, (title, top, bottom, motif, kind, _) in enumerate(DEMO):
        folder = workshop / str(3000000000 + i)
        folder.mkdir(parents=True)
        draw_preview(folder / "preview.png", top, bottom, motif, i)
        (folder / "project.json").write_text(json.dumps({"title": title, "type": kind, "preview": "preview.png"}))
        if kind == "scene":
            write_demo_pkg(folder / "scene.pkg", size_mb=24 + 13 * i)
        ids.append(folder.name)
    (work / "seen.json").write_text(json.dumps({i: 0 for i, d in zip(ids, DEMO) if not d[5]}))
    (work / "wallpapers.conf").write_text(f"DP-1={ids[3]}\nDP-2={ids[1]}\n")
    monitors = [{"name": "DP-1", "position": "left", "label": "Left – DP-1", "width": 2560, "height": 1440},
                {"name": "DP-2", "position": "right", "label": "Right – DP-2", "width": 1920, "height": 1080}]
    backend = Backend(service_factory=FakeService, workshop_dir=workshop, config_path=work / "wallpapers.conf",
                      favorites_path=work / "favorites.json", cache_path=work / "catalog.json",
                      seen_path=work / "seen.json", monitors=monitors, acf_path=work / "none.acf",
                      settings_path=work / "settings.json", language="en")
    backend.toggleFavorite(ids[2])
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("app", backend)
    engine.rootContext().setContextProperty(
        "assetsUrl", QUrl.fromLocalFile(str(ROOT / "src/wallora/assets")).toString())
    engine.load(QUrl.fromLocalFile(str(ROOT / "src/wallora/qml/Main.qml")))
    window = engine.rootObjects()[0]
    out = ROOT / "docs/screenshots"
    out.mkdir(parents=True, exist_ok=True)

    backend.select(ids[0])
    pump(1500)
    window.grabWindow().save(str(out / "main.png"))
    window.setProperty("grid", True)
    pump(800)
    window.grabWindow().save(str(out / "grid.png"))
    window.setProperty("grid", False)
    window.setProperty("tab", 1)
    pump(800)
    window.grabWindow().save(str(out / "settings.png"))
    print(f"screenshots written to {out}")
    qt_app.quit()


if __name__ == "__main__":
    main()
