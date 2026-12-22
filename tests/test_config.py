import tempfile, unittest
from pathlib import Path
from unittest import mock

from wallora.config import (DEFAULT_OPTIONS, NEW_FOR_SECONDS, data_dir, flags_to_options, get_value, load_favorites,
                            normalize_flags, options_to_flags, read_text, save_favorites, set_value, update_seen, write_text)

TEXT = "# x\nDP-1=1\nDP-2=2\n"


class ConfigFileTest(unittest.TestCase):
    def test_get_value(self):
        self.assertEqual(get_value(TEXT, "DP-2"), "2")
        self.assertIsNone(get_value(TEXT, "DP-3"))

    def test_key_prefix_does_not_match(self):
        self.assertIsNone(get_value("DP-1.opts=--silent\n", "DP-1"))

    def test_set_value_replaces_and_keeps_comments(self):
        self.assertEqual(set_value(TEXT, "DP-1", "9"), "# x\nDP-1=9\nDP-2=2\n")

    def test_set_value_appends(self):
        self.assertTrue(set_value(TEXT, "DP-1.opts", "--silent").endswith("DP-1.opts=--silent\n"))

    def test_failed_write_keeps_the_old_file(self):
        # Disk full mid-write: the old config must survive instead of being truncated.
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "wallpapers.conf"
            path.write_text("DP-1=1\n")
            real = Path.write_text

            def partial_then_fail(self, text, *args, **kwargs):
                real(self, text[:3])
                raise OSError(28, "No space left on device")
            with mock.patch.object(Path, "write_text", partial_then_fail):
                with self.assertRaises(OSError):
                    write_text(path, "DP-1=2\nDP-2=3\n")
            self.assertEqual(path.read_text(), "DP-1=1\n")
            self.assertEqual([f.name for f in Path(d).iterdir()], ["wallpapers.conf"])

    def test_missing_file_reads_as_empty(self):
        self.assertEqual(read_text(Path(tempfile.gettempdir()) / "wallora-does-not-exist.conf"), "")


class OptionsTest(unittest.TestCase):
    def test_defaults_match_the_renderer(self):
        self.assertEqual(options_to_flags(DEFAULT_OPTIONS), "--silent --scaling=fill")

    def test_broken_hand_edited_flags_fall_back_to_defaults(self):
        for flags in ("--fps", "--volume abc", "--fps -5 --scaling", "--scaling bogus"):
            self.assertEqual(flags_to_options(flags), DEFAULT_OPTIONS, flags)
        self.assertEqual(flags_to_options("--volume 40 --fps x")["volume"], 40)

    def test_round_trip(self):
        options = dict(DEFAULT_OPTIONS, sound=True, volume=40, fps=60, scaling="fit", fullscreen_pause=False)
        self.assertEqual(options_to_flags(options), "--volume=40 --scaling=fit --fps=60 --no-fullscreen-pause")
        self.assertEqual(flags_to_options(options_to_flags(options)), options)

    def test_old_space_separated_flags_still_work(self):
        # configs written by Wallora 0.1/0.2
        self.assertEqual(flags_to_options("--volume 40 --scaling fit --fps 60"),
                         flags_to_options("--volume=40 --scaling=fit --fps=60"))
        self.assertEqual(normalize_flags("--silent --scaling fill --fps 60"), "--silent --scaling=fill --fps=60 --disable-mouse")
        self.assertEqual(normalize_flags("--volume=40 --no-fullscreen-pause"),
                         "--volume=40 --no-fullscreen-pause --noautomute --disable-mouse")   # see normalize_flags
        self.assertEqual(normalize_flags("--volume 40 --noautomute --disable-mouse"),
                         "--volume=40 --noautomute --disable-mouse")
        self.assertEqual(flags_to_options(None), DEFAULT_OPTIONS)

    def test_flags_added_by_hand_survive_saving(self):
        saved = "--silent --scaling=fill --fps 60 --disable-mouse --layer background --clamp border"
        self.assertEqual(options_to_flags(dict(DEFAULT_OPTIONS, sound=True), saved),
                         "--volume=15 --scaling=fill --layer=background --clamp border")


class DataFilesTest(unittest.TestCase):
    def test_favorites_round_trip_and_broken_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "favorites.json"
            self.assertEqual(load_favorites(path), set())
            save_favorites(path, {"1", "2"})
            self.assertEqual(load_favorites(path), {"1", "2"})
            path.write_text("{broken")
            self.assertEqual(load_favorites(path), set())

    def test_seen_first_run_marks_nothing_new(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "seen.json"
            self.assertEqual(update_seen(path, ["1", "2"], 1000), {"1": 0, "2": 0})
            self.assertEqual(update_seen(path, ["1", "2", "3"], 5000), {"1": 0, "2": 0, "3": 5000})
            # kept on the next start; removed IDs are dropped
            self.assertEqual(update_seen(path, ["3"], 9000), {"3": 5000})
            # Steam library not mounted: nothing is forgotten, or everything would count as new afterwards
            self.assertEqual(update_seen(path, [], 9500), {})
            self.assertEqual(update_seen(path, ["3"], 9900), {"3": 5000})

    def test_new_for_three_days(self):
        self.assertEqual(NEW_FOR_SECONDS, 3 * 24 * 3600)

    def test_data_dir(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(data_dir(Path(d)), Path(d) / "wallora")


if __name__ == "__main__":
    unittest.main()
