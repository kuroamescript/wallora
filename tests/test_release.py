import importlib.util, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("release", ROOT / "scripts/release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

CHANGELOG = """# Changelog

## [Unreleased]

## [1.1.0] - 2027-02-01
### Added
- Something new.

## [1.0.0] - 2027-01-01
### Fixed
- Something old.

[Unreleased]: https://example.org/compare/v1.1.0...HEAD
[1.1.0]: https://example.org/releases/tag/v1.1.0
"""


def project(ver, changelog=CHANGELOG, readme=None):
    root = Path(tempfile.mkdtemp())
    (root / "src/wallora").mkdir(parents=True)
    (root / "src/wallora/__init__.py").write_text(f'__version__ = "{ver}"\n')
    (root / "CHANGELOG.md").write_text(changelog)
    (root / "README.md").write_text(readme if readme is not None else f"curl … wallora-{ver}.tar.gz")
    return root


class ReleaseTest(unittest.TestCase):
    def test_release_notes_of_one_version(self):
        self.assertEqual(release.release_notes(CHANGELOG, "1.1.0"), "### Added\n- Something new.")
        self.assertEqual(release.release_notes(CHANGELOG, "1.0.0"), "### Fixed\n- Something old.")
        with self.assertRaises(ValueError):
            release.release_notes(CHANGELOG, "2.0.0")

    def test_consistent_project(self):
        self.assertEqual(release.problems(project("1.1.0"), tag="v1.1.0"), [])

    def test_detects_mismatches(self):
        found = release.problems(project("1.2.0", readme="old wallora-1.1.0.tar.gz"), tag="v1.1.0")
        self.assertEqual(len(found), 3)   # no changelog entry, stale README, wrong tag

    def test_rejects_invalid_semver(self):
        self.assertTrue(any("SemVer" in p for p in release.problems(project("1.0"))))

    def test_semver_pattern(self):
        for good in ("0.1.0", "1.0.0", "1.2.3-beta.1", "2.0.0-rc.1+build.5"):
            self.assertTrue(release.SEMVER.match(good), good)
        for bad in ("1.0", "01.0.0", "v1.0.0", "1.0.0-"):
            self.assertFalse(release.SEMVER.match(bad), bad)

    def test_repository_is_consistent(self):
        self.assertEqual(release.problems(ROOT), [])


if __name__ == "__main__":
    unittest.main()
