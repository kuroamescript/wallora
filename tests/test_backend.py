import json, subprocess, tempfile, time, unittest
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QTimer, QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlApplicationEngine

from unittest import mock

from wallora import backend, catalog
from wallora.backend import Backend, monitor_list

QT_APP = QGuiApplication.instance() or QGuiApplication([])
MAIN_QML = Path(__file__).resolve().parent.parent / "src/wallora/qml/Main.qml"
ASSETS = Path(__file__).resolve().parent.parent / "src/wallora/assets"

MONITORS = [{"name": "DP-1", "label": "Left – DP-1", "position": "left", "width": 2560, "height": 1440},
            {"name": "DP-2", "label": "Right – DP-2", "position": "right", "width": 1920, "height": 1080}]


def pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def acf_with(*ids):
    items = "".join(f'"{i}" {{ "subscribedby" "12345678" }}\n' for i in ids)
    return f'"AppWorkshop" {{ "WorkshopItemDetails" {{ {items} }} }}'


class FakeService:
    def __init__(self, monitor):
        self.monitor, self.previews, self.cancels, self.drafts, self.applied = monitor, [], 0, [], []
        self.preview_active = False
        self.output = ""

    def renderer_output(self):
        return self.output

    def preview(self, wallpaper_id, draft=None):
        self.previews.append(wallpaper_id)
        self.drafts.append(draft)
        self.preview_active = True

    def preview_running(self):
        return self.preview_active

    def cancel(self):
        self.cancels += 1
        self.preview_active = False

    def apply(self, wallpaper_id=None, flags=None, property_texts=None):
        self.applied.append((wallpaper_id, property_texts))
        self.preview_active = False
        return True


class Fixture:
    """Backend with fake services and a temporary workshop folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.ws = root / "ws"
        for wallpaper_id, title in (("11", "Alpha"), ("22", "Beta")):
            (self.ws / wallpaper_id).mkdir(parents=True)
            (self.ws / wallpaper_id / "project.json").write_text(json.dumps({"title": title, "type": "scene"}))
        self.config = root / "wallpapers.conf"
        self.config.write_text("DP-1=11\nDP-2=999\n")
        self.favorites = root / "favorites.json"
        self.seen = root / "seen.json"
        self.settings = root / "settings.json"
        self.acf = root / "appworkshop_431960.acf"
        self.acf.write_text(acf_with("11", "22"))
        self.services = {}
        self.opened = []
        self._open_in_steam = backend.open_in_steam
        backend.open_in_steam = lambda url: self.opened.append(url) or True
        self.b = self.make_backend(language="en")

    def make_backend(self, **overrides):
        def factory(monitor):
            self.services[monitor] = FakeService(monitor)
            return self.services[monitor]

        args = dict(service_factory=factory, workshop_dir=self.ws, config_path=self.config,
                    favorites_path=self.favorites, cache_path=Path(self.tmp.name) / "catalog.json",
                    seen_path=self.seen, monitors=MONITORS, acf_path=self.acf, settings_path=self.settings,
                    renderer="linux-wallpaperengine")   # not whatever is installed on this machine
        args.update(overrides)
        return Backend(**args)

    def tearDown(self):
        backend.open_in_steam = self._open_in_steam
        self.tmp.cleanup()

    def wait_until_idle(self):
        for _ in range(40):
            pump(50)
            if not self.b.busy:
                return


class KdeTest(Fixture, unittest.TestCase):
    """The switch and what it triggers; the changes to Plasma themselves are covered by test_kde.py."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.multiple(backend.kde, available=mock.Mock(return_value=True), cover_desktops=mock.Mock(),
                                      update_pause=mock.Mock(), turn_on=mock.Mock(side_effect=self.turn_on),
                                      turn_off=mock.Mock(side_effect=lambda path: path.write_text("{}") > 0))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.b = self.make_backend(language="en")

    @staticmethod
    def turn_on(path, _config_text):
        return path.write_text(json.dumps({backend.kde.SETTING: {}})) > 0

    def test_switch(self):
        self.assertEqual((self.b.kdeAvailable, self.b.kdeIntegration), (True, False))
        self.b.select("22")
        self.b._start_preview()
        self.b.kdeIntegration = True
        self.assertFalse(self.b.previewActive, "a running preview would stay in the wrong place")
        self.wait_until_idle()
        self.assertTrue(self.b.kdeIntegration)
        self.b.kdeIntegration = False
        self.wait_until_idle()
        self.assertFalse(self.b.kdeIntegration)

    def test_failure_is_shown_and_the_switch_stays_off(self):
        messages = []
        self.b.message.connect(messages.append)
        backend.kde.turn_on.side_effect = OSError
        with mock.patch.object(backend.traceback, "print_exc"):
            self.b.kdeIntegration = True
            self.wait_until_idle()
        self.assertEqual(messages, ["Plasma's desktop settings could not be changed."])
        self.assertFalse(self.b.kdeIntegration)

    def test_new_screens_are_covered_at_the_next_start_only_while_it_is_on(self):
        backend.kde.cover_desktops.assert_not_called()
        self.turn_on(self.settings, "")
        self.b = self.make_backend(language="en")
        self.wait_until_idle()
        backend.kde.cover_desktops.assert_called_once_with(self.settings)

    def test_kwin_learns_about_a_changed_pause_option(self):
        self.b.applyOptions({"fullscreen_pause": False})
        self.wait_until_idle()
        backend.kde.update_pause.assert_not_called()   # integration is off
        self.turn_on(self.settings, "")
        self.b.applyOptions({"fps": 60, "fullscreen_pause": self.b.options["fullscreen_pause"]})
        self.wait_until_idle()
        backend.kde.update_pause.assert_not_called()
        self.b.applyOptions({"fullscreen_pause": not self.b.options["fullscreen_pause"]})
        self.wait_until_idle()
        backend.kde.update_pause.assert_called_once()


class PropertiesTest(Fixture, unittest.TestCase):
    PROJECT = {"title": "Alpha", "type": "scene", "general": {"properties": {
        "clock": {"order": 1, "text": "Clock", "type": "bool", "value": True},
        "size": {"order": 2, "text": "Size", "type": "slider", "min": 0, "max": 2, "value": 1,
                 "condition": "clock.value == true"},
    }}}

    def setUp(self):
        super().setUp()
        (self.ws / "11/project.json").write_text(json.dumps(self.PROJECT))
        self.saved = self.config.parent / "properties/11.args"
        self.b.reload()

    def state(self):
        return {key: (s["value"], s["visible"]) for key, s in self.b.propertyState.items()}

    def test_properties_of_the_current_wallpaper(self):
        self.assertEqual([i["key"] for i in self.b.propertyItems], ["clock", "size"])
        self.assertEqual(self.state(), {"clock": (True, True), "size": (1, True)})
        self.assertTrue(next(w for w in self.b.wallpapers if w["id"] == "11")["customizable"])
        self.assertFalse(next(w for w in self.b.wallpapers if w["id"] == "22")["customizable"])
        self.b.select("22")
        self.assertEqual(self.b.propertyItems, [])

    def test_a_change_is_previewed_and_kept_with_apply(self):
        self.b.setPropertyValue("clock", False)
        self.assertEqual(self.state(), {"clock": (False, True), "size": (1, False)})   # its condition hides "size"
        pump(400)
        service = self.services["DP-1"]
        self.assertEqual((service.previews, service.drafts), (["11"], [{"clock": "false"}]))
        self.b.apply()   # the same wallpaper with changed values still counts as a change
        self.wait_until_idle()
        self.assertEqual(service.applied, [("11", {"clock": "false"})])

    def test_cancel_throws_the_changes_away(self):
        self.saved.parent.mkdir()
        self.saved.write_text("--set-property=size=2\n")
        self.b.setPropertyValue("size", 0.5)
        self.assertEqual(self.state()["size"], (0.5, True))
        self.b.cancel()
        self.assertEqual(self.state()["size"], (2, True))
        self.assertEqual(self.services["DP-1"].applied, [])

    def test_reset_goes_back_to_the_defaults(self):
        self.saved.parent.mkdir()
        self.saved.write_text("--set-property=clock=false\n--set-property=size=2\n")
        self.b.resetProperties()
        self.assertEqual(self.state(), {"clock": (True, True), "size": (1, True)})
        pump(400)
        self.b.apply()
        self.wait_until_idle()
        self.assertEqual(self.services["DP-1"].applied, [("11", {})])   # nothing left to save

    def test_values_that_do_not_fit_are_ignored(self):
        for key, value in (("clock", "yes"), ("size", "abc"), ("ghost", 1)):
            self.b.setPropertyValue(key, value)
        self.assertEqual(self.b.selectedId, "")
        pump(400)
        self.assertEqual(self.services["DP-1"].previews, [])


class BackendTest(Fixture, unittest.TestCase):
    # --- preview / selection ----------------------------------------------
    def test_rapid_clicking_is_debounced(self):
        self.b.monitor = "DP-2"
        for wallpaper_id in ("22", "11", "22"):
            self.b.select(wallpaper_id)
        pump(500)
        self.assertEqual(self.services["DP-2"].previews, ["22"])
        self.assertEqual(self.b.selectedId, "22")

    def test_switching_monitor_discards_preview(self):
        self.b.monitor = "DP-2"
        self.b.select("11")
        pump(400)
        self.b.monitor = "DP-1"
        self.assertEqual(self.services["DP-2"].cancels, 1)
        self.assertEqual(self.b.selectedId, "")

    def test_unsubscribed_current_id(self):
        self.b.monitor = "DP-2"
        self.assertEqual(self.b.currentId, "999")
        self.assertNotIn("999", [w["id"] for w in self.b.wallpapers])
        self.assertEqual(self.b.currentByMonitor, {"DP-1": "11", "DP-2": "999"})

    def test_preview_active_follows_preview(self):
        self.assertFalse(self.b.previewActive)
        self.b.select("22")
        pump(400)
        self.assertTrue(self.b.previewActive)
        self.b.cancel()
        self.assertFalse(self.b.previewActive)

    def test_apply_right_after_click(self):
        calls = []
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags=None, property_texts=None: calls.append(wallpaper_id) or True
        self.b.select("22")
        self.b.apply()   # within the 300 ms debounce
        self.wait_until_idle()
        self.assertEqual(calls, ["22"])

    # --- background check ------------------------------------------------
    def test_cancel_blocked_during_check(self):
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags=None, property_texts=None: time.sleep(0.4) or True
        messages = []
        self.b.message.connect(messages.append)
        self.b.select("22"); pump(400)
        self.b.apply()
        self.assertTrue(self.b.busy)
        cancels = self.services["DP-1"].cancels
        self.b.cancel()
        self.assertEqual(self.services["DP-1"].cancels, cancels)
        self.wait_until_idle()
        self.assertEqual(messages, ["Applied"])   # Wallora stays open and says so

    def test_shutdown_waits_for_check(self):
        finished = []
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags=None, property_texts=None: (time.sleep(0.4), finished.append(1), True)[2]
        self.b.select("22"); pump(400)
        self.b.apply()
        self.b.shutdown()
        self.assertEqual(finished, [1])

    def test_monitor_switch_blocked_during_check(self):
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags=None, property_texts=None: time.sleep(0.3) or True
        self.b.select("22"); pump(400)
        self.b.apply()
        self.b.monitor = "DP-2"
        self.assertEqual(self.b.monitor, "DP-1")
        self.wait_until_idle()

    def test_error_in_background_does_not_hang(self):
        def broken(wallpaper_id=None, flags=None, property_texts=None):
            raise RuntimeError("x")
        self.services["DP-1"].apply = broken
        messages = []
        self.b.message.connect(messages.append)
        self.b.select("22"); pump(400)
        self.b.apply()
        self.wait_until_idle()
        self.assertFalse(self.b.busy)
        self.assertEqual(len(messages), 1)

    # --- options -----------------------------------------------------------
    def test_options_during_preview_are_saved_and_previewed(self):
        # Turning the sound on while customizing a wallpaper must be heard in that preview right away
        self.b.select("22")
        pump(400)
        service = self.services["DP-1"]
        self.b.applyOptions({"sound": True})
        self.assertEqual(service.previews, ["22", "22"])   # restarted with the new flags
        self.assertEqual(service.applied, [])              # the previewed wallpaper is still not applied
        self.assertTrue(self.b.previewActive)
        self.assertTrue(self.b.options["sound"])

    def test_options_build_flags(self):
        calls = []
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags=None, property_texts=None: calls.append(flags) or True
        self.b.applyOptions({"fps": 60})
        self.wait_until_idle()
        self.assertEqual(calls, ["--silent --scaling=fill --fps=60"])

    def test_options_keep_flags_added_by_hand(self):
        self.config.write_text("DP-1=11\nDP-1.opts=--silent --scaling=fill --layer=background\n")
        calls = []
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags=None, property_texts=None: calls.append(flags) or True
        self.b.applyOptions({"fps": 60})
        self.wait_until_idle()
        self.assertEqual(calls, ["--silent --scaling=fill --fps=60 --layer=background"])

    # --- favorites, monitors, new items ------------------------------------
    def test_toggle_favorite_without_list_reset(self):
        resets = []
        self.b.wallpapersChanged.connect(lambda: resets.append(1))
        self.b.toggleFavorite("22")
        self.assertEqual(resets, [])   # the list must not be rebuilt (scroll position)
        self.assertEqual(self.b.favorites, ["22"])
        self.assertEqual(json.loads(self.favorites.read_text()), ["22"])
        self.b.toggleFavorite("22")
        self.assertEqual(self.b.favorites, [])

    def test_monitors_from_parameter(self):
        self.assertEqual([m["name"] for m in self.b.monitors], ["DP-1", "DP-2"])
        self.assertEqual(sorted(self.services), ["DP-1", "DP-2"])
        self.assertEqual(self.b.monitor, "DP-1")

    def test_monitor_labels_by_position(self):
        from PyQt6.QtCore import QRect, QSize

        class Screen:
            def __init__(self, name, x, w, h): self._name, self._x, self._w, self._h = name, x, w, h
            def name(self): return self._name
            def geometry(self): return QRect(self._x, 0, self._w, self._h)
            def size(self): return QSize(self._w, self._h)

        two = monitor_list([Screen("DP-2", 2560, 1920, 1080), Screen("DP-1", 0, 2560, 1440)])
        self.assertEqual([(m["name"], m["label"]) for m in two], [("DP-1", "Left – DP-1"), ("DP-2", "Right – DP-2")])
        self.assertEqual(monitor_list([Screen("HDMI-A-1", 0, 1920, 1080)])[0]["label"], "HDMI-A-1")
        self.assertEqual(monitor_list([Screen("bad name/1", 0, 1, 1), Screen("DP-1", 1, 1, 1)])[0]["name"], "DP-1")
        three = monitor_list([Screen("A", 0, 1, 1), Screen("B", 1, 1, 1), Screen("C", 2, 1, 1)])
        self.assertEqual([m["label"] for m in three], ["Screen 1 – A", "Screen 2 – B", "Screen 3 – C"])

    def test_new_wallpapers_on_top(self):
        self.seen.write_text(json.dumps({"11": 0}))   # not the first run: b is new
        self.b.reload()
        self.assertEqual([(w["id"], w["isNew"]) for w in self.b.wallpapers], [("22", True), ("11", False)])

    def test_version(self):
        self.assertEqual(self.b.version, backend.shown_version())

    def test_shown_version_installed_copy_is_the_release(self):
        from wallora import __version__
        from wallora.backend import shown_version
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(shown_version(Path(d)), __version__)

    def test_shown_version_in_a_checkout_names_the_commit(self):
        from wallora.backend import shown_version
        with tempfile.TemporaryDirectory() as d:
            git = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
            git("init", "-q"); git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x")
            git("tag", "v9.9.9"); git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "y")
            self.assertRegex(shown_version(Path(d)), r"^9\.9\.9-1-g[0-9a-f]+$")

    # --- delete ------------------------------------------------------------
    def test_web_wallpapers_only_with_wallora_renderer(self):
        (self.ws / "33").mkdir()
        (self.ws / "33/project.json").write_text(json.dumps({"title": "Web", "type": "web", "file": "index.html"}))
        stock = self.make_backend(language="en", renderer="linux-wallpaperengine", cache_path=Path(self.tmp.name) / "w1.json")
        fork = self.make_backend(language="en", renderer="wallora-renderer", cache_path=Path(self.tmp.name) / "w2.json")
        self.assertNotIn("33", [w["id"] for w in stock.wallpapers])   # the official renderer crashes on them
        self.assertEqual(next(w["type"] for w in fork.wallpapers if w["id"] == "33"), "Web")

    def test_presets_only_with_wallora_renderer(self):
        host = next(w["id"] for w in self.make_backend(language="en").wallpapers)
        (self.ws / "34").mkdir()
        (self.ws / "34/project.json").write_text(json.dumps({"title": "Preset", "dependency": host}))
        stock = self.make_backend(language="en", renderer="linux-wallpaperengine", cache_path=Path(self.tmp.name) / "p1.json")
        fork = self.make_backend(language="en", renderer="wallora-renderer", cache_path=Path(self.tmp.name) / "p2.json")
        self.assertNotIn("34", [w["id"] for w in stock.wallpapers])   # the official renderer can't run presets
        self.assertIn("34", [w["id"] for w in fork.wallpapers])

    def test_puppet_note_only_with_the_official_renderer(self):
        with mock.patch.object(catalog, "pkg_has_puppet", return_value=True):
            stock = self.make_backend(language="en", renderer="linux-wallpaperengine", cache_path=Path(self.tmp.name) / "c1.json")
            fork = self.make_backend(language="en", renderer="wallora-renderer", cache_path=Path(self.tmp.name) / "c2.json")
        self.assertTrue(any(w["puppet"] for w in stock.wallpapers))
        self.assertFalse(any(w["puppet"] for w in fork.wallpapers))
        self.assertEqual(fork.renderer, "wallora-renderer")

    def test_renderer_errors_mark_the_wallpaper(self):
        self.b.monitor = "DP-2"
        self.b.select("22")
        self.b._start_preview()
        self.services["DP-2"].output = "GLSL fragment unit parsing Failed: ERROR: 0:1: x\n"
        for _ in range(backend.PROBLEM_CHECK_AFTER):
            self.b._check_preview()
        self.assertEqual(self.b.problems, {"22": ["shader"]})
        again = self.make_backend(language="en")   # remembered across starts
        self.assertEqual(again.problems, {"22": ["shader"]})

    def test_clean_preview_clears_an_old_mark(self):
        self.b._problems = {"22": ["shader"]}
        self.b.monitor = "DP-2"
        self.b.select("22")
        self.b._start_preview()
        for _ in range(backend.PROBLEM_CHECK_AFTER):
            self.b._check_preview()
        self.assertEqual(self.b.problems, {})

    def test_report_problem_opens_a_prefilled_issue(self):
        opened = []
        self.b._problems = {"22": ["shader"]}
        with mock.patch.object(backend, "open_url", side_effect=lambda url: opened.append(url) or True):
            self.b.reportProblem("22")
        self.assertIn("template=wallpaper.yml", opened[0])
        self.assertIn("id%3D22", opened[0])

    def test_delete_blocked_for_running_wallpaper(self):
        messages = []
        self.b.message.connect(messages.append)
        self.b.deleteWallpaper("11")   # running on DP-1
        self.assertEqual(self.b.pendingDeletes, [])
        self.assertEqual(self.opened, [])
        self.assertIn("is running on", messages[0])

    def test_delete_blocked_for_wallpaper_of_unplugged_screen(self):
        self.config.write_text("DP-1=11\nDP-2=999\nHDMI-A-1=22\nHDMI-A-1.opts=--silent\n")
        messages = []
        self.b.message.connect(messages.append)
        self.b.deleteWallpaper("22")
        self.assertEqual(self.b.pendingDeletes, [])
        self.assertEqual(self.opened, [])
        self.assertIn("HDMI-A-1", messages[0])

    def test_delete_blocked_while_a_preset_runs_its_files(self):
        (self.ws / "34").mkdir()
        (self.ws / "34/project.json").write_text(json.dumps({"title": "Night", "dependency": "22"}))
        self.config.write_text("DP-1=34\nDP-2=11\n")
        b = self.make_backend(language="en", renderer="wallora-renderer")
        messages = []
        b.message.connect(messages.append)
        b.deleteWallpaper("22")
        self.assertEqual(b.pendingDeletes, [])
        self.assertEqual(self.opened, [])
        self.assertIn("“Night” is running on", messages[0])

    def test_delete_waits_for_unsubscribe_then_removes(self):
        messages = []
        self.b.message.connect(messages.append)
        self.b.deleteWallpaper("22")
        self.assertEqual(self.b.pendingDeletes, ["22"])
        self.assertEqual(self.opened, ["https://steamcommunity.com/sharedfiles/filedetails/?id=22"])
        self.b._check_subscriptions()           # still subscribed: nothing happens
        self.assertTrue((self.ws / "22").exists())
        self.acf.write_text(acf_with("11"))      # unsubscribed in Steam
        self.b._check_subscriptions()
        self.assertFalse((self.ws / "22").exists())
        self.assertEqual(self.b.pendingDeletes, [])
        self.assertNotIn("22", [w["id"] for w in self.b.wallpapers])
        self.assertIn("deleted", messages[-1])

    def test_delete_without_readable_subscription_file_deletes_nothing(self):
        self.b.deleteWallpaper("22")
        self.acf.write_text("broken")
        self.b._check_subscriptions()
        self.assertTrue((self.ws / "22").exists())
        self.assertEqual(self.b.pendingDeletes, ["22"])

    def test_delete_discards_preview(self):
        self.b.select("22"); pump(400)
        self.b.deleteWallpaper("22")
        self.assertFalse(self.b.previewActive)
        self.assertEqual(self.b.selectedId, "")

    def test_delete_when_steam_cannot_open(self):
        backend.open_in_steam = lambda url: False
        messages = []
        self.b.message.connect(messages.append)
        self.b.deleteWallpaper("22")
        self.assertEqual(self.b.pendingDeletes, [])
        self.assertEqual(messages, ["Could not open Steam."])

    def test_steam_paths_stored_for_the_runner(self):
        workshop = Path(self.tmp.name) / "lib/steamapps/workshop/content/431960"
        workshop.mkdir(parents=True)
        (workshop.parents[2] / "common/wallpaper_engine/assets").mkdir(parents=True)
        self.make_backend(workshop_dir=workshop)
        text = self.config.read_text()
        self.assertIn(f"steam.workshop={workshop}\n", text)
        self.assertIn(f"steam.assets={workshop.parents[2]}/common/wallpaper_engine/assets\n", text)
        self.assertIn("DP-1=11\n", text)

    def test_cancel_delete(self):
        self.b.deleteWallpaper("22")
        self.b.cancelDelete()
        self.assertEqual(self.b.pendingDeletes, [])
        self.acf.write_text(acf_with("11"))
        self.b._check_subscriptions()
        self.assertTrue((self.ws / "22").exists())

    # --- language ----------------------------------------------------------
    def test_switch_language(self):
        changes = []
        self.b.languageChanged.connect(lambda: changes.append(1))
        self.assertEqual(self.b.t["Apply"], "Apply")
        self.b.language = "de"
        self.assertEqual(changes, [1])
        self.assertEqual(self.b.t["Apply"], "Übernehmen")
        self.assertEqual([m["label"] for m in self.b.monitors], ["Links – DP-1", "Rechts – DP-2"])
        messages = []
        self.b.message.connect(messages.append)
        self.b.deleteWallpaper("11")
        self.assertIn("läuft gerade auf Links – DP-1", messages[0])

    def test_language_is_saved(self):
        self.b.language = "de"
        self.assertEqual(self.make_backend().language, "de")

    def test_unknown_language_ignored(self):
        self.b.language = "xx"
        self.assertEqual(self.b.language, "en")


class QmlTest(Fixture, unittest.TestCase):
    """The real Main.qml against a backend with fake services."""

    def load(self):
        engine = QQmlApplicationEngine()
        warnings = []
        engine.warnings.connect(lambda ws: warnings.extend(w.toString() for w in ws))
        engine.rootContext().setContextProperty("app", self.b)
        engine.rootContext().setContextProperty("assetsUrl", QUrl.fromLocalFile(str(ASSETS)).toString())
        engine.load(QUrl.fromLocalFile(str(MAIN_QML)))
        pump(300)
        self.addCleanup(lambda: [o.deleteLater() for o in engine.rootObjects()] and pump(50))
        return engine, warnings

    def test_loads_without_warnings(self):
        engine, warnings = self.load()
        self.assertTrue(engine.rootObjects(), warnings)
        self.assertEqual(warnings, [])

    def test_scales_down_on_small_screens(self):
        from PyQt6.QtQuick import QQuickItem
        engine, _ = self.load()
        window = engine.rootObjects()[0]
        self.assertLessEqual(window.property("minimumWidth"), 1200)
        self.assertLessEqual(window.property("minimumHeight"), 675)
        window.setWidth(1200)
        window.setHeight(675)
        pump(100)
        content = window.findChild(QQuickItem, "content")
        self.assertIsNotNone(content)
        # The layout keeps its design size and is scaled to fill the window exactly.
        self.assertGreaterEqual(content.width(), 1671)
        self.assertAlmostEqual(content.width() * content.scale(), 1200, delta=1)
        self.assertAlmostEqual(content.height() * content.scale(), 675, delta=1)

    def test_every_control_has_a_name_and_takes_focus(self):
        # Every control is a Clickable: Tab reaches it and a screen reader announces its name (R-32, R-39)
        from PyQt6.QtQuick import QQuickItem
        engine, _ = self.load()
        window = engine.rootObjects()[0]
        controls = [o for o in window.findChildren(QQuickItem)
                    if o.metaObject().className().startswith("Clickable")]
        self.assertGreater(len(controls), 10)
        for c in controls:
            self.assertTrue(c.property("label"), "control without accessible name")
            self.assertTrue(c.property("activeFocusOnTab"), c.property("label"))

    def test_enter_activates_the_focused_control(self):
        # Keyboard path, not just the mouse: focus the favorites filter and press Enter
        from PyQt6.QtQuick import QQuickItem
        from PyQt6.QtTest import QTest
        from PyQt6.QtCore import Qt
        engine, _ = self.load()
        window = engine.rootObjects()[0]
        favorites = next(o for o in window.findChildren(QQuickItem)
                         if o.metaObject().className().startswith("Clickable") and o.property("label") == "Favorites")
        favorites.forceActiveFocus()
        pump(50)
        self.assertFalse(window.property("favoritesOnly"))
        QTest.keyClick(window, Qt.Key.Key_Return)
        pump(50)
        self.assertTrue(window.property("favoritesOnly"))

    def test_sound_switch_and_apply_on_the_settings_page(self):
        # The user's path: Settings, switch the sound on, Apply -> the renderer flags lose --silent
        from PyQt6.QtQuick import QQuickItem
        from PyQt6.QtTest import QTest
        from PyQt6.QtCore import Qt
        flags = []
        self.services["DP-1"].apply = lambda wallpaper_id=None, flags_=None, property_texts=None, **kw: flags.append(kw.get("flags", flags_)) or True
        engine, _ = self.load()
        window = engine.rootObjects()[0]
        window.setProperty("tab", 1)
        pump(100)
        def press(label):
            control = next(o for o in window.findChildren(QQuickItem)
                           if o.metaObject().className().startswith("Clickable") and o.property("label") == label
                           and o.isVisible())
            control.forceActiveFocus()
            QTest.keyClick(window, Qt.Key.Key_Return)
            pump(50)
        press("Sound")
        press("Apply")
        self.wait_until_idle()
        self.assertEqual(len(flags), 1)
        self.assertNotIn("--silent", flags[0])

    def test_language_switches_live(self):
        from PyQt6.QtQuick import QQuickItem
        engine, _ = self.load()
        window = engine.rootObjects()[0]

        def texts():
            return {o.property("text") for o in window.findChildren(QQuickItem)
                    if o.metaObject().className().startswith("QQuickText")}
        self.assertIn("Settings", texts())
        self.b.language = "de"
        pump(100)
        self.assertIn("Einstellungen", texts())
        self.assertNotIn("Settings", texts())


class PropertiesPanelTest(Fixture, unittest.TestCase):
    """The settings panel in the real Main.qml, with one setting of every kind."""
    PROJECT = {"title": "Alpha", "type": "scene", "general": {"properties": {
        "look": {"order": 0, "text": "<b>Look</b>", "type": "group"},
        "about": {"order": 1, "text": "Pick what you like", "type": "text"},
        "clock": {"order": 2, "text": "Clock", "type": "bool", "value": True},
        "size": {"order": 3, "text": "Size", "type": "slider", "min": 0, "max": 2, "value": 1,
                 "condition": "clock.value"},
        "tint": {"order": 4, "text": "Tint", "type": "color", "value": "1 0.5 0"},
        "mode": {"order": 5, "text": "Mode", "type": "combo", "value": "b",
                 "options": [{"label": "A", "value": "a"}, {"label": "B", "value": "b"}]},
        "name": {"order": 6, "text": "Name", "type": "textinput", "value": "Marin"},
    }}}
    load = QmlTest.load

    def setUp(self):
        super().setUp()
        (self.ws / "11/project.json").write_text(json.dumps(self.PROJECT))
        self.b.reload()
        engine, self.warnings = self.load()
        self.window = engine.rootObjects()[0]
        self.window.setProperty("customizing", True)
        pump(200)

    def find(self, prefix, **props):
        # Walk the visual tree: Repeater rows are not QObject children, findChildren misses them
        from PyQt6.QtQuick import QQuickItem
        found, todo = [], [self.window.findChild(QQuickItem, "content")]
        while todo:
            item = todo.pop()
            todo += item.childItems()
            if item.metaObject().className().startswith(prefix) and all(item.property(k) == v for k, v in props.items()):
                found.append(item)
        return found

    def press(self, item, key):
        from PyQt6.QtTest import QTest
        item.forceActiveFocus()
        pump(50)
        QTest.keyClick(self.window, key)
        pump(100)

    def value(self, key):
        return self.b.propertyState[key]["value"]

    def test_every_kind_of_setting_shows_without_warnings(self):
        panel = self.find("PropertiesPanel")[0]
        self.assertTrue(panel.isVisible())
        self.assertEqual(self.warnings, [])
        texts = {o.property("text") for o in self.find("QQuickText") if o.isVisible()}
        self.assertTrue({"Look", "Pick what you like", "Clock", "Size", "Tint", "Mode", "Name"} <= texts, texts)
        self.assertEqual({c.property("label"): c.property("checked") for c in self.find("Clickable")
                          if c.property("label").startswith("Mode: ")}, {"Mode: A": False, "Mode: B": True})
        self.assertEqual(self.find("QQuickTextInput", text="Marin")[0].property("maximumLength"), 1000)
        swatch = self.find("Clickable", label="Tint: #ff8000")[0].parentItem()
        self.assertEqual(swatch.property("color").name(), "#ff8000")
        self.assertTrue(self.find("ValueSlider", label="Size")[0].property("activeFocusOnTab"))

    def test_sound_off_is_shown_and_turned_on_from_the_panel(self):
        # Music settings are useless while the screen is silent: the panel says so and turns the sound on itself
        from PyQt6.QtCore import Qt
        flags = []
        self.services["DP-1"].apply = lambda **kw: flags.append(kw.get("flags")) or True
        switch = [c for c in self.find("Clickable", label="Turn sound on") if c.isVisible()]
        self.assertEqual(len(switch), 1)
        self.press(switch[0], Qt.Key.Key_Return)
        self.wait_until_idle()
        self.assertNotIn("--silent", flags[0])   # the fake service saves nothing, so the flags are the proof

    def test_keyboard_changes_values_and_esc_closes(self):
        from PyQt6.QtCore import Qt
        self.press(self.find("ValueSlider", label="Size")[0], Qt.Key.Key_Right)
        self.assertAlmostEqual(self.value("size"), 1.02)
        self.press(self.find("Clickable", label="Mode: A")[0], Qt.Key.Key_Return)
        self.assertEqual(self.value("mode"), "a")
        self.press(self.find("Clickable", label="Clock")[0], Qt.Key.Key_Space)
        self.assertIs(self.value("clock"), False)
        self.assertFalse(self.find("ValueSlider", label="Size")[0].isVisible())   # its condition hides it
        self.press(self.find("Clickable", label="Reset to defaults")[0], Qt.Key.Key_Return)
        self.assertEqual((self.value("clock"), self.value("size")), (True, 1))
        self.press(self.find("Clickable", label="Clock")[0], Qt.Key.Key_Escape)
        self.assertFalse(self.window.property("customizing"))
        self.assertTrue(self.find("Clickable", label="Customize")[0].hasActiveFocus())
        self.assertEqual(self.warnings, [])


if __name__ == "__main__":
    unittest.main()
