"""UI translations. English text doubles as the key; DE holds the German version.

New strings: write them as app.t["English text"] in QML or via Backend._tr(…) in Python and
add the German version here (tests/test_i18n.py checks that nothing is missing). %1, %2 … are placeholders.
"""

LANGUAGES = ("en", "de")

DE = {
    # Title bar / tabs
    "Wallpapers": "Wallpaper",
    "Settings": "Einstellungen",
    # Sidebar
    "Left": "Links",
    "Right": "Rechts",
    "Screen": "Bildschirm",
    "Get more wallpapers": "Mehr Wallpaper holen",
    "Subscribe in the Steam Workshop": "im Steam-Workshop abonnieren",
    # Header / list
    "Search wallpapers…": "Wallpaper suchen …",
    "Favorites": "Favoriten",
    "Refresh": "Aktualisieren",
    "Minimize": "Minimieren",
    "Maximize": "Maximieren",
    "Close": "Schließen",
    "List": "Liste",
    "Grid": "Raster",
    "List refreshed – %1 new wallpaper": "Liste aktualisiert – %1 neues Wallpaper",
    "List refreshed – %1 new wallpapers": "Liste aktualisiert – %1 neue Wallpaper",
    "List refreshed – nothing new": "Liste aktualisiert – nichts Neues",
    "No favorites yet – click ♡ on a wallpaper": "Noch keine Favoriten – klicke bei einem Wallpaper auf ♡",
    "No wallpapers found": "Keine Wallpaper gefunden",
    "Character may look distorted on Linux": "Figur kann unter Linux verzerrt aussehen",
    # Badges
    "NEW": "NEU",
    "CURRENT": "AKTUELL",
    "Scene": "Szene",
    "Video": "Video",
    "4K": "4K",
    "LIVE": "LIVE",
    "LIVE ON %1": "LIVE AUF %1",
    # Details
    "Type:": "Typ:",
    "Resolution:": "Auflösung:",
    "Length:": "Länge:",
    "Size:": "Größe:",
    "Note:": "Hinweis:",
    "Wallpaper Engine moves this character with an animated skeleton.\nThe official linux-wallpaperengine can't do that yet – with wallora-renderer it appears animated.":
        "Die Figur wird in Wallpaper Engine über ein animiertes Skelett bewegt.\nDas offizielle linux-wallpaperengine kann das noch nicht – mit wallora-renderer erscheint sie animiert.",
    "Favorite": "Favorit",
    "Favorite ✓": "Favorit ✓",
    "Delete": "Löschen",
    "Click a wallpaper – it plays on your desktop right away": "Klicke ein Wallpaper an – es läuft sofort auf deinem Desktop",
    "This wallpaper doesn't run on Linux.": "Dieses Wallpaper läuft unter Linux nicht.",
    # Wallpaper settings
    "Customize": "Anpassen",
    "Changes play on your desktop right away. Apply keeps them, Cancel undoes them.":
        "Änderungen laufen sofort auf deinem Desktop. Übernehmen behält sie, Abbrechen macht sie rückgängig.",
    "Reset to defaults": "Auf Standard zurücksetzen",
    "This wallpaper has no settings Wallora can change.": "Dieses Wallpaper hat keine Einstellungen, die Wallora ändern kann.",
    "Color for “%1”": "Farbe für „%1“",
    # Live preview / apply
    "“%1” is now playing on %2": "„%1“ läuft gerade auf %2",
    "Apply keeps it  ·  Cancel restores “%1”": "Übernehmen behält es  ·  Abbrechen stellt „%1“ wieder her",
    "Apply keeps it  ·  Cancel restores the previous one": "Übernehmen behält es  ·  Abbrechen stellt das vorherige wieder her",
    "Apply": "Übernehmen",
    "Cancel": "Abbrechen",
    "Checking…": "Prüfe …",
    # Delete
    "Delete wallpaper?": "Wallpaper löschen?",
    "Steam will open the Workshop page. Click “Subscribed” there to unsubscribe – Wallora then removes the wallpaper from your PC automatically.":
        "Steam öffnet gleich die Workshop-Seite. Klicke dort auf „Abonniert“, um das Abo zu beenden – danach entfernt Wallora das Wallpaper automatisch von deinem PC.",
    "Unsubscribe from “%1” in Steam": "„%1“ in Steam abbestellen",
    "Unsubscribe from %1 wallpapers in Steam": "%1 Wallpaper in Steam abbestellen",
    "Click “Subscribed” there – it will then be deleted.": "Dort auf „Abonniert“ klicken – dann wird es gelöscht.",
    "Steam page": "Steam-Seite",
    # Settings
    "Applies to": "Gilt für",
    "·  pick another screen on the left": "·  anderen Bildschirm links auswählen",
    "Sound": "Ton",
    "Play the wallpaper's own music or sounds": "Wallpaper mit eigener Musik oder Geräuschen abspielen",
    "Volume": "Lautstärke",
    "Only when sound is on": "Nur wenn Ton an ist",
    "Frame rate (FPS)": "Bildrate (FPS)",
    "More FPS = smoother, but more GPU load": "Mehr FPS = flüssiger, aber mehr Grafikkarten-Last",
    "30 (default)": "30 (Standard)",
    "Scaling": "Skalierung",
    "How the wallpaper is fitted to the screen": "Wie das Wallpaper an den Monitor angepasst wird",
    "Fill": "Füllen",
    "Fit": "Einpassen",
    "Stretch": "Strecken",
    "Pause for fullscreen apps": "Bei Vollbild-Apps pausieren",
    "Saves power while a game or video runs fullscreen": "Spart Leistung, wenn ein Spiel oder Video im Vollbild läuft",
    "Language": "Sprache",
    "Applies to the whole app right away": "Gilt sofort für die ganze App",
    "Keep desktop icons visible": "Desktop-Symbole sichtbar lassen",
    "Changes Plasma's wallpaper, restarts the panel once": "Ändert Plasmas Hintergrund, startet die Leiste neu",
    "Only works with “Keep desktop icons visible” (below)": "Wirkt nur mit „Desktop-Symbole sichtbar lassen“ (unten)",
    "Plasma's desktop settings could not be changed.": "Die Desktop-Einstellungen von Plasma konnten nicht geändert werden.",
    "Renderer: %1": "Renderer: %1",
    "Web": "Web",
    "Version %1": "Version %1",
    # Backend messages
    "The wallpaper crashed – the previous one is running again.": "Das Wallpaper ist abgestürzt – das vorherige läuft wieder.",
    "Applied": "Übernommen",
    "Sound is off on this screen.": "Der Ton ist auf diesem Bildschirm aus.",
    "Turn sound on": "Ton einschalten",
    "The settings could not be saved.": "Die Einstellungen konnten nicht gespeichert werden.",
    "The wallpaper crashes with these settings – previous settings restored.":
        "Mit diesen Einstellungen stürzt das Wallpaper ab – alte Einstellungen wiederhergestellt.",
    "“%1” is running on %2 – choose a different wallpaper there first.":
        "„%1“ läuft gerade auf %2 – wähle dort zuerst ein anderes Wallpaper.",
    "“%1” deleted and unsubscribed in the Workshop": "„%1“ gelöscht und im Workshop abbestellt",
    "%1 wallpapers deleted and unsubscribed in the Workshop": "%1 Wallpaper gelöscht und im Workshop abbestellt",
    "Could not open the browser.": "Der Browser konnte nicht geöffnet werden.",
    "May look wrong on Linux": "Evtl. fehlerhaft unter Linux",
    "Report problem": "Problem melden",
    "The renderer reported errors for this wallpaper during the preview.\nReport it so it can be fixed.":
        "Der Renderer hat bei der Vorschau Fehler gemeldet.\nMelde das Wallpaper, damit es behoben werden kann.",
    "Could not open Steam.": "Steam konnte nicht geöffnet werden.",
}


def strings(language):
    """key → text in the requested language (English = the key itself)."""
    return dict(DE) if language == "de" else {k: k for k in DE}


def system_language():
    from PyQt6.QtCore import QLocale
    return "de" if QLocale.system().language() == QLocale.Language.German else "en"
