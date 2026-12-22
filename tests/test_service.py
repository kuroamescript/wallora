import os, subprocess, tempfile, time, unittest
from pathlib import Path
from types import SimpleNamespace

from unittest import mock

from wallora import service
from wallora.config import normalize_flags
from wallora.service import WallpaperService


class FakeSystemctl:
    def __init__(self):
        self.calls, self.active, self.restarts = [], True, 0
        self.crash_after_restart = 0   # simulated crash: NRestarts grows after the restart

    def __call__(self, *args):
        self.calls.append(args)
        if args[0] == "show":
            return SimpleNamespace(stdout=f"{self.restarts}\n", returncode=0)
        if args[0] == "is-active":
            return SimpleNamespace(stdout="", returncode=0 if self.active else 3)
        return SimpleNamespace(stdout="", returncode=0)

    def verbs(self):
        return [a[0] for a in self.calls if a[0] in ("stop", "start", "restart", "enable", "disable")]


class ServiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Path(self.tmp.name) / "wallpapers.conf"
        self.config.write_text("DP-2=1\n")
        self.systemctl = FakeSystemctl()
        self.commands, self.processes, self.waits = [], [], []
        self.program = ["sleep", "60"]

        def start(cmd):
            self.commands.append(cmd)
            process = subprocess.Popen(self.program)
            self.processes.append(process)
            return process

        def wait(seconds):
            self.waits.append(seconds)
            self.systemctl.restarts += self.systemctl.crash_after_restart

        self.workshop = Path(self.tmp.name) / "steamapps/workshop/content/431960"
        self.service = WallpaperService("DP-2", self.config, self.workshop,
                                        systemctl=self.systemctl, start=start, wait=wait,
                                        renderer="linux-wallpaperengine", log_dir=Path(self.tmp.name) / "logs")

    def tearDown(self):
        for process in self.processes:
            if process.poll() is None:
                process.kill()
            process.wait()
        self.tmp.cleanup()

    def assert_reset_before_every_start(self):
        # Manual starts count towards the unit's start limit: clear it first, or systemd refuses the start.
        for i, call in enumerate(self.systemctl.calls):
            if call[0] in ("start", "restart"):
                self.assertEqual(self.systemctl.calls[i - 1], ("reset-failed", self.service.unit), self.systemctl.calls)

    def test_start_limit_is_reset_before_every_start(self):
        self.service.preview("5")
        self.service.cancel()
        self.service.preview("6")
        self.service.apply("6")
        self.systemctl.crash_after_restart = 1
        self.service.preview("7")
        self.assertFalse(self.service.apply("7"))   # crash → rollback restart
        self.assertIn("restart", self.systemctl.verbs())
        self.assert_reset_before_every_start()

    def test_failed_config_write_brings_the_old_wallpaper_back(self):
        from unittest import mock
        self.service.preview("5")
        with mock.patch("wallora.config.write_text", side_effect=OSError(28, "No space left on device")):
            self.assertFalse(self.service.apply("5"))
        self.assertEqual(self.config.read_text(), "DP-2=1\n")
        self.assertEqual(self.systemctl.verbs()[-1], "start")
        self.assertFalse(self.service.preview_active)

    def test_prefers_wallora_renderer(self):
        installed = {"linux-wallpaperengine"}
        with mock.patch("shutil.which", side_effect=lambda name: f"/usr/bin/{name}" if name in installed else None):
            self.assertEqual(service.find_renderer(), "linux-wallpaperengine")
            installed.add("wallora-renderer")
            self.assertEqual(service.find_renderer(), "wallora-renderer")
            installed.clear()
            self.assertEqual(service.find_renderer(), "linux-wallpaperengine")   # error message names the usual one

    def test_preview_uses_the_given_renderer(self):
        self.service.renderer = "wallora-renderer"
        self.service.preview("5")
        self.assertEqual(self.commands[0][0], "wallora-renderer")

    def test_renderer_output_is_read_from_the_log(self):
        self.assertEqual(self.service.renderer_output(), "")
        self.service.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.service.log_path.write_text("ERROR: x\n")
        self.assertEqual(self.service.renderer_output(), "ERROR: x\n")

    def test_preview_stops_unit_once_and_replaces_process(self):
        self.service.preview("5")
        self.service.preview("6")
        self.assertEqual(self.systemctl.verbs(), ["stop"])
        self.assertIsNotNone(self.processes[0].poll())
        self.assertIsNone(self.processes[1].poll())
        self.assertIn(f"--bg={self.workshop / '6'}", self.commands[-1])

    def test_cancel_restarts_unit_and_keeps_config(self):
        self.service.preview("5")
        self.service.cancel()
        self.assertIsNotNone(self.processes[0].poll())
        self.assertEqual(self.systemctl.calls[-1], ("start", "wallora-wallpaper@DP-2.service"))
        self.assertEqual(self.config.read_text(), "DP-2=1\n")
        self.assertFalse(self.service.preview_active)

    def test_cancel_without_preview_does_nothing(self):
        self.service.cancel()
        self.assertEqual(self.systemctl.verbs(), [])

    def test_cancel_on_fresh_monitor_starts_nothing(self):
        self.config.write_text("")
        self.service.preview("5")
        self.service.cancel()
        self.assertEqual(self.systemctl.verbs(), ["stop"])

    def test_apply_enables_and_verifies(self):
        self.service.preview("7")
        self.assertTrue(self.service.apply(wallpaper_id="7"))
        self.assertEqual(self.config.read_text(), "DP-2=7\n")
        self.assertEqual(self.waits, [8])
        self.assertIsNotNone(self.processes[0].poll())
        self.assertEqual(self.systemctl.verbs()[-2:], ["enable", "restart"])
        self.assertFalse(self.service.preview_active)

    def test_apply_creates_missing_config(self):
        self.config.unlink()
        self.assertTrue(self.service.apply(wallpaper_id="7"))
        self.assertEqual(self.config.read_text(), "DP-2=7\n")

    def test_apply_crash_rolls_back(self):
        self.systemctl.crash_after_restart = 1
        self.assertFalse(self.service.apply(wallpaper_id="7"))
        self.assertEqual(self.config.read_text(), "DP-2=1\n")
        self.assertEqual(self.systemctl.verbs()[-2:], ["restart", "restart"])

    def test_apply_crash_on_fresh_monitor_disables_unit(self):
        self.config.write_text("")
        self.systemctl.crash_after_restart = 1
        self.assertFalse(self.service.apply(wallpaper_id="7"))
        self.assertEqual(self.config.read_text(), "")
        self.assertEqual(self.systemctl.calls[-1], ("disable", "--now", "wallora-wallpaper@DP-2.service"))

    def test_apply_inactive_rolls_back(self):
        self.systemctl.active = False
        self.assertFalse(self.service.apply(flags="--silent --scaling fit"))
        self.assertEqual(self.config.read_text(), "DP-2=1\n")

    def test_flags_are_passed_to_the_renderer(self):
        self.config.write_text("DP-2=1\nDP-2.opts=--volume 40 --fps 60\n")
        self.service.preview("5")
        # per-output flags must follow --bg, otherwise linux-wallpaperengine ignores e.g. --scaling
        # --option=value: Chromium's helper processes of web wallpapers scramble space separated values
        self.assertEqual(self.commands[0], ["linux-wallpaperengine", "--screen-root=DP-2",
                                            f"--bg={self.workshop / '5'}", "--volume=40", "--fps=60", "--noautomute",
                                            "--disable-mouse"])

    def test_property_values_are_passed_to_the_renderer(self):
        saved = self.config.parent / "properties/5.args"
        saved.parent.mkdir()
        saved.write_text("--set-property=birds=1.00000 0.50000 0.00000\n--set-property=size=1\n")
        self.service.preview("5", {"size": "2"})   # the not yet applied value wins
        self.assertEqual(self.commands[0][1:4], ["--set-property=birds=1.00000 0.50000 0.00000", "--set-property=size=2",
                                                 "--screen-root=DP-2"])

    def test_apply_saves_property_values(self):
        self.service.preview("5")
        self.assertTrue(self.service.apply(wallpaper_id="5", property_texts={"clock": "false"}))
        self.assertEqual((self.config.parent / "properties/5.args").read_text(), "--set-property=clock=false\n")
        self.service.preview("5")
        self.assertTrue(self.service.apply(wallpaper_id="5", property_texts={}))   # back to the defaults
        self.assertFalse((self.config.parent / "properties/5.args").exists())

    def test_apply_crash_restores_property_values(self):
        saved = self.config.parent / "properties/1.args"
        saved.parent.mkdir()
        saved.write_text("--set-property=clock=true\n")
        self.systemctl.crash_after_restart = 1
        self.service.preview("1")
        self.assertFalse(self.service.apply(wallpaper_id="1", property_texts={"clock": "false"}))
        self.assertEqual(saved.read_text(), "--set-property=clock=true\n")

    def test_default_flags(self):
        self.service.preview("5")
        self.assertEqual(self.commands[0][-3:], ["--silent", "--scaling=fill", "--disable-mouse"])

    def test_assets_dir_passed_when_present(self):
        assets = Path(self.tmp.name) / "steamapps/common/wallpaper_engine/assets"
        assets.mkdir(parents=True)
        self.service.preview("5")
        self.assertEqual(self.commands[0][1], f"--assets-dir={assets}")

    def test_options_on_monitor_without_wallpaper_are_just_saved(self):
        self.config.write_text("")
        self.assertTrue(self.service.apply(flags="--silent --scaling fit"))
        self.assertEqual(self.config.read_text(), "DP-2.opts=--silent --scaling fit\n")
        self.assertEqual(self.systemctl.verbs(), [])

    def test_start_failure_restores_unit(self):
        def broken(cmd):
            raise FileNotFoundError("linux-wallpaperengine")
        self.service._start = broken
        self.assertFalse(self.service.preview("5"))
        self.assertEqual(self.systemctl.verbs(), ["stop", "start"])
        self.assertFalse(self.service.preview_active)

    def test_die_with_parent_loads_no_library_in_child(self):
        import ctypes
        from unittest import mock
        from wallora import service
        with mock.patch.object(ctypes, "CDLL", side_effect=AssertionError("dlopen after fork")):
            service._die_with_parent()

    def test_preview_process_dies(self):
        self.program = ["false"]
        self.service.preview("5")
        time.sleep(0.3)
        self.assertFalse(self.service.preview_running())
        self.assertTrue(self.service.preview_active)


class RunnerScriptTest(unittest.TestCase):
    """packaging/wallora-wallpaper, which the systemd unit runs for every screen."""
    RUNNER = Path(__file__).resolve().parent.parent / "packaging/wallora-wallpaper"

    def run_runner(self, wallpaper, saved, opts="--silent --scaling=fill"):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            renderer = d / "bin/wallora-renderer"   # prints its arguments, one per line
            renderer.parent.mkdir()
            renderer.write_text('#!/bin/sh\nfor a in "$@"; do printf "%s\\n" "$a"; done\n')
            renderer.chmod(0o755)
            conf = d / "config/wallora/wallpapers.conf"
            (conf.parent / "properties").mkdir(parents=True)
            conf.write_text(f"steam.workshop=/w\nDP-1={wallpaper}\nDP-1.opts={opts}\n")
            (conf.parent / f"properties/{wallpaper}.args").write_text(saved)
            env = dict(os.environ, XDG_CONFIG_HOME=str(d / "config"), PATH=f"{renderer.parent}:/usr/bin:/bin")
            return subprocess.run(["sh", str(self.RUNNER), "DP-1"], env=env, capture_output=True, text=True,
                                  check=True).stdout.splitlines()

    def test_saved_property_values_reach_the_renderer_intact(self):
        # spaces and * stay inside their value; other options in the file are ignored; no final newline needed
        saved = "--set-property=birds=1.00000 0.50000 0.00000\n--assets-dir=/elsewhere\n--set-property=name=a *"
        self.assertEqual(self.run_runner("123", saved),
                         ["--set-property=birds=1.00000 0.50000 0.00000", "--set-property=name=a *",
                          "--screen-root=DP-1", "--bg=/w/123", "--silent", "--scaling=fill", "--disable-mouse"])

    def test_sound_on_never_mutes_itself(self):
        # The renderer's automute counts every open audio stream of another app (even a silent one) as playing:
        # with a desktop pet or a browser open the wallpaper never made a sound
        self.assertEqual(self.run_runner("123", "", "--volume=40 --scaling=fill")[-4:],
                         ["--volume=40", "--scaling=fill", "--noautomute", "--disable-mouse"])
        self.assertNotIn("--noautomute", self.run_runner("123", ""))   # silent anyway

    def test_only_workshop_ids_read_property_files(self):
        self.assertEqual(self.run_runner("abc", "--set-property=x=1\n"),
                         ["--screen-root=DP-1", "--bg=/w/abc", "--silent", "--scaling=fill", "--disable-mouse"])

    def test_same_flags_as_the_preview(self):
        # The desktop's right-click menu only opens if the wallpaper leaves the mouse alone, also with older configs
        for opts in ("--silent --scaling fill", "--volume 15 --disable-mouse", "--silent --layer background --fps 60"):
            flags = self.run_runner("123", "", opts)[2:]
            self.assertEqual(flags, normalize_flags(opts).split())
            self.assertEqual(flags.count("--disable-mouse"), 1, opts)

    def test_unit_restarts_after_a_clean_exit(self):
        # The renderer exits with 0 when the compositor goes away (KWin crash)
        self.assertIn("\nRestart=always\n", self.RUNNER.with_name("wallora-wallpaper@.service").read_text())


if __name__ == "__main__":
    unittest.main()
