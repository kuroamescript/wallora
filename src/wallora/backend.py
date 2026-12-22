"""QObject bridge between QML and the catalog/config/service modules. Exposed to QML as `app`."""
import re, subprocess, threading, time, traceback
from pathlib import Path

from PyQt6.QtCore import QFileSystemWatcher, QObject, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QDesktopServices, QGuiApplication

from . import __version__, catalog, config, i18n, kde, problems, properties
from .service import WallpaperService, find_renderer

WORKSHOP_URL = "https://steamcommunity.com/app/431960/workshop/"
ITEM_URL = "https://steamcommunity.com/sharedfiles/filedetails/?id={}"
VALID_MONITOR = re.compile(r"^[A-Za-z0-9_:-]+$")   # used in unit names and config keys
PROBLEM_CHECK_AFTER = 3   # seconds of live preview before the renderer's output is checked for errors


def shown_version(root=Path(__file__).resolve().parents[2]):
    """The release version; run from a git checkout, also how far past the last tag it is, so a test build
    never looks like the release (e.g. 0.4.1-3-g81bb072)."""
    if not (root / ".git").exists():   # installed copy: never describe some unrelated repository above it
        return __version__
    try:
        out = subprocess.run(["git", "-C", str(root), "describe", "--tags", "--dirty"],
                             capture_output=True, text=True, timeout=2).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out = ""
    return out.removeprefix("v") or __version__


def monitor_list(screens):
    """Screens from left to right, with a readable position (left/right when there are two)."""
    ordered = sorted((s for s in screens if VALID_MONITOR.match(s.name())), key=lambda s: s.geometry().x())

    def position(i):
        return None if len(ordered) == 1 else ("left", "right")[i] if len(ordered) == 2 else i + 1

    monitors = [{"name": s.name(), "position": position(i), "width": s.size().width(), "height": s.size().height()}
                for i, s in enumerate(ordered)]
    for m in monitors:
        m["label"] = monitor_label(m, i18n.strings("en"))
    return monitors


def monitor_label(monitor, strings):
    position, name = monitor.get("position"), monitor["name"]
    if position in ("left", "right"):
        return f"{strings['Left' if position == 'left' else 'Right']} – {name}"
    if isinstance(position, int):
        return f"{strings['Screen']} {position} – {name}"
    return name


def open_url(url):
    return QDesktopServices.openUrl(QUrl(url))


def open_in_steam(url):
    try:
        subprocess.Popen(["xdg-open", f"steam://openurl/{url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


class Backend(QObject):
    wallpapersChanged = pyqtSignal()
    monitorChanged = pyqtSignal()
    selectionChanged = pyqtSignal()
    configChanged = pyqtSignal()
    previewFailedChanged = pyqtSignal()
    busyChanged = pyqtSignal()
    favoritesChanged = pyqtSignal()
    previewChanged = pyqtSignal()
    languageChanged = pyqtSignal()
    pendingDeletesChanged = pyqtSignal()
    problemsChanged = pyqtSignal()
    propertiesChanged = pyqtSignal()      # which properties the shown wallpaper has
    propertyStateChanged = pyqtSignal()   # their values and which of them show
    message = pyqtSignal(str)
    _finished = pyqtSignal(bool, str, str)  # success, error text, text on success (may be empty)

    def __init__(self, service_factory=None, workshop_dir=None, config_path=None, favorites_path=None,
                 cache_path=catalog.CACHE, seen_path=None, monitors=None, acf_path=None,
                 settings_path=None, language=None, renderer=None, parent=None):
        super().__init__(parent)
        if None in (config_path, favorites_path, seen_path, settings_path):
            data = config.data_dir(config.config_home())   # ~/.config/wallora
            config_path = config_path or data / "wallpapers.conf"
            favorites_path = favorites_path or data / "favorites.json"
            seen_path = seen_path or data / "seen.json"
            settings_path = settings_path or data / "settings.json"
        self._config_path, self._favorites_path = Path(config_path), Path(favorites_path)
        self._seen_path, self._settings_path, self._cache_path = Path(seen_path), Path(settings_path), Path(cache_path)
        self._workshop = Path(workshop_dir) if workshop_dir else catalog.find_workshop_dir()
        self._acf = Path(acf_path) if acf_path else catalog.subscription_file(self._workshop)
        self._version = shown_version()

        # Language: passed explicitly (tests) > saved > system language
        saved = config.load_json(self._settings_path, {}).get("language")
        self._language = language or (saved if saved in i18n.LANGUAGES else i18n.system_language())
        self._strings = i18n.strings(self._language)

        self._store_steam_paths()
        self._renderer = renderer or find_renderer()
        factory = service_factory or (lambda m: WallpaperService(m, self._config_path, self._workshop,
                                                                 renderer=self._renderer))
        self._monitors = monitors if monitors is not None else monitor_list(QGuiApplication.screens())
        self._services = {m["name"]: factory(m["name"]) for m in self._monitors}
        primary = QGuiApplication.primaryScreen()
        names = [m["name"] for m in self._monitors]
        start = primary.name() if monitors is None and primary and primary.name() in names else names[0]
        self._monitor, self._selected, self._failed, self._busy = start, "", False, False
        self._favorites = config.load_favorites(self._favorites_path)
        # wallpapers whose preview made the renderer report errors: ID → kinds (see problems.py)
        self._problems_path = Path(cache_path).with_name("problems.json")
        self._problems = config.load_json(self._problems_path, {})
        self._excerpts = {}   # ID → renderer error lines of this session, for the problem report
        self._preview_checks = 0
        self._pending_deletes = {}   # ID → title, waiting for the user to unsubscribe in Steam
        self._items = []
        self._thread = None
        self._property_items = {}   # ID → property definitions (read on demand)
        self._drafts = {}           # ID → changed property values (key → text) until Apply or Cancel
        self._properties_for = self._selected or self.currentId
        for signal in (self.selectionChanged, self.configChanged, self.monitorChanged):
            signal.connect(self._update_property_target)

        self._debounce = QTimer(self, singleShot=True, interval=300, timeout=self._start_preview)
        self._preview_watch = QTimer(self, interval=1000, timeout=self._check_preview)
        self._reload_timer = QTimer(self, singleShot=True, interval=2000, timeout=self.reload)
        self._subscription_timer = QTimer(self, interval=2000, timeout=self._check_subscriptions)
        self._watcher = QFileSystemWatcher([str(self._workshop)] if self._workshop.is_dir() else [], self)
        self._watcher.directoryChanged.connect(lambda _: self._reload_timer.start())
        self._finished.connect(self._after_background)
        self.reload()
        self._kde_available = kde.available()
        if self._kde_available and self.kdeIntegration:   # screens connected since Wallora ran last
            self._change_plasma(lambda: kde.cover_desktops(self._settings_path))

    def _store_steam_paths(self):
        """Tell the systemd runner where the wallpapers and assets live (it can't search Steam libraries)."""
        if not self._workshop.is_dir():
            return
        text = old = self._config_text()
        text = config.set_value(text, "steam.workshop", str(self._workshop))
        assets = catalog.assets_dir(self._workshop)
        if assets.is_dir():
            text = config.set_value(text, "steam.assets", str(assets))
        if text != old:
            config.write_text(self._config_path, text)

    # --- data ------------------------------------------------------------
    @pyqtSlot()
    def reload(self):
        raw = catalog.entries(self._workshop, self._cache_path)
        if self._renderer != "wallora-renderer":   # the official renderer crashes on web wallpapers, can't run presets
            raw = [e for e in raw if e["type"] != "Web" and not e["preset"]]
        now = time.time()
        seen = config.update_seen(self._seen_path, [e["id"] for e in raw], now)
        for e in raw:
            e["seen"] = seen[e["id"]]
            e["isNew"] = now - e["seen"] < config.NEW_FOR_SECONDS
            e["favorite"] = e["id"] in self._favorites
            e["resolution"] = (f"{e['width']} × {e['height']}" + (" (4K)" if e["is4k"] else "")) if e["width"] else "—"
            e["lengthText"] = catalog.format_length(e["length"])
            e["sizeText"] = catalog.format_size(e["size"])
            e["puppet"] = e["puppet"] and self._renderer != "wallora-renderer"   # the fork animates them
        # New ones first (newest on top), then alphabetical as before
        raw.sort(key=lambda e: (not e["isNew"], -e["seen"] if e["isNew"] else 0))
        self._items = raw
        self._property_items = {}   # Steam may have updated a wallpaper
        self.wallpapersChanged.emit()
        self.propertiesChanged.emit()
        self.propertyStateChanged.emit()

    @pyqtProperty("QVariantList", notify=wallpapersChanged)
    def wallpapers(self):
        return self._items

    @pyqtProperty(str, constant=True)
    def version(self):
        return self._version

    @pyqtProperty(str, constant=True)
    def renderer(self):
        return self._renderer

    def _config_text(self):
        return config.read_text(self._config_path)

    @pyqtProperty(str, notify=configChanged)
    def currentId(self):
        return config.get_value(self._config_text(), self._monitor) or ""

    @pyqtProperty("QVariantMap", notify=configChanged)
    def currentByMonitor(self):
        text = self._config_text()
        return {m["name"]: config.get_value(text, m["name"]) or "" for m in self._monitors}

    @pyqtProperty("QVariantList", notify=languageChanged)
    def monitors(self):
        return [dict(m, label=monitor_label(m, self._strings)) if "position" in m else m for m in self._monitors]

    @pyqtProperty("QVariantMap", notify=configChanged)
    def options(self):
        return config.flags_to_options(config.get_value(self._config_text(), f"{self._monitor}.opts"))

    # --- language --------------------------------------------------------
    @pyqtProperty(str, notify=languageChanged)
    def language(self):
        return self._language

    @language.setter
    def language(self, language):
        if language == self._language or language not in i18n.LANGUAGES:
            return
        self._language, self._strings = language, i18n.strings(language)
        settings = config.load_json(self._settings_path, {})
        settings["language"] = language
        config.save_json(self._settings_path, settings)
        self.languageChanged.emit()

    @pyqtProperty("QVariantMap", notify=languageChanged)
    def t(self):
        return self._strings

    def _tr(self, key, *values):
        text = self._strings.get(key, key)
        for i, value in enumerate(values, 1):
            text = text.replace(f"%{i}", str(value))
        return text

    # --- KDE Plasma integration ------------------------------------------
    @pyqtProperty(bool, constant=True)
    def kdeAvailable(self):
        return self._kde_available

    @pyqtProperty(bool, notify=configChanged)
    def kdeIntegration(self):
        return kde.is_on(self._settings_path)

    @kdeIntegration.setter
    def kdeIntegration(self, on):
        if self._busy or on == self.kdeIntegration:
            return
        self.cancel()   # a running preview would keep its old place in KWin's stack
        text = self._config_text()
        self._change_plasma((lambda: kde.turn_on(self._settings_path, text)) if on
                            else (lambda: kde.turn_off(self._settings_path)))

    def _change_plasma(self, work):
        self._in_background(work, self._tr("Plasma's desktop settings could not be changed."))

    # --- monitor / selection -------------------------------------------
    @pyqtProperty(str, notify=monitorChanged)
    def monitor(self):
        return self._monitor

    @monitor.setter
    def monitor(self, name):
        if name == self._monitor or name not in self._services or self._busy:
            return
        self._debounce.stop()
        self._services[self._monitor].cancel()
        self._drafts.clear()
        self._monitor = name
        self.previewChanged.emit()
        self._set_selected("")
        self._set_failed(False)
        self.monitorChanged.emit()
        self.configChanged.emit()

    @pyqtProperty(str, notify=selectionChanged)
    def selectedId(self):
        return self._selected

    def _set_selected(self, wallpaper_id):
        if wallpaper_id != self._selected:
            self._selected = wallpaper_id
            self.selectionChanged.emit()

    @pyqtProperty(bool, notify=previewChanged)
    def previewActive(self):
        return self._services[self._monitor].preview_active

    @pyqtProperty(bool, notify=previewFailedChanged)
    def previewFailed(self):
        return self._failed

    def _set_failed(self, failed):
        if failed != self._failed:
            self._failed = failed
            self.previewFailedChanged.emit()

    @pyqtProperty(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    def _set_busy(self, busy):
        self._busy = busy
        self.busyChanged.emit()

    @pyqtSlot(str)
    def select(self, wallpaper_id):
        if self._busy:
            return
        self._set_selected(wallpaper_id)
        self._debounce.start()   # rapid clicking starts only the last preview

    def _start_preview(self):
        if self._selected:
            self._preview_checks = 0
            self._set_failed(False)
            service = self._services[self._monitor]
            started = service.preview(self._selected, self._drafts.get(self._selected)) is not False
            self.previewChanged.emit()
            if not started:
                self._set_failed(True)
                return
            self._preview_watch.start()

    def _check_preview(self):
        service = self._services[self._monitor]
        if not service.preview_active:
            self._preview_watch.stop()
        self._set_failed(service.preview_active and not service.preview_running())
        if service.preview_active and service.preview_running():
            self._preview_checks += 1
            if self._preview_checks == PROBLEM_CHECK_AFTER:
                self._record_problems(self._selected, service.renderer_output())

    def _record_problems(self, wallpaper_id, output):
        kinds = problems.detect(output)
        self._excerpts[wallpaper_id] = problems.excerpt(output)
        if kinds == self._problems.get(wallpaper_id, []):
            return
        if kinds:
            self._problems[wallpaper_id] = kinds
        else:
            self._problems.pop(wallpaper_id, None)
        config.save_json(self._problems_path, self._problems)
        self.problemsChanged.emit()

    # --- apply / cancel / options ---------------------------------------
    def _in_background(self, work, error_text, done_text=""):
        self._debounce.stop()
        self._preview_watch.stop()
        self._set_busy(True)

        def run():
            try:
                ok = bool(work())
            except Exception:
                traceback.print_exc()
                ok = False
            self._finished.emit(ok, error_text, done_text)

        # Not a daemon: shutdown() waits, so the check and rollback never stop half-way
        self._thread = threading.Thread(target=run)
        self._thread.start()

    def _after_background(self, ok, error_text, done_text):
        self._set_busy(False)
        self.previewChanged.emit()
        self._set_failed(False)
        self.configChanged.emit()
        if not ok or done_text:
            self.message.emit(done_text if ok else error_text)

    @pyqtSlot()
    def apply(self):
        service, wallpaper_id = self._services[self._monitor], self._selected
        if self._busy:
            return
        if self._debounce.isActive():   # Apply right after the click: preview not started yet
            self._debounce.stop()
            self._start_preview()
        draft = self._drafts.get(wallpaper_id)
        if not service.preview_active or not wallpaper_id or (wallpaper_id == self.currentId and not draft):
            self.cancel()
            return
        saved = self._saved_properties(wallpaper_id)
        texts = properties.changed_texts(self._items_of(wallpaper_id), {**saved, **draft}) if draft else None
        self._drafts.clear()
        self._in_background(lambda: service.apply(wallpaper_id=wallpaper_id, property_texts=texts),
                            self._tr("The wallpaper crashed – the previous one is running again."), self._tr("Applied"))

    @pyqtSlot()
    def cancel(self):
        if self._busy:   # the check after Apply is running – don't interfere
            return
        self._debounce.stop()
        self._preview_watch.stop()
        for service in self._services.values():
            service.cancel()
        self._drafts.clear()
        self._set_failed(False)
        self.previewChanged.emit()
        self.propertyStateChanged.emit()

    @pyqtSlot("QVariantMap")
    def applyOptions(self, changes):
        service = self._services[self._monitor]
        if self._busy:
            return
        saved = config.get_value(self._config_text(), f"{self._monitor}.opts")
        flags = config.options_to_flags(dict(self.options, **changes), saved)
        pause_changed = self.kdeIntegration and changes.get("fullscreen_pause") != self.options["fullscreen_pause"]
        if service.preview_active:
            # Save for this screen and restart the preview with it (e.g. sound on while customizing).
            # The preview shows a crash itself; Cancel then starts the old wallpaper with these options.
            try:
                config.write_text(self._config_path, config.set_value(self._config_text(), f"{self._monitor}.opts", flags))
            except OSError:
                self.message.emit(self._tr("The settings could not be saved."))
                return
            if pause_changed:
                kde.update_pause(self._config_text())
            self.configChanged.emit()
            self._start_preview()
            return

        def work():
            ok = service.apply(flags=flags)
            if ok and pause_changed:
                kde.update_pause(self._config_text())
            return ok

        self._in_background(work,
                            self._tr("The wallpaper crashes with these settings – previous settings restored."))

    def shutdown(self):
        """Called on exit: let a running check finish, then stop any preview."""
        if self._thread is not None:
            self._thread.join(timeout=15)
        for service in self._services.values():
            service.cancel()

    # --- wallpaper properties (colours, switches … the wallpaper brings along) ---
    def _items_of(self, wallpaper_id):
        if wallpaper_id not in self._property_items:
            self._property_items[wallpaper_id] = catalog.wallpaper_properties(self._workshop, wallpaper_id)
        return self._property_items[wallpaper_id]

    def _saved_properties(self, wallpaper_id):
        return properties.read(properties.args_path(self._config_path, wallpaper_id))

    def _update_property_target(self):
        """The properties belong to the wallpaper shown at the top: the selected one, else the current one."""
        target = self._selected or self.currentId
        if target != self._properties_for:
            self._properties_for = target
            self.propertiesChanged.emit()
        self.propertyStateChanged.emit()

    @pyqtProperty("QVariantList", notify=propertiesChanged)
    def propertyItems(self):
        return self._items_of(self._properties_for) if self._properties_for else []

    @pyqtProperty("QVariantMap", notify=propertyStateChanged)
    def propertyState(self):
        """key → {"value", "visible"}: the applied value, or the changed one while it is only previewed."""
        target = self._properties_for
        items = self._items_of(target) if target else []
        current = properties.values(items, {**self._saved_properties(target), **self._drafts.get(target, {})})
        return {i["key"]: {"value": current.get(i["key"]), "visible": properties.visible(i["condition"], current)}
                for i in items}

    def _show_draft(self, target):
        self._set_selected(target)   # a changed value plays on the desktop right away, like a clicked wallpaper
        self.propertyStateChanged.emit()
        self._debounce.start()

    @pyqtSlot(str, "QVariant")
    def setPropertyValue(self, key, value):
        target = self._properties_for
        item = next((i for i in self._items_of(target) if i["key"] == key), None) if target else None
        text = properties.to_text(item, value) if item and not self._busy else None
        if text is not None:
            self._drafts.setdefault(target, {})[key] = text
            self._show_draft(target)

    @pyqtSlot()
    def resetProperties(self):
        target = self._properties_for
        controls = [i for i in self._items_of(target) if i["type"] in properties.CONTROLS] if target else []
        if controls and not self._busy:
            self._drafts[target] = {i["key"]: properties.to_text(i, i["value"]) for i in controls}
            self._show_draft(target)

    # --- delete (unsubscribe in Steam + remove the files) ----------------
    @pyqtProperty("QVariantList", notify=pendingDeletesChanged)
    def pendingDeletes(self):
        return list(self._pending_deletes)

    def _title(self, wallpaper_id):
        return next((e["title"] for e in self._items if e["id"] == wallpaper_id), wallpaper_id)

    def _discard_preview(self):
        self._debounce.stop()
        self._preview_watch.stop()
        self._services[self._monitor].cancel()
        self._drafts.clear()
        self._set_selected("")
        self._set_failed(False)
        self.previewChanged.emit()

    @pyqtSlot(str)
    def deleteWallpaper(self, wallpaper_id):
        if self._busy or not wallpaper_id:
            return
        labels = {m["name"]: m["label"] for m in self.monitors}
        presets = [e["id"] for e in self._items if e["host"] == wallpaper_id]   # they run this wallpaper's files
        for used in (wallpaper_id, *presets):
            for screen in config.screens_using(self._config_text(), used):   # unplugged screens count too
                self.message.emit(self._tr("“%1” is running on %2 – choose a different wallpaper there first.",
                                           self._title(used), labels.get(screen, screen)))
                return
        if wallpaper_id == self._selected:
            self._discard_preview()
        if not open_in_steam(ITEM_URL.format(wallpaper_id)):
            self.message.emit(self._tr("Could not open Steam."))
            return
        self._pending_deletes[wallpaper_id] = self._title(wallpaper_id)
        self.pendingDeletesChanged.emit()
        self._subscription_timer.start()

    @pyqtSlot()
    def cancelDelete(self):
        self._pending_deletes.clear()
        self._subscription_timer.stop()
        self.pendingDeletesChanged.emit()

    @pyqtSlot()
    def openDeletePage(self):
        for wallpaper_id in self._pending_deletes:
            open_in_steam(ITEM_URL.format(wallpaper_id))

    def _check_subscriptions(self):
        if not self._pending_deletes:
            self._subscription_timer.stop()
            return
        try:
            subscribed = catalog.subscribed_ids(self._acf.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return
        if subscribed is None:   # file not reliably readable → rather delete nothing
            return
        done = [i for i in self._pending_deletes if i not in subscribed and catalog.delete_folder(self._workshop, i)]
        if not done:
            return
        titles = [self._pending_deletes.pop(i) for i in done]
        self.reload()
        self.pendingDeletesChanged.emit()
        self.message.emit(self._tr("“%1” deleted and unsubscribed in the Workshop", titles[0]) if len(titles) == 1
                          else self._tr("%1 wallpapers deleted and unsubscribed in the Workshop", len(titles)))
        if not self._pending_deletes:
            self._subscription_timer.stop()

    # --- favorites / Steam -----------------------------------------------
    @pyqtSlot(str)
    def toggleFavorite(self, wallpaper_id):
        self._favorites ^= {wallpaper_id}
        config.save_favorites(self._favorites_path, self._favorites)
        for e in self._items:
            e["favorite"] = e["id"] in self._favorites
        self.favoritesChanged.emit()   # deliberately no wallpapersChanged: the list would jump to the top

    @pyqtProperty("QVariantList", notify=favoritesChanged)
    def favorites(self):
        return sorted(self._favorites)

    @pyqtProperty("QVariantMap", notify=problemsChanged)
    def problems(self):
        return self._problems

    @pyqtSlot(str)
    def reportProblem(self, wallpaper_id):
        url = problems.report_url(wallpaper_id, self._title(wallpaper_id), self._version, self._renderer,
                                  self._problems.get(wallpaper_id, []), self._excerpts.get(wallpaper_id, ""))
        if not open_url(url):
            self.message.emit(self._tr("Could not open the browser."))

    @pyqtSlot()
    def openWorkshop(self):
        open_in_steam(WORKSHOP_URL)

    @pyqtSlot(str)
    def openWorkshopPage(self, wallpaper_id):
        open_in_steam(ITEM_URL.format(wallpaper_id))
