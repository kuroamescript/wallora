import json, subprocess, tempfile, unittest
from pathlib import Path
from unittest import mock

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtQml import QJSEngine

from wallora import kde

ROOT = Path(__file__).resolve().parent.parent
KWIN_SCRIPT, PLASMA_WALLPAPER = ROOT / "packaging/kwin-script", ROOT / "packaging/plasma-wallpaper"
QT_APP = QCoreApplication.instance() or QCoreApplication([])


def javascript(source):
    """Runs JavaScript with Qt's engine, like KWin and Plasma do, and returns the last value."""
    engine = QJSEngine()   # has to outlive the result
    result = engine.evaluate(source)
    if result.isError():
        raise AssertionError(result.toString())
    return result.toVariant()


class FakePlasma:
    """Stands in for the command line: executes the desktop scripts, records everything else."""

    def __init__(self, desktops, plasma_unit=True, fail=None):
        self.desktops, self.plasma_unit, self.fail, self.calls = desktops, plasma_unit, fail, []

    def __call__(self, *cmd, check=True):
        self.calls.append(" ".join(cmd))
        if self.fail and self.fail in self.calls[-1]:
            raise subprocess.CalledProcessError(1, cmd)
        out, code = "", 0
        if "evaluateScript" in cmd:
            out, self.desktops = javascript(f"""
                let out = ""; const print = text => out += text
                const all = {json.dumps(self.desktops)}.map(d => ({{ id: d[0], wallpaperPlugin: d[1] }}))
                const desktops = () => all;
                (() => {{ {cmd[-1]} }})();
                [out, all.map(d => [d.id, d.wallpaperPlugin])]""")
            out = json.dumps({"type": "s", "data": [out]})
        elif "is-active" in cmd:
            code = 0 if self.plasma_unit else 3
        return subprocess.CompletedProcess(cmd, code, out, "")

    def index(self, part):
        return next(i for i, call in enumerate(self.calls) if part in call)

    def called(self, part):
        return any(part in call for call in self.calls)


class IntegrationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = Path(tmp.name) / "settings.json"
        self.settings.write_text('{"language": "de"}')

    def test_turning_on_and_off_leaves_plasma_as_it_was(self):
        plasma = FakePlasma([[43, "org.kde.image"], [44, "org.kde.slideshow"]])
        self.assertFalse(kde.is_on(self.settings))
        self.assertTrue(kde.turn_on(self.settings, "DP-2.opts=--silent --no-fullscreen-pause\n", plasma))
        self.assertTrue(kde.is_on(self.settings))
        self.assertEqual([plugin for _, plugin in plasma.desktops], [kde.WALLPAPER] * 2)
        self.assertTrue(plasma.called("--group Plugins --key walloraEnabled true"))
        self.assertTrue(plasma.called("keepRunning DP-2"))
        self.assertLess(plasma.index("walloraEnabled"), plasma.index("reconfigure"))
        # Plasma's unit allows three starts per minute; one more and the panel would be gone
        self.assertEqual(plasma.index("reset-failed plasma-plasmashell.service") + 1,
                         plasma.index("restart plasma-plasmashell.service"))

        plasma.calls.clear()
        self.assertTrue(kde.turn_off(self.settings, plasma))
        self.assertEqual(plasma.desktops, [[43, "org.kde.image"], [44, "org.kde.slideshow"]])
        self.assertEqual(json.loads(self.settings.read_text()), {"language": "de"})
        self.assertTrue(plasma.called("--key walloraEnabled --delete"))
        # KWin must have dropped the script before the wallpapers restart, and systemd restarts no frozen unit
        self.assertLess(plasma.index("unloadScript"), plasma.index("thaw"))
        self.assertLess(plasma.index("thaw"), plasma.index("try-restart wallora-wallpaper@*.service"))
        self.assertLess(plasma.index("reset-failed"), plasma.index("try-restart"))   # restarts count towards the start limit

    def test_a_screen_connected_later_is_covered_too(self):
        plasma = FakePlasma([[43, "org.kde.slideshow"]])
        kde.turn_on(self.settings, "", plasma)
        plasma.calls.clear()
        kde.cover_desktops(self.settings, plasma)
        self.assertFalse(plasma.called("restart"), "nothing new: Plasma must not restart")
        plasma.desktops.append([50, "org.kde.image"])
        kde.cover_desktops(self.settings, plasma)
        self.assertTrue(plasma.called("restart"))
        kde.turn_off(self.settings, plasma)
        self.assertEqual(plasma.desktops, [[43, "org.kde.slideshow"], [50, "org.kde.image"]])

    def test_a_desktop_changed_by_the_user_is_left_alone_when_turning_off(self):
        plasma = FakePlasma([[43, "org.kde.image"]])
        kde.turn_on(self.settings, "", plasma)
        plasma.desktops = [[43, "org.kde.color"], [60, kde.WALLPAPER]]
        kde.turn_off(self.settings, plasma)
        self.assertEqual(plasma.desktops, [[43, "org.kde.color"], [60, "org.kde.image"]])

    def test_stays_off_when_plasma_refuses(self):
        plasma = FakePlasma([[43, "org.kde.image"]], fail="evaluateScript")
        with self.assertRaises(subprocess.CalledProcessError):
            kde.turn_on(self.settings, "", plasma)
        self.assertFalse(kde.is_on(self.settings))
        self.assertFalse(plasma.called("kwriteconfig6"))

    def test_plasma_started_without_systemd(self):
        with mock.patch.object(kde.subprocess, "Popen") as popen:
            kde.turn_on(self.settings, "", FakePlasma([[43, "org.kde.image"]], plasma_unit=False))
        self.assertEqual(popen.call_args.args[0], ["plasmashell", "--replace"])

    def test_only_offered_on_plasma_wayland_with_the_packages_installed(self):
        plasma = {"XDG_CURRENT_DESKTOP": "KDE", "WAYLAND_DISPLAY": "wayland-0"}
        for env, tool, package, expected in ((plasma, "/usr/bin/x", "/x", True), (plasma, None, "/x", False),
                                             (plasma, "/usr/bin/x", "", False),
                                             (dict(plasma, XDG_CURRENT_DESKTOP="GNOME"), "/usr/bin/x", "/x", False),
                                             (dict(plasma, WAYLAND_DISPLAY=""), "/usr/bin/x", "/x", False)):
            with mock.patch.dict(kde.os.environ, env), mock.patch.object(kde.shutil, "which", return_value=tool), \
                    mock.patch.object(kde.QStandardPaths, "locate", return_value=package):
                self.assertEqual(kde.available(), expected, (env, tool, package))


class PackagesTest(unittest.TestCase):
    def test_installed_under_the_ids_wallora_switches(self):
        install = (ROOT / "install.sh").read_text()
        for package, plugin_id in ((KWIN_SCRIPT, kde.SCRIPT), (PLASMA_WALLPAPER, kde.WALLPAPER)):
            self.assertEqual(json.loads((package / "metadata.json").read_text())["KPlugin"]["Id"], plugin_id)
        self.assertIn(f"kwin/scripts/{kde.SCRIPT}\"", install)
        self.assertIn(f"plasma/wallpapers/{kde.WALLPAPER}\"", install)


class KWinScriptTest(unittest.TestCase):
    STUB = """
        const calls = [], below = [];
        const signal = () => { const slots = []; const s = (...a) => slots.forEach(f => f(...a)); s.connect = f => slots.push(f); return s; };
        const win = (cls, desktop) => ({ resourceClass: cls, desktopWindow: desktop, normalWindow: !desktop, fullScreen: false,
                                         minimized: false, fullScreenChanged: signal(), minimizedChanged: signal() });
        const plasma = win("plasmashell", true), wallpaper = win("linux-wallpaperengine", true), game = win("game", false);
        const workspace = { stackingOrder: [plasma, wallpaper, game], windowList: () => workspace.stackingOrder, activeWindow: game,
                            screens: [{ name: "DP-1" }, { name: "DP-2" }], constrain: (a, b) => below.push([a, b]),
                            windowAdded: signal(), windowActivated: signal(), screensChanged: signal() };
        const readConfig = () => "KEEP";
        const callDBus = (...a) => calls.push(a[3] + " " + a[4]);
    """

    def run_script(self, actions, keep=""):
        script = (KWIN_SCRIPT / "contents/code/main.js").read_text()
        return javascript(self.STUB.replace("KEEP", keep) + script + "\n" + actions)

    def test_wallpaper_stays_below_plasmas_desktop(self):
        self.assertTrue(self.run_script("below.length > 0 && below.every(([a, b]) => a === wallpaper && b === plasma)"))
        self.assertTrue(self.run_script("""
            const restarted = win("linux-wallpaperengine", true); below.length = 0;
            workspace.stackingOrder.push(restarted); workspace.windowAdded(restarted);
            below.length === 1 && below[0][0] === restarted && below[0][1] === plasma"""))

    def test_fullscreen_freezes_and_thaws(self):
        unit = "Unit wallora-wallpaper@{}.service".format
        thaw = ["Thaw" + unit("DP-1"), "Thaw" + unit("DP-2")]
        self.assertEqual(self.run_script("calls"), thaw)   # a script restarted in the middle of a game starts clean
        full = "calls.length = 0; game.fullScreen = true; game.fullScreenChanged(); "
        self.assertEqual(self.run_script(full + "calls"), ["Freeze" + unit("DP-1"), "Freeze" + unit("DP-2")])
        self.assertEqual(self.run_script(full + "calls", keep="DP-2,HDMI-A-1"), ["Freeze" + unit("DP-1")])
        self.assertEqual(self.run_script(full + "calls.length = 0; workspace.activeWindow = null; workspace.windowActivated(); calls",
                                         keep="DP-2"), thaw)


if __name__ == "__main__":
    unittest.main()
