import os, subprocess, sys, tempfile, unittest
from pathlib import Path

from wallora import app


class AppTest(unittest.TestCase):
    def test_excepthook_prevents_abort(self):
        previous = sys.excepthook
        try:
            app.install_excepthook()
            self.assertIsNot(sys.excepthook, sys.__excepthook__)
        finally:
            sys.excepthook = previous

    def test_single_instance(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "lock"
            first = app.single_instance(path)
            self.assertIsNotNone(first)
            self.assertIsNone(app.single_instance(path))
            first.close()
            again = app.single_instance(path)
            self.assertIsNotNone(again)
            again.close()

    def test_exits_cleanly_without_usable_screen(self):
        # The offscreen platform reports one screen without a name, like some headless sessions.
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=d, XDG_CACHE_HOME=d,
                       PYTHONPATH=str(Path(app.__file__).parents[1]))
            result = subprocess.run([sys.executable, "-m", "wallora"], env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no screen", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_assets_exist(self):
        for size in app.ICON_SIZES:
            self.assertTrue((app.ASSETS_DIR / f"wallora-{size}.png").exists(), size)


if __name__ == "__main__":
    unittest.main()
