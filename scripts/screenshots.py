#!/usr/bin/env python3
"""Render the README screenshots (docs/screenshots/*.png) with generated demo wallpapers.

Uses the real QML UI with a fake renderer service, so nothing on your desktop changes.
Needs a running graphical session:  python3 scripts/screenshots.py [output folder]
"""
import json, math, os, random, struct, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PyQt6.QtCore import QEventLoop, QPointF, QRectF, QTimer, QUrl, Qt
from PyQt6.QtGui import (QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QRadialGradient)
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickWindow  # noqa: F401  (registers the window type for grabWindow)

W, H = 1280, 720


def color(hex_code, alpha=255):
    c = QColor(hex_code)
    c.setAlpha(int(alpha))
    return c


def vgradient(y0, y1, *stops):
    g = QLinearGradient(0, y0, 0, y1)
    for i, stop in enumerate(stops):
        g.setColorAt(i / (len(stops) - 1), stop if isinstance(stop, QColor) else QColor(stop))
    return g


def glow(p, x, y, radius, hex_code, alpha):
    g = QRadialGradient(QPointF(x, y), radius)
    g.setColorAt(0, color(hex_code, alpha))
    g.setColorAt(0.35, color(hex_code, alpha * 0.45))
    g.setColorAt(1, color(hex_code, 0))
    p.fillRect(QRectF(x - radius, y - radius, 2 * radius, 2 * radius), g)


def soft_ellipse(p, x, y, rx, ry, hex_code, alpha):
    p.save()
    p.translate(x, y)
    p.scale(rx / ry, 1)
    glow(p, 0, 0, ry, hex_code, alpha)
    p.restore()


def fog(p, y0, y1, hex_code, alpha):
    p.fillRect(QRectF(0, y0, W, y1 - y0), vgradient(y0, y1, color(hex_code, 0), color(hex_code, alpha), color(hex_code, 0)))


def stars(p, rng, count, y_max, alpha=230):
    for _ in range(count):
        x, y, size = rng.random() * W, rng.random() ** 1.4 * y_max, rng.random() ** 3 * 2.2 + 0.6
        p.setBrush(color("#ffffff", alpha * (0.4 + 0.6 * rng.random())))
        p.drawEllipse(QPointF(x, y), size / 2, size / 2)
        if size > 2.2:
            glow(p, x, y, size * 4, "#cfe3ff", 60)


def ridge(rng, y, rough, levels=8):
    """Mountain/hill outline by midpoint displacement: list of heights across the width."""
    points = [y + rng.uniform(-rough, rough), y + rng.uniform(-rough, rough)]
    spread = rough
    for _ in range(levels):
        finer = []
        for a, b in zip(points, points[1:]):
            finer += [a, (a + b) / 2 + rng.uniform(-spread, spread)]
        points = finer + [points[-1]]
        spread *= 0.52
    return points


def height_at(points, x):
    f = x / W * (len(points) - 1)
    i = min(int(f), len(points) - 2)
    return points[i] + (points[i + 1] - points[i]) * (f - i)


def fill_ridge(p, points, brush):
    shape = QPainterPath(QPointF(0, H))
    for i, y in enumerate(points):
        shape.lineTo(W * i / (len(points) - 1), y)
    shape.lineTo(W, H)
    shape.closeSubpath()
    p.fillPath(shape, brush)
    return shape


def pines(p, rng, points, brush, spacing, h_min, h_max, until=None):
    """Row of pine trees along a ridge; with `until`, the row ends there and the trees get smaller towards it."""
    shape = QPainterPath()
    shape.setFillRule(Qt.FillRule.WindingFill)   # overlapping tiers must not cut holes
    x = -10.0
    while x < (until or W + 10):
        h, base = rng.uniform(h_min, h_max), height_at(points, max(0, min(W - 1, x))) + 4
        if until:
            h *= 1 - 0.75 * max(0.0, x / until) ** 1.5
        for tier in range(4):
            top, width = base - h + tier * h * 0.2, h * (0.16 + tier * 0.07)
            shape.moveTo(x, top)
            shape.lineTo(x + width, top + h * 0.38)
            shape.lineTo(x - width, top + h * 0.38)
            shape.closeSubpath()
        shape.addRect(QRectF(x - h * 0.03, base - h * 0.2, h * 0.06, h * 0.2))
        x += spacing * rng.uniform(0.6, 1.4)
    p.fillPath(shape, brush)


def reflect(image, horizon, tint, strength=0.75):
    """Mirror everything above the horizon into the water below, with ripples."""
    depth = H - horizon
    source = image.copy(0, horizon - depth, W, depth).mirrored(False, True)
    p = QPainter(image)
    p.setOpacity(strength)
    for y in range(0, depth, 2):
        shift = math.sin(y * 0.21 + (y * 0.05) ** 2) * (1 + 7 * y / depth)
        p.drawImage(QRectF(shift, horizon + y, W, 2), source, QRectF(0, y, W, 2))
    p.setOpacity(1)
    p.fillRect(QRectF(0, horizon, W, depth), vgradient(horizon, H, color(tint, 70), color(tint, 215)))
    for _ in range(70):   # glints on the water
        y = horizon + random.random() ** 1.6 * depth
        p.fillRect(QRectF(random.random() * W, y, 6 + 30 * random.random(), 1.2), color("#ffffff", 22))
    p.end()


def aurora(p, image, rng):
    horizon = int(H * 0.66)
    p.fillRect(0, 0, W, H, vgradient(0, horizon, "#01040c", "#071a33", "#0f3550"))
    p.setPen(Qt.PenStyle.NoPen)
    stars(p, rng, 320, horizon)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for band, (hue, top, y_base, phase) in enumerate((("#2bffa8", "#7a5cff", 0.30, 0.0),
                                                     ("#4dffd2", "#c25cff", 0.22, 2.1),
                                                     ("#1fe08a", "#3d7bff", 0.38, 4.0))):
        for x in range(0, W, 2):
            base = H * y_base + 55 * math.sin(x / 190 + phase) + 22 * math.sin(x / 57 + 2 * phase)
            length = 110 + 90 * (0.5 + 0.5 * math.sin(x / 120 + 3 * phase))
            power = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(x / 85 + phase * 1.7))) * (0.75 if band else 1)
            g = QLinearGradient(0, base - length, 0, base + 6)
            g.setColorAt(0, color(top, 0))
            g.setColorAt(0.55, color(top, 40 * power))
            g.setColorAt(0.9, color(hue, 150 * power))
            g.setColorAt(1, color(hue, 0))
            p.fillRect(QRectF(x, base - length, 2, length + 6), g)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    for layer, (y, rough, top_color, bottom_color) in enumerate(((0.47, 120, "#3a5f80", "#16293f"),
                                                               (0.56, 70, "#1a3049", "#0b1626"),
                                                               (0.63, 30, "#09121f", "#050a12"))):
        points = ridge(rng, H * y, rough)
        shape = fill_ridge(p, points, vgradient(min(points) - 10, horizon, top_color, bottom_color))
        if layer == 0:   # snow on the peaks, lit by the aurora
            p.save()
            p.setClipPath(shape)
            top = min(points)
            p.fillRect(QRectF(0, top, W, 90), vgradient(top, top + 90, color("#d8f6ff", 150), color("#d8f6ff", 0)))
            p.restore()
        fog(p, H * (y + 0.01), H * (y + 0.09), "#2c6b7a", 50)
    p.end()
    reflect(image, horizon, "#03101c")


def synthwave(p, image, rng):
    horizon = H * 0.62
    p.fillRect(0, 0, W, H, vgradient(0, horizon, "#0b0221", "#2d0a4e", "#a3196f", "#ff4f8b"))
    p.setPen(Qt.PenStyle.NoPen)
    stars(p, rng, 90, horizon * 0.6, 180)
    cx, cy, r = W / 2, horizon - 95, 175
    glow(p, cx, cy, 380, "#ff3c8e", 120)
    sun = QPainterPath()
    sun.addEllipse(QPointF(cx, cy), r, r)
    for i in range(7):
        y, gap = cy + 15 + i * 23, 2 + i * 2.2
        band = QPainterPath()
        band.addRect(QRectF(cx - r, y, 2 * r, gap))
        sun = sun.subtracted(band)
    p.fillPath(sun, vgradient(cy - r, cy + r, "#ffe66d", "#ff9e3d", "#ff2e88"))
    for side in (0, 1):   # city silhouettes
        x = 0 if side == 0 else W - 400
        while x < (400 if side == 0 else W):
            bw, bh = rng.randint(34, 70), rng.randint(60, 230) * (1.0 - abs((x % 400) - 200) / 900)
            p.fillRect(QRectF(x, horizon - bh, bw, bh), color("#16052b"))
            for _ in range(int(bh // 11)):
                p.fillRect(QRectF(x + rng.randint(4, bw - 8), horizon - rng.uniform(8, bh - 4), 3, 3),
                           color(rng.choice(("#5ff3ff", "#ff6ad5", "#ffd36b")), 200))
            x += bw + rng.randint(2, 8)
    p.fillRect(QRectF(0, horizon, W, H - horizon), vgradient(horizon, H, "#1d0638", "#07010f"))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for width, alpha in ((7, 40), (2, 210)):
        p.setPen(QPen(color("#ff3cc7", alpha), width))
        for i in range(1, 16):
            y = horizon + (H - horizon) * (i / 15) ** 2.1
            p.drawLine(QPointF(0, y), QPointF(W, y))
        for k in range(-16, 17):
            p.drawLine(QPointF(cx + k * 14, horizon), QPointF(cx + k * 150, H))
    p.setPen(Qt.PenStyle.NoPen)
    glow(p, cx, horizon, 520, "#ff4fa8", 70)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    p.fillRect(QRectF(0, horizon, W, 70), vgradient(horizon, horizon + 70, color("#3a0a52", 230), color("#3a0a52", 0)))
    p.end()


def dawn_lake(p, image, rng):
    horizon = int(H * 0.6)
    p.fillRect(0, 0, W, H, vgradient(0, horizon, "#23285a", "#7b4a86", "#e07a7a", "#ffc890"))
    p.setPen(Qt.PenStyle.NoPen)
    glow(p, W * 0.62, horizon - 20, 420, "#ffd9a0", 150)
    glow(p, W * 0.62, horizon - 20, 40, "#fff4dc", 255)
    for _ in range(9):
        soft_ellipse(p, rng.uniform(0, W), rng.uniform(H * 0.12, H * 0.42), rng.uniform(120, 260), rng.uniform(9, 18),
                     "#ffd1c1", rng.uniform(50, 90))
    far = ridge(rng, horizon - 45, 35)
    fill_ridge(p, far, vgradient(horizon - 110, horizon, "#8b5d8f", "#a9708a"))
    fog(p, horizon - 60, horizon + 10, "#ffc6a8", 120)
    shore = [horizon - 6 + 3 * math.sin(i) for i in range(64)]
    pines(p, rng, shore, color("#2a1736"), 26, 30, 70)
    left = [horizon - 4] * 64
    rng_trees = random.Random(7)
    pines(p, rng_trees, left, color("#170c22"), 24, 130, 240, until=W * 0.42)
    p.end()
    reflect(image, horizon, "#3a2a55", 0.8)


def nebula(p, image, rng):
    p.fillRect(0, 0, W, H, vgradient(0, H, "#02020a", "#070a1f", "#0b0718"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for _ in range(140):
        t = rng.random()
        x = W * (0.05 + 0.9 * t) + rng.gauss(0, 90)
        y = H * (0.85 - 0.7 * t) + rng.gauss(0, 70)
        glow(p, x, y, rng.uniform(60, 190), rng.choice(("#ff3d9a", "#7b3dff", "#2bc4ff", "#ff7a3d")), rng.uniform(10, 26))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    stars(p, rng, 420, H)
    for _ in range(6):   # bright stars with flares
        x, y = rng.random() * W, rng.random() * H
        glow(p, x, y, 30, "#dfe9ff", 120)
        p.fillRect(QRectF(x - 26, y - 0.5, 52, 1), color("#ffffff", 120))
        p.fillRect(QRectF(x - 0.5, y - 26, 1, 52), color("#ffffff", 120))
    cx, cy, r = W * 0.74, H * 0.64, 135

    def ring(front):
        p.save()
        p.translate(cx, cy)
        p.rotate(-14)
        p.setClipRect(QRectF(-3 * r, 0 if front else -3 * r, 6 * r, 3 * r))
        for i, alpha in enumerate((60, 110, 70, 140, 50)):
            p.setPen(QPen(color("#f3d6b0", alpha), 5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(0, 0), r * (1.45 + i * 0.09), r * (0.36 + i * 0.022))
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)

    ring(False)
    glow(p, cx, cy, r * 1.35, "#ff9a6b", 70)
    body = QRadialGradient(QPointF(cx - r * 0.45, cy - r * 0.45), r * 1.6)
    body.setColorAt(0, QColor("#ffd8a8"))
    body.setColorAt(0.45, QColor("#c8674e"))
    body.setColorAt(1, QColor("#1a0814"))
    p.setBrush(body)
    p.drawEllipse(QPointF(cx, cy), r, r)
    planet = QPainterPath()
    planet.addEllipse(QPointF(cx, cy), r, r)
    p.save()
    p.setClipPath(planet)
    for i in range(7):
        p.fillRect(QRectF(cx - r, cy - r + i * 38 + rng.uniform(0, 12), 2 * r, rng.uniform(6, 16)), color("#5a1f2a", 45))
    p.restore()
    ring(True)
    p.end()


def dunes(p, image, rng):
    horizon = H * 0.55
    p.fillRect(0, 0, W, H, vgradient(0, horizon, "#2a1440", "#8c2f5f", "#e5605f", "#ffb35a"))
    p.setPen(Qt.PenStyle.NoPen)
    glow(p, W * 0.38, horizon - 10, 460, "#ffcf7a", 140)
    p.setBrush(vgradient(horizon - 95, horizon, "#fff1b8", "#ffb347"))
    p.drawEllipse(QPointF(W * 0.38, horizon - 10), 85, 85)
    for _ in range(6):
        soft_ellipse(p, rng.uniform(0, W), rng.uniform(H * 0.1, H * 0.35), rng.uniform(150, 300), rng.uniform(6, 14),
                     "#ffb08a", 70)
    palette = (("#d9786b", "#b0566a"), ("#b65a5e", "#7d3651"), ("#8a3d4f", "#4f2140"), ("#5a2340", "#25102a"))
    for i, (light, dark) in enumerate(palette):
        y0 = horizon - 20 + i * 62
        shape = QPainterPath(QPointF(-20, y0 + rng.uniform(-20, 20)))
        x = -20
        while x < W + 20:
            step = rng.uniform(260, 420)
            shape.cubicTo(QPointF(x + step * 0.35, y0 - rng.uniform(30, 75)), QPointF(x + step * 0.7, y0 - rng.uniform(0, 40)),
                          QPointF(x + step, y0 + rng.uniform(-10, 30)))
            x += step
        crest = QPainterPath(shape)
        shape.lineTo(W + 40, H)
        shape.lineTo(-20, H)
        shape.closeSubpath()
        g = QLinearGradient(0, 0, W, 0)
        g.setColorAt(0, QColor(dark))
        g.setColorAt(0.38, QColor(light))
        g.setColorAt(1, QColor(dark))
        p.fillPath(shape, g)
        p.fillPath(shape, vgradient(y0 - 60, H, color("#000000", 0), color("#12051a", 120)))
        p.strokePath(crest, QPen(color("#ffd2a0", 90 - i * 15), 2))
        fog(p, y0 - 25, y0 + 40, "#ff9e7a", 45 - i * 8)
    p.end()


def underwater(p, image, rng):
    p.fillRect(0, 0, W, H, vgradient(0, H, "#5fe0e0", "#1688a8", "#0a3f66", "#021428"))
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(9):   # rippling surface light
        y = 8 + i * 9
        shape = QPainterPath(QPointF(0, y))
        for x in range(0, W + 40, 40):
            shape.lineTo(x, y + math.sin(x / 47 + i) * 4)
        p.strokePath(shape, QPen(color("#e8ffff", 70 - i * 7), 2))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for _ in range(9):
        x, top, bottom, drift = rng.uniform(0, W), rng.uniform(20, 60), rng.uniform(90, 200), rng.uniform(-260, 120)
        ray = QPainterPath(QPointF(x - top, 0))
        ray.lineTo(x + top, 0)
        ray.lineTo(x + drift + bottom, H)
        ray.lineTo(x + drift - bottom, H)
        ray.closeSubpath()
        p.fillPath(ray, vgradient(0, H * 0.9, color("#d8ffff", rng.uniform(28, 55)), color("#d8ffff", 0)))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    for _ in range(160):   # marine snow
        p.setBrush(color("#d9fbff", rng.uniform(40, 140)))
        p.drawEllipse(QPointF(rng.random() * W, rng.random() * H), 1.2, 1.2)
    rocks = ridge(rng, H * 0.88, 40, 6)
    for k in range(14):   # kelp
        x0 = rng.uniform(0, W)
        stem = QPainterPath(QPointF(x0, H))
        height = rng.uniform(160, 380)
        sway = rng.uniform(-60, 60)
        stem.cubicTo(QPointF(x0 + sway, H - height * 0.4), QPointF(x0 - sway, H - height * 0.7), QPointF(x0 + sway * 0.6, H - height))
        p.strokePath(stem, QPen(color("#06302f", 230), rng.uniform(5, 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    fill_ridge(p, rocks, vgradient(H * 0.8, H, "#06263a", "#010a14"))
    for _ in range(22):   # bubbles
        x, y, r = rng.uniform(0, W), rng.uniform(H * 0.2, H * 0.9), rng.uniform(3, 11)
        p.setPen(QPen(color("#e9ffff", 120), 1.2))
        p.setBrush(color("#bff7ff", 25))
        p.drawEllipse(QPointF(x, y), r, r)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color("#ffffff", 170))
        p.drawEllipse(QPointF(x - r * 0.35, y - r * 0.35), r * 0.22, r * 0.22)
    p.end()


def forest(p, image, rng):
    p.fillRect(0, 0, W, H, vgradient(0, H * 0.6, "#a9c4c0", "#dce8d8", "#eef2e2"))
    p.setPen(Qt.PenStyle.NoPen)
    glow(p, W * 0.78, H * 0.18, 380, "#fff6d8", 200)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for i in range(9):
        ray = QPainterPath(QPointF(W * 0.78, H * 0.18))
        a = math.radians(100 + i * 6 + rng.uniform(-2, 2))
        b = a + math.radians(rng.uniform(3, 6))
        ray.lineTo(W * 0.78 + math.cos(a) * 1600, H * 0.18 + math.sin(a) * 1600)
        ray.lineTo(W * 0.78 + math.cos(b) * 1600, H * 0.18 + math.sin(b) * 1600)
        ray.closeSubpath()
        p.fillPath(ray, color("#fff4cc", 10))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    fog_color = QColor("#cbd9c8")
    near = QColor("#0c1a14")
    for layer in range(5):
        t = (layer + 1) / 5
        shade = QColor(int(fog_color.red() + (near.red() - fog_color.red()) * t ** 1.3),
                       int(fog_color.green() + (near.green() - fog_color.green()) * t ** 1.3),
                       int(fog_color.blue() + (near.blue() - fog_color.blue()) * t ** 1.3))
        base = ridge(rng, H * (0.40 + 0.12 * layer), 22 + 6 * layer, 6)
        fill_ridge(p, base, shade)
        pines(p, rng, base, shade, 7 + layer * 9, 18 + layer * 22, 40 + layer * 48)
        if layer < 4:
            fog(p, H * (0.36 + 0.12 * layer), H * (0.58 + 0.12 * layer), "#dfe8da", 120)
    p.end()


def lanterns(p, image, rng):
    horizon = int(H * 0.64)
    p.fillRect(0, 0, W, H, vgradient(0, horizon, "#07061a", "#1d1240", "#4a2160", "#8a3d6a"))
    p.setPen(Qt.PenStyle.NoPen)
    stars(p, rng, 160, horizon * 0.7, 200)
    glow(p, W * 0.2, H * 0.16, 110, "#fff1d6", 110)
    p.setBrush(color("#fff6e4"))
    p.drawEllipse(QPointF(W * 0.2, H * 0.16), 26, 26)
    hills = ridge(rng, horizon - 30, 30, 7)
    fill_ridge(p, hills, vgradient(horizon - 90, horizon, "#2a1640", "#1a0d2c"))
    fog(p, horizon - 40, horizon + 4, "#c96a8a", 70)
    for _ in range(55):
        depth = rng.random() ** 1.5
        x, y = rng.uniform(0, W), horizon - 30 - depth * (horizon - 90) + rng.uniform(-20, 20)
        size = 4 + 22 * (1 - depth) ** 2
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        glow(p, x, y, size * 3.2, "#ff9a3d", 90)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.setBrush(vgradient(y - size * 0.6, y + size * 0.6, "#ffe9a8", "#ff9a3d", "#d1491b"))
        p.drawRoundedRect(QRectF(x - size * 0.4, y - size * 0.6, size * 0.8, size * 1.2), size * 0.25, size * 0.25)
    p.end()
    reflect(image, horizon, "#120a26", 0.8)


# Settings the first demo wallpaper brings along, as a Workshop project.json describes them
DEMO_PROPERTIES = {
    "sky": {"order": 0, "text": "Sky", "type": "group"},
    "stars": {"order": 1, "text": "Show stars", "type": "bool", "value": True},
    "speed": {"order": 2, "text": "Aurora speed", "type": "slider", "min": 0, "max": 2, "value": 1,
              "fraction": True, "precision": 1},
    "glow": {"order": 3, "text": "Aurora color", "type": "color", "value": "0.17 1 0.66"},
    "clockgroup": {"order": 4, "text": "Clock", "type": "group"},
    "clock": {"order": 5, "text": "Show clock", "type": "bool", "value": True},
    "format": {"order": 6, "text": "Time format", "type": "combo", "value": "24", "condition": "clock.value",
               "options": [{"label": "24-hour", "value": "24"}, {"label": "12-hour", "value": "12"}]},
    "greeting": {"order": 7, "text": "Greeting", "type": "textinput", "value": "Good evening",
                 "condition": "clock.value"},
}

DEMO = [  # (title, painter, type, new)
    ("Aurora Peaks", aurora, "scene", True),
    ("Neon Horizon", synthwave, "scene", False),
    ("Quiet Lake", dawn_lake, "video", False),
    ("Nebula Drift", nebula, "scene", False),
    ("Sunset Dunes", dunes, "scene", False),
    ("Deep Blue", underwater, "video", False),
    ("Forest Mist", forest, "scene", False),
    ("Lantern Night", lanterns, "scene", False),
]


def draw_preview(path, painter_function, seed):
    random.seed(seed)
    image = QImage(W, H, QImage.Format.Format_RGB32)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter_function(p, image, random.Random(seed))   # each scene ends the painter itself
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

    def preview(self, wallpaper_id, draft=None):
        self.preview_active = True
        return True

    def preview_running(self):
        return True

    def renderer_output(self):
        return ""

    def cancel(self):
        self.preview_active = False

    def apply(self, wallpaper_id=None, flags=None, property_texts=None):
        return True


def main():
    from wallora.backend import Backend
    qt_app = QGuiApplication(sys.argv)
    qt_app.setFont(QFont("Fira Sans"))
    work = Path(tempfile.mkdtemp())
    workshop = work / "workshop"
    ids = []
    for i, (title, painter_function, kind, _) in enumerate(DEMO):
        folder = workshop / str(3000000000 + i)
        folder.mkdir(parents=True)
        draw_preview(folder / "preview.png", painter_function, i)
        project = {"title": title, "type": kind, "preview": "preview.png"}
        if i == 0:
            project["general"] = {"properties": DEMO_PROPERTIES}
        (folder / "project.json").write_text(json.dumps(project))
        if kind == "scene":
            write_demo_pkg(folder / "scene.pkg", size_mb=24 + 13 * i)
        ids.append(folder.name)
    (work / "seen.json").write_text(json.dumps({i: 0 for i, d in zip(ids, DEMO) if not d[3]}))
    (work / "wallpapers.conf").write_text(f"DP-1={ids[3]}\nDP-2={ids[1]}\n")
    monitors = [{"name": "DP-1", "position": "left", "label": "Left – DP-1", "width": 2560, "height": 1440},
                {"name": "DP-2", "position": "right", "label": "Right – DP-2", "width": 1920, "height": 1080}]
    backend = Backend(service_factory=FakeService, workshop_dir=workshop, config_path=work / "wallpapers.conf",
                      favorites_path=work / "favorites.json", cache_path=work / "catalog.json",
                      seen_path=work / "seen.json", monitors=monitors, acf_path=work / "none.acf",
                      settings_path=work / "settings.json", language="en", renderer="wallora-renderer")
    backend.toggleFavorite(ids[2])
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("app", backend)
    engine.rootContext().setContextProperty(
        "assetsUrl", QUrl.fromLocalFile(str(ROOT / "src/wallora/assets")).toString())
    engine.load(QUrl.fromLocalFile(str(ROOT / "src/wallora/qml/Main.qml")))
    window = engine.rootObjects()[0]
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/screenshots"
    out.mkdir(parents=True, exist_ok=True)

    window.setWidth(window.property("designWidth"))   # same size on every machine
    window.setHeight(window.property("designHeight"))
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
    window.setProperty("tab", 0)
    window.setProperty("customizing", True)
    backend.setPropertyValue("speed", 1.4)
    pump(1500)
    window.grabWindow().save(str(out / "customize.png"))
    print(f"screenshots written to {out}")
    qt_app.quit()


if __name__ == "__main__":
    main()
