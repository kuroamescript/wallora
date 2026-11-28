import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from wallora import problems

LOG = """Running with: ./linux-wallpaperengine --screen-root DP-1 --bg /home/alice/.local/share/Steam/x/123
Resolving require module: LightingV1 in shader genericimage4
GLSL fragment unit parsing Failed: ERROR: 0:591: '' : boolean expression expected
Failed to setup object 98: 0(81) : error C7011: implicit cast from "vec4" to "vec2"
Unsupported puppet model header MDLV0099 in models/a.mdl
"""


class ProblemsTest(unittest.TestCase):
    def test_detects_kinds(self):
        self.assertEqual(problems.detect(LOG), ["shader", "object", "puppet"])
        self.assertEqual(problems.detect("Loaded puppet mesh models/a.mdl\nStopping\n"), [])

    def test_excerpt_keeps_error_lines_without_home(self):
        text = problems.excerpt(LOG, home="/home/alice")
        self.assertIn("boolean expression expected", text)
        self.assertNotIn("/home/alice", text)
        self.assertNotIn("Resolving require module", text)
        self.assertLessEqual(len(problems.excerpt(LOG * 200, home="/home/alice")), problems.MAX_EXCERPT)

    def test_report_url_prefills_the_form(self):
        url = problems.report_url("123", "Night City", "0.2.0", "wallora-renderer", ["shader"], "line")
        parts = urlparse(url)
        self.assertEqual(parts.netloc + parts.path, "github.com/kuroamescript/wallora/issues/new")
        query = {key: value[0] for key, value in parse_qs(parts.query).items()}
        self.assertEqual(query["template"], "wallpaper.yml")
        self.assertIn("Night City", query["title"])
        self.assertEqual(query["wallpaper"], "https://steamcommunity.com/sharedfiles/filedetails/?id=123")
        self.assertIn("wallora-renderer", query["renderer"])
        self.assertEqual(query["log"], "line")

    def test_issue_form_has_the_prefilled_fields(self):
        form = (Path(__file__).parents[1] / ".github/ISSUE_TEMPLATE/wallpaper.yml").read_text()
        for field in ("wallpaper", "renderer", "log"):
            self.assertIn(f"id: {field}", form)


if __name__ == "__main__":
    unittest.main()
