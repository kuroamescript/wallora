import json, struct, subprocess, tempfile, unittest
from pathlib import Path
from unittest import mock

from wallora import catalog
from wallora.catalog import (delete_folder, entries, find_workshop_dir, format_length, format_size, pkg_resolution,
                             steam_libraries, subscribed_ids, subscription_file)


def pascal(text):
    data = text.encode()
    return struct.pack("<I", len(data)) + data


def pkg_bytes(scene, extra=()):
    files = [("materials/x.tex", b"\0" * 10), *[(name, b"MDLV0017\0") for name in extra],
             ("scene.json", json.dumps(scene).encode())]
    header, data = pascal("PKGV0020") + struct.pack("<I", len(files)), b""
    for name, content in files:
        header += pascal(name) + struct.pack("<II", len(data), len(content))
        data += content
    return header + data


SCENE = {"general": {"orthogonalprojection": {"width": 3840, "height": 2160}}}


class PkgTest(unittest.TestCase):
    def test_reads_resolution(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "scene.pkg"
            path.write_bytes(pkg_bytes(SCENE))
            self.assertEqual(pkg_resolution(path), (3840, 2160))
            path.write_bytes(pkg_bytes(SCENE)[:30])
            self.assertIsNone(pkg_resolution(path))

    def test_does_not_read_the_whole_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "scene.pkg"
            path.write_bytes(pkg_bytes(SCENE))
            with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("whole file read")):
                self.assertEqual(pkg_resolution(path), (3840, 2160))


class EntriesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        ws = self.ws = Path(self.tmp.name) / "ws"
        (ws / "1").mkdir(parents=True)
        (ws / "1/scene.pkg").write_bytes(pkg_bytes({"general": {}}))
        (ws / "1/preview.gif").write_bytes(b"GIF")
        (ws / "1/project.json").write_text(json.dumps(
            {"title": "Zeta 4K", "type": "Scene", "file": "scene.json", "preview": "preview.gif"}))
        (ws / "2").mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x240:d=2",
                        "-t", "2", str(ws / "2/v.mp4")], check=True)
        (ws / "2/preview.jpg").write_bytes(b"JPG")
        (ws / "2/project.json").write_text(json.dumps(
            {"title": "alpha", "type": "video", "file": "v.mp4", "preview": "preview.jpg"}), encoding="utf-8-sig")
        (ws / "3").mkdir()   # still downloading: no project.json
        (ws / "4").mkdir()
        (ws / "4/project.json").write_text("{broken")
        self.cache = Path(self.tmp.name) / "cache/catalog.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_valid_items_sorted(self):
        result = entries(self.ws, self.cache)
        self.assertEqual([x["title"] for x in result], ["alpha", "Zeta 4K"])
        alpha, zeta = result
        self.assertEqual((alpha["type"], alpha["width"], alpha["height"]), ("Video", 320, 240))
        self.assertAlmostEqual(alpha["length"], 2.0, delta=0.1)
        self.assertEqual(alpha["preview"], (self.ws / "2/preview.jpg").as_uri())
        self.assertFalse(alpha["is4k"])
        self.assertEqual(zeta["type"], "Scene")
        self.assertTrue(zeta["is4k"])
        self.assertIsNone(zeta["length"])
        self.assertGreater(alpha["size"], 0)
        self.assertEqual(alpha["workshop_url"], "https://steamcommunity.com/sharedfiles/filedetails/?id=2")

    def test_file_null_does_not_crash(self):
        (self.ws / "5").mkdir()
        (self.ws / "5/project.json").write_text(json.dumps({"title": "Null", "type": "video", "file": None}))
        self.assertIn("Null", [x["title"] for x in entries(self.ws, self.cache)])

    def test_puppet_character_detected(self):
        (self.ws / "6").mkdir()
        (self.ws / "6/scene.pkg").write_bytes(pkg_bytes(SCENE, extra=["models/head_puppet.mdl"]))
        (self.ws / "6/project.json").write_text(json.dumps({"title": "Puppet", "type": "scene"}))
        result = {x["title"]: x for x in entries(self.ws, self.cache)}
        self.assertTrue(result["Puppet"]["puppet"])
        self.assertFalse(result["Zeta 4K"]["puppet"])
        self.assertFalse(result["alpha"]["puppet"])

    def test_old_cache_without_puppet_is_refreshed(self):
        entries(self.ws, self.cache)
        cache = json.loads(self.cache.read_text())
        for value in cache.values():
            value.pop("puppet", None)
        self.cache.write_text(json.dumps(cache))
        self.assertIn("puppet", entries(self.ws, self.cache)[0])

    def test_hostile_items_are_skipped(self):
        (self.ws / "7").mkdir()
        (self.ws / "7/scene.pkg").write_bytes(pkg_bytes({"general": {"orthogonalprojection": {"width": 1e999, "height": 1}}}))
        (self.ws / "7/project.json").write_text(json.dumps({"title": "Inf", "type": "scene"}))
        (self.ws / "8").mkdir()
        (self.ws / "8/project.json").write_text("[" * 100000 + "]" * 100000)
        (self.ws / "-rf").mkdir()
        (self.ws / "-rf/project.json").write_text(json.dumps({"title": "Option", "type": "scene"}))
        titles = [x["title"] for x in entries(self.ws, self.cache)]
        self.assertIn("Inf", titles)
        self.assertNotIn("Option", titles)   # only numeric Workshop IDs are valid

    def test_preview_outside_folder_is_ignored(self):
        (self.ws / "9").mkdir()
        (self.ws / "9/project.json").write_text(json.dumps({"title": "Esc", "type": "scene", "preview": "../1/preview.gif"}))
        item = next(x for x in entries(self.ws, self.cache) if x["title"] == "Esc")
        self.assertEqual(item["preview"], "")

    def test_web_wallpapers_are_listed(self):
        (self.ws / "13").mkdir()
        (self.ws / "13/index.html").write_text("<html></html>")
        (self.ws / "13/project.json").write_text(json.dumps({"title": "Page", "type": "web", "file": "index.html"}))
        page = next(x for x in entries(self.ws, self.cache) if x["title"] == "Page")
        self.assertEqual((page["type"], page["width"], page["puppet"]), ("Web", None, False))

    def test_presets_are_listed_as_their_host(self):
        (self.ws / "14").mkdir()
        (self.ws / "14/project.json").write_text(json.dumps(
            {"title": "Night", "dependency": "1", "preset": {"speed": 0.5}, "preview": "preview.jpg"}))
        (self.ws / "15").mkdir()   # host not downloaded yet
        (self.ws / "15/project.json").write_text(json.dumps({"title": "Waiting", "type": "preset", "dependency": "99"}))
        (self.ws / "16").mkdir()   # hostile dependency
        (self.ws / "16/project.json").write_text(json.dumps({"title": "Escape", "dependency": "../1"}))
        result = {x["title"]: x for x in entries(self.ws, self.cache)}
        self.assertEqual((result["Night"]["type"], result["Night"]["preset"], result["Zeta 4K"]["preset"]),
                         ("Scene", True, False))
        self.assertNotIn("Waiting", result)
        self.assertNotIn("Escape", result)

    def test_invalid_preview_names_do_not_break_the_scan(self):
        for wallpaper_id, preview in (("10", "x\u0000.jpg"), ("11", "\ud800.jpg"), ("12", "a" * 300 + ".jpg")):
            (self.ws / wallpaper_id).mkdir()
            (self.ws / wallpaper_id / "project.json").write_text(
                json.dumps({"title": f"Bad {wallpaper_id}", "type": "scene", "preview": preview}))
        result = {x["title"]: x for x in entries(self.ws, self.cache)}
        for wallpaper_id in ("10", "11", "12"):
            self.assertEqual(result[f"Bad {wallpaper_id}"]["preview"], "")
        self.assertIn("alpha", result)

    def test_video_probed_again_when_first_probe_failed(self):
        # e.g. ffmpeg was installed after the first start
        with mock.patch.object(catalog, "video_info", return_value=None):
            alpha = next(x for x in entries(self.ws, self.cache) if x["title"] == "alpha")
        self.assertIsNone(alpha["width"])
        alpha = next(x for x in entries(self.ws, self.cache) if x["title"] == "alpha")
        self.assertEqual(alpha["width"], 320)

    def test_cache_avoids_ffprobe(self):
        entries(self.ws, self.cache)
        with mock.patch.object(catalog, "video_info") as video_info:
            entries(self.ws, self.cache)
        video_info.assert_not_called()


ACF = """"AppWorkshop"
{
	"appid"		"431960"
	"WorkshopItemDetails"
	{
		"111"
		{
			"manifest"		"1"
			"subscribedby"		"12345678"
		}
		"222"
		{
			"manifest"		"2"
			"subscribedby"		"0"
		}
		"333"
		{
			"manifest"		"3"
		}
	}
}
"""


class SteamTest(unittest.TestCase):
    def test_subscribed_ids(self):
        self.assertEqual(subscribed_ids(ACF), {"111"})

    def test_broken_or_empty_file_is_unknown(self):
        self.assertIsNone(subscribed_ids(""))
        self.assertIsNone(subscribed_ids('"AppWorkshop" { "appid" "431960" }'))
        self.assertIsNone(subscribed_ids('"AppWorkshop" { "WorkshopItemDetails" { "1" { '))

    def test_delete_folder_only_accepts_workshop_ids(self):
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d) / "431960"
            (ws / "123").mkdir(parents=True)
            (ws / "123/scene.pkg").write_bytes(b"x")
            (Path(d) / "important").mkdir()
            self.assertFalse(delete_folder(ws, "../important"))
            self.assertFalse(delete_folder(ws, ""))
            self.assertTrue((Path(d) / "important").exists())
            self.assertTrue(delete_folder(ws, "123"))
            self.assertFalse((ws / "123").exists())
            self.assertTrue(delete_folder(ws, "123"))   # already gone = done

    def test_workshop_dir_found_in_second_library(self):
        with tempfile.TemporaryDirectory() as d:
            root, second = Path(d) / "Steam", Path(d) / "Games"
            (root / "steamapps").mkdir(parents=True)
            (second / "steamapps/workshop/content/431960").mkdir(parents=True)
            (root / "steamapps/libraryfolders.vdf").write_text(
                f'"libraryfolders" {{ "0" {{ "path" "{root}" }} "1" {{ "path" "{second}" }} }}')
            self.assertEqual(steam_libraries([root]), [root, second])
            found = find_workshop_dir([root])
            self.assertEqual(found, second / "steamapps/workshop/content/431960")
            self.assertEqual(subscription_file(found), second / "steamapps/workshop/appworkshop_431960.acf")

    def test_workshop_dir_falls_back_to_default(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "Steam"
            self.assertEqual(find_workshop_dir([root]), root / "steamapps/workshop/content/431960")


class FormatTest(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(format_length(108), "00:01:48")
        self.assertEqual(format_length(None), "—")
        self.assertEqual(format_size(452 * 1024 ** 2), "452 MB")
        self.assertEqual(format_size(int(1.2 * 1024 ** 3)), "1.2 GB")


if __name__ == "__main__":
    unittest.main()
