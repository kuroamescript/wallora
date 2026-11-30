"""Guards for QML decisions that are easy to undo by accident."""
import re, unittest
from pathlib import Path

QML = Path(__file__).resolve().parent.parent / "src/wallora/qml"


class UiTest(unittest.TestCase):
    def test_thumbnail_without_offscreen_layer(self):
        # A layer + MultiEffect mask stayed blank in list rows created while scrolling
        source = (QML / "Thumbnail.qml").read_text()
        self.assertNotIn("layer.enabled:", source)
        self.assertNotIn("MultiEffect {", source)

    def test_lists_do_not_reuse_rows(self):
        self.assertNotIn("reuseItems: true", (QML / "WallpaperList.qml").read_text())

    def test_titles_render_as_plain_text(self):
        # Workshop titles are untrusted; rich text could load remote images
        for name in ("WallpaperList.qml", "DetailPanel.qml", "Sidebar.qml", "Main.qml"):
            source = (QML / name).read_text()
            for block in re.findall(r"Text \{[^{}]*?\.title[^{}]*?\}", source):
                self.assertIn("textFormat: Text.PlainText", block, f"{name}: {block[:60]}")

    def test_messages_render_as_plain_text(self):
        # Backend messages contain Workshop titles
        source = (QML / "Main.qml").read_text()
        block = re.search(r"Text \{ id: toastText[^}]*\}", source).group(0)
        self.assertIn("textFormat: Text.PlainText", block)

    def test_no_hex_outside_theme(self):
        # Colours and their pairings live in Theme.qml only, so the palette stays one decision
        for f in QML.glob("*.qml"):
            if f.name != "Theme.qml":
                self.assertNotRegex(f.read_text(), r'"#[0-9a-fA-F]{6}"', f.name)

    def test_every_icon_exists(self):
        used = set()
        for f in QML.glob("*.qml"):
            used |= set(re.findall(r'name: "([a-z-]+)"', f.read_text()))
            used |= set(re.findall(r'icon: (?:[^"\n]*\? )?"([a-z-]+)"', f.read_text()))
        used |= {"image", "gear", "minimize", "maximize", "close", "list", "grid", "monitor", "clock", "file",
                 "warning", "check", "play"}
        missing = sorted(i for i in used if not (QML / "icons" / f"{i}.svg").exists())
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
