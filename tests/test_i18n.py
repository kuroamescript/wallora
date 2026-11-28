import re, unittest
from pathlib import Path

from wallora.i18n import DE, strings

PACKAGE = Path(__file__).resolve().parent.parent / "src/wallora"
# Keys chosen only at runtime (badge kind, wallpaper type, screen position)
RUNTIME_KEYS = {"NEW", "CURRENT", "Scene", "Video", "Web", "4K", "Left", "Right", "Screen"}


def keys_in_code():
    """Every string translated via app.t[...] (QML) or self._tr(...) (Python)."""
    found = set()
    for f in (PACKAGE / "qml").glob("*.qml"):
        found |= {k.replace("\\n", "\n") for k in re.findall(r'app\.t\["((?:[^"\\]|\\.)*)"\]', f.read_text())}
    for f in PACKAGE.glob("*.py"):
        found |= set(re.findall(r'_tr\(\s*"((?:[^"\\]|\\.)*)"', f.read_text()))
    return found | RUNTIME_KEYS


class I18nTest(unittest.TestCase):
    def test_every_string_has_a_german_translation(self):
        self.assertEqual(sorted(keys_in_code() - set(DE)), [])

    def test_no_orphaned_translations(self):
        self.assertEqual(sorted(set(DE) - keys_in_code()), [])

    def test_placeholders_are_kept(self):
        for english, german in DE.items():
            self.assertEqual(sorted(re.findall(r"%\d", english)), sorted(re.findall(r"%\d", german)), english)

    def test_english_is_the_key_itself(self):
        self.assertEqual(strings("en")["Apply"], "Apply")
        self.assertEqual(strings("de")["Apply"], "Übernehmen")
        self.assertEqual(set(strings("en")), set(DE))

    def test_qml_literals_are_english(self):
        german = re.compile(r"[äöüÄÖÜß„]")
        for f in sorted((PACKAGE / "qml").glob("*.qml")):
            for number, line in enumerate(f.read_text().splitlines(), 1):
                code = line.split("//")[0]
                for text in re.findall(r'"([^"]*)"', code):
                    if text != "Deutsch":
                        self.assertIsNone(german.search(text), f"{f.name}:{number}: {text}")


if __name__ == "__main__":
    unittest.main()
