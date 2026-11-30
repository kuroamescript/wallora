# Wallora Editorial Layout (Richtung B) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wallora wirkt wie ein ruhiges, redaktionelles Galerie-Werkzeug statt wie ein Dashboard. Bilder stehen im Mittelpunkt, Status ist Text, Violett bleibt einziger Akzent.

**Architecture:** Gleiche Datenbindung und gleiche Funktionen (Suche, Favoriten, Liste/Raster, Apply/Cancel, Löschen, Workshop, Einstellungen). Nur die QML-Darstellung ändert sich: Textnavigation links, Kopfzeile mit Textwerkzeugen, Detail als Fließtext, Raster mit Rhythmus, Status als Textzeilen.

**Tech Stack:** PyQt6, QML (Qt 6.9+), Tests mit `unittest`, Screenshots über `scripts/screenshots.py`.

**Spec:** Designdokument aus dem Chat (Richtung B, freigegeben am 2026-11-30). Keine separate Datei.

## Global Constraints

- Designgröße bleibt 1672 × 941; kleinere Fenster skalieren wie bisher.
- Alle 114 Tests bleiben grün: `python3 -m unittest discover -s tests -t .`
- Keine neuen Texte: `app.t[...]` nur mit bestehenden Schlüsseln, `i18n.py` unverändert.
- Farben und Schrift nur aus `Theme.qml`, keine Hex-Werte in anderen Dateien.
- Schrift: Fira Sans (installiert), Gewichte Regular, SemiBold, Bold.
- Kein Commit ohne Freigabe des Users.

## Review Focus

1. Fenster kleiner als Designgröße: Inhalt skaliert, nichts wird abgeschnitten. Test: `test_scales_down_on_small_screens` (bestehend) bleibt grün.
2. Sehr lange Titel und Workshop-Namen: werden mit Auslassung gekürzt, brechen kein Layout. Test: Titel-Textelemente haben `elide`.
3. Keine Favoriten oder keine Wallpaper: sinnvoller Leerzustand statt leerer Fläche. Test: `emptyText` gesetzt, sichtbar bei leerer Liste.
4. Wallpaper ohne Vorschau: Platzhalter statt Lücke. Test: `Thumbnail` mit leerer Quelle rendert ohne Warnung.
5. Deutsche Texte sind länger als englische: Umbruch statt Überlauf. Test: Umschalten auf Deutsch lädt ohne Warnung (bestehend: `test_language_switches_live`).

## Tasks

### Task 1: Theme und Schrift

**Files:**
- Modify: `src/wallora/qml/Theme.qml`
- Test: `tests/test_ui.py`

**Interfaces:**
- Produces: `Theme.fontFamily` (string, `"Fira Sans"`), `Theme.fontRegular`, `Theme.fontSemi`, `Theme.fontBold` (ints 400, 600, 700).

- [ ] **Step 1: Failing test**

```python
def test_no_hex_outside_theme(self):
    for f in QML.glob("*.qml"):
        if f.name != "Theme.qml":
            self.assertNotRegex(f.read_text(), r'"#[0-9a-fA-F]{6}"', f.name)
```

- [ ] **Step 2: Run, expect FAIL** (noch Hex-Werte in mehreren Dateien).
- [ ] **Step 3: Tokens ergänzen.** Schriftfamilie und Gewichte als Properties in `Theme.qml`. Keine Farbänderung.
- [ ] **Step 4: Run, expect PASS** für den neuen Test, sobald Task 2 bis 6 die Hex-Werte entfernt haben. Bis dahin Test als `expectedFailure` markieren, nicht löschen.

### Task 2: Titelleiste und Seitenleiste als Textnavigation

**Files:**
- Modify: `src/wallora/qml/TitleBar.qml`, `src/wallora/qml/Sidebar.qml`

**Interfaces:**
- Consumes: `Theme.fontFamily`, `Theme.fontSemi`.
- Produces: Sidebar-Signal `tabChosen(int)` bleibt unverändert.

- [ ] **Step 1: Navigation als Text.** Icons der Navigationspunkte entfallen, aktiver Punkt wird über Schriftgewicht und Textfarbe markiert, nicht über Hintergrundfläche.
- [ ] **Step 2: Bildschirme als Textliste.** Name, Auflösung, Wallpaper-Titel als Text, Miniatur klein (48 px). Auswahl über Textfarbe.
- [ ] **Step 3: Workshop als Textlink** unten, ohne Rahmen.
- [ ] **Step 4: Run tests.** Erwartet: alle grün, `test_language_switches_live` findet weiterhin „Settings“/„Einstellungen“.

### Task 3: Kopfzeile mit Textwerkzeugen

**Files:**
- Modify: `src/wallora/qml/Main.qml` (Block „Header“ im Tab-0-Item)

**Interfaces:**
- Consumes: `window.search`, `window.favoritesOnly`, `window.grid` (unverändert).

- [ ] **Step 1: Überschrift** „Wallpapers“ in Fira Sans Bold 32 px, links.
- [ ] **Step 2: Suche** als Eingabe mit Unterstrich (2 px in `Theme.border`, bei Fokus `Theme.accent`), kein Kasten.
- [ ] **Step 3: Favoriten, Aktualisieren, Liste/Raster** als Textschalter. Aktiver Schalter über Gewicht und Unterstrich.
- [ ] **Step 4: Run tests.**

### Task 4: Detail als Fließtext

**Files:**
- Modify: `src/wallora/qml/DetailPanel.qml`

**Interfaces:**
- Consumes: `item`, `live`, `monitorLabel`; `deleteClicked()` (unverändert).

- [ ] **Step 1: Vorschau links**, 16:9, ohne Rahmen; Auswahl-Ring nur bei LIVE in `Theme.accent`.
- [ ] **Step 2: Titel groß**, darunter eine Zeile „Typ · Auflösung · Größe“ als Text, keine Icon-Reihen.
- [ ] **Step 3: Aktionen als Textschaltflächen** (Favorit, Workshop, Löschen). Löschen in `Theme.danger` als Text.
- [ ] **Step 4: Run tests.**

### Task 5: Raster mit Rhythmus

**Files:**
- Modify: `src/wallora/qml/WallpaperList.qml`

**Interfaces:**
- Consumes: `items`, `grid`, `selectedId`, `currentId` (unverändert).

**Entscheidung:** `GridView` kann keine breiteren Felder. Der Rhythmus braucht `Flow` mit fester Breite pro Kachel: jede fünfte Kachel bekommt die doppelte Breite. Das ist die einzige Abweichung von der GridView-Struktur.

- [ ] **Step 1: Kacheln ohne Rahmen**, Bild und Titel darunter, Auswahl über 2 px Akzentrahmen am Bild.
- [ ] **Step 2: Breite pro Index**: `index % 5 === 4 ? 2 * unit : unit`.
- [ ] **Step 3: Run tests.** Liste (Listenansicht) bleibt unverändert.

### Task 6: Status als Textzeilen

**Files:**
- Modify: `src/wallora/qml/Badge.qml`, `src/wallora/qml/LiveBadge.qml`, `src/wallora/qml/WallpaperList.qml`

**Interfaces:**
- `Badge` und `LiveBadge` behalten ihre Eigenschaften (`kind`, `large`, `text`), nur die Darstellung ändert sich.

- [ ] **Step 1: Pills entfallen.** LIVE, NEU und AKTUELL erscheinen als kleine Textzeilen mit Farbe nur für den Zustand: LIVE in `Theme.live`, NEU in `Theme.newText`, AKTUELL in `Theme.accentLight`.
- [ ] **Step 2: Kein Punkt, kein Rahmen.**
- [ ] **Step 3: Run tests.**

### Task 7: Tests, Screenshots, Kontrast, CHANGELOG

**Files:**
- Modify: `CHANGELOG.md` (Unreleased, Changed), `docs/screenshots/*.png` (über das Skript)

- [ ] **Step 1: Tests:** `python3 -m unittest discover -s tests -t .` → 114 OK plus neuer Hex-Test.
- [ ] **Step 2: Kontrast prüfen** mit `contrast-check.py` für jede Textfarbe auf `Theme.background`, `Theme.card` und `Theme.panel`. Erwartet: alle normalen Texte mindestens 4.5:1.
- [ ] **Step 3: Screenshots:** `python3 scripts/screenshots.py`. Bekannter Fehler: Abbruch mit Exit 134 kommt vor, einfach neu starten.
- [ ] **Step 4: CHANGELOG-Eintrag** unter `[Unreleased]`, Kategorie Changed.
- [ ] **Step 5: Kein Commit**, bis der User freigibt.

### Task 8: Antislop-Delivery-Gate und Bericht

- [ ] **Step 1:** Delivery-Gate aus dem Antislop-Skill durchgehen, Block 1 bis 4, mit Nachweis pro Punkt.
- [ ] **Step 2:** Screenshots zeigen, Befunde in den Bericht.

---

Plan geschrieben, Ausführung noch offen.
