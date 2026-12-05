import tempfile, unittest
from pathlib import Path

from wallora import properties
from wallora.properties import args_path, changed_texts, definitions, from_text, read, to_text, values, visible, write

PROJECT = {"general": {"properties": {
    "schemecolor": {"order": 0, "text": "ui_browse_properties_scheme_color", "type": "color", "value": "0 0 0"},
    "clock": {"order": 2, "text": "<b>Clock</b>", "type": "bool", "value": True},
    "size": {"order": 3, "text": "‎ ‎ <small>Size</small>", "type": "slider", "min": 0, "max": 2,
             "step": 0.1, "fraction": True, "precision": 1, "value": 1, "condition": "clock.value == true"},
    "birds": {"order": 4, "text": "Birds", "type": "color", "value": "1 1 1"},
    "weather": {"order": 5, "text": "Weather", "type": "combo", "value": "1",
                "options": [{"label": "Rain", "value": "0"}, {"label": "Fog", "value": "1"}]},
    "name": {"order": 6, "text": "", "type": "textinput", "value": "Marin"},
    "section": {"order": 1, "text": "<h2>Look &amp; feel</h2>", "type": "group"},
    "promo": {"order": 9, "text": "<a href='https://example.com'><img src='x.png'></a>", "type": "text"},
    "dock": {"order": 7, "text": "Dock", "type": "usershortcut", "value": ""},
    "bad key": {"order": 8, "text": "Bad", "type": "bool", "value": True},
}}}


class DefinitionsTest(unittest.TestCase):
    def setUp(self):
        self.items = {i["key"]: i for i in definitions(PROJECT)}

    def test_order_and_what_is_left_out(self):
        # schemecolor, Wallpaper Engine-only types, odd keys and empty notes are not shown
        self.assertEqual([i["key"] for i in definitions(PROJECT)], ["section", "clock", "size", "birds", "weather", "name"])

    def test_labels_are_plain_text(self):
        self.assertEqual(self.items["section"]["label"], "Look & feel")
        self.assertEqual(self.items["clock"]["label"], "Clock")
        self.assertEqual(self.items["size"]["label"], "Size")
        self.assertEqual(self.items["name"]["label"], "name")   # no text: the key

    def test_values_are_normalised(self):
        self.assertIs(self.items["clock"]["value"], True)
        self.assertEqual(self.items["birds"]["value"], "#ffffff")   # "1 1 1" is white, as in Wallpaper Engine
        self.assertEqual((self.items["size"]["min"], self.items["size"]["max"], self.items["size"]["step"],
                          self.items["size"]["decimals"], self.items["size"]["value"]), (0, 2, 0.1, 1, 1))
        self.assertEqual(self.items["weather"]["value"], "1")

    def test_preset_values_become_the_defaults(self):
        items = {i["key"]: i for i in definitions(PROJECT, {"clock": False, "weather": "0"})}
        self.assertIs(items["clock"]["value"], False)
        self.assertEqual(items["weather"]["value"], "0")

    def test_broken_definitions_are_skipped(self):
        project = {"general": {"properties": {
            "a": {"type": "slider", "min": 5, "max": 1, "value": 3},
            "b": {"type": "combo", "options": "nope", "value": 1},
            "c": "not a dict",
            "d": {"type": "slider", "min": 0, "max": 10, "fraction": False, "value": "x"},
            "e": {"type": "combo", "value": "9", "options": [{"label": "One", "value": 1}]},
        }}}
        items = {i["key"]: i for i in definitions(project)}
        self.assertEqual(sorted(items), ["d", "e"])
        self.assertEqual((items["d"]["step"], items["d"]["decimals"], items["d"]["value"]), (1, 0, 0))
        self.assertEqual(items["e"]["value"], "1")   # unknown default → first option
        for broken in (None, [], {"general": None}, {"general": {"properties": []}}):
            self.assertEqual(definitions(broken), [])

    def test_colours(self):
        self.assertEqual(properties._hex("0.5 0.25 1"), "#8040ff")
        self.assertEqual(properties._hex("255,128,0"), "#ff8000")
        self.assertEqual(properties._hex("1 0 0 1"), "#ff0000")
        self.assertIsNone(properties._hex("red"))
        self.assertIsNone(properties._hex("1 1"))

    def test_controls(self):
        self.assertTrue(properties.has_controls(definitions(PROJECT)))
        self.assertFalse(properties.has_controls([i for i in definitions(PROJECT) if i["type"] == "group"]))


class ValuesTest(unittest.TestCase):
    def setUp(self):
        self.items = {i["key"]: i for i in definitions(PROJECT)}

    def test_renderer_text(self):
        self.assertEqual(to_text(self.items["clock"], False), "false")
        self.assertEqual(to_text(self.items["size"], 1.5), "1.5")
        self.assertEqual(to_text(self.items["size"], 7), "2")   # clamped
        self.assertEqual(to_text(self.items["birds"], "#ff0000"), "1.00000 0.00000 0.00000")
        self.assertEqual(to_text(self.items["weather"], "0"), "0")
        self.assertEqual(to_text(self.items["name"], "a\nb"), "a b")
        for key, wrong in (("clock", "yes"), ("size", "abc"), ("size", float("nan")), ("birds", "red"), ("weather", "7")):
            self.assertIsNone(to_text(self.items[key], wrong), key)

    def test_round_trip(self):
        for key, value in (("clock", False), ("size", 0.3), ("birds", "#336699"), ("weather", "0"), ("name", "Hi")):
            self.assertEqual(from_text(self.items[key], to_text(self.items[key], value)), value, key)

    def test_unfitting_saved_text_falls_back_to_the_default(self):
        self.assertEqual(from_text(self.items["size"], "abc"), 1)
        self.assertEqual(from_text(self.items["weather"], "5"), "1")
        self.assertEqual(from_text(self.items["birds"], "nonsense"), "#ffffff")

    def test_values_and_changes(self):
        items = definitions(PROJECT)
        texts = {"clock": "false", "size": "1", "ghost": "1"}
        self.assertEqual(values(items, texts),
                         {"clock": False, "size": 1, "birds": "#ffffff", "weather": "1", "name": "Marin"})
        self.assertEqual(changed_texts(items, texts), {"clock": "false"})   # defaults and unknown keys dropped


class ArgsFileTest(unittest.TestCase):
    def test_write_read_delete(self):
        with tempfile.TemporaryDirectory() as d:
            path = args_path(Path(d) / "wallpapers.conf", "123")
            self.assertEqual(path, Path(d) / "properties/123.args")
            write(path, {"size": "1.5", "name": "Marin Kitagawa = cute"})
            self.assertEqual(path.read_text(), "--set-property=name=Marin Kitagawa = cute\n--set-property=size=1.5\n")
            self.assertEqual(read(path), {"name": "Marin Kitagawa = cute", "size": "1.5"})
            write(path, {})
            self.assertFalse(path.exists())
            self.assertEqual(read(path), {})

    def test_only_workshop_ids(self):
        for wrong in ("", "../1", "1/2", "abc", "١٢"):
            self.assertIsNone(args_path("/c/wallpapers.conf", wrong), wrong)
        self.assertEqual(read(None), {})

    def test_foreign_lines_are_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "1.args"
            path.write_text("--assets-dir=/tmp\n--set-property=ok=1\n--set-property=bad key=1\n--set-property=x\n")
            self.assertEqual(read(path), {"ok": "1"})


class ConditionTest(unittest.TestCase):
    VALUES = {"clock": True, "dock": False, "board": "3", "music": 0.5, "dibu": "0", "zero": 0.0, "style": "2", "name": ""}

    def check(self, condition, expected):
        self.assertIs(visible(condition, self.VALUES), expected, condition)

    def test_shapes_found_in_the_workshop(self):
        self.check("", True)
        self.check("clock.value", True)
        self.check("dock.value", False)
        self.check("clock.value == true && dock.value == false", True)
        self.check("clock.value == true && dock.value == true", False)
        self.check("board.value == 3", True)
        self.check("board.value==2", False)
        self.check("clock.value || dock.value", True)
        self.check("dock.value == true || clock.value == true", True)
        self.check("music.value>0", True)
        self.check("music.value >= 1", False)
        # JavaScript precedence: (!x) == 0. "0" is a non-empty string, so !"0" is false, and false == 0
        self.check("!dibu.value==0", True)
        self.check("!zero.value==0", False)
        self.check("clock.value == true &&[1, 2, 3,].includes(style.value)", True)
        self.check("clock.value == true &&[4, 5,].includes(style.value)", False)
        self.check("(clock.value) && (board.value != 3)", False)
        self.check("name.value === ''", True)

    def test_unknown_properties_count_as_unset(self):
        self.check("ghost.value", False)
        self.check("ghost.value == false", False)
        self.check("!ghost.value", True)

    def test_unreadable_conditions_show_the_property(self):
        for condition in ("clock.value ==", "alert(1)", "clock.value; x", "((((", "a.b.c", "clock.value == true )",
                          "(" * 5000 + "clock.value" + ")" * 5000):
            self.check(condition, True)


if __name__ == "__main__":
    unittest.main()
