#!/usr/bin/env python3
"""Release helper.

  python3 scripts/release.py check [vX.Y.Z]   fail if the version is not consistent everywhere
  python3 scripts/release.py notes X.Y.Z      print the CHANGELOG.md section of a version

The single source of the version is src/wallora/__init__.py.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Official SemVer 2.0.0 pattern
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
                    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
                    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$")


def version(root=ROOT):
    match = re.search(r'^__version__ = "([^"]+)"', (root / "src/wallora/__init__.py").read_text(), re.M)
    if not match:
        raise SystemExit("no __version__ in src/wallora/__init__.py")
    return match.group(1)


def release_notes(changelog, ver):
    """Text of the '## [ver] - date' section, without its heading."""
    match = re.search(rf"^## \[{re.escape(ver)}\] - \d{{4}}-\d{{2}}-\d{{2}}\n(.*?)(?=^## \[|^\[[^\]]+\]: |\Z)",
                      changelog, re.M | re.S)
    if not match:
        raise ValueError(f"CHANGELOG.md has no dated section for {ver}")
    return match.group(1).strip()


def problems(root=ROOT, tag=None):
    ver = version(root)
    found = []
    if not SEMVER.match(ver):
        found.append(f"version {ver!r} is not a valid SemVer version")
    changelog = (root / "CHANGELOG.md").read_text()
    if "## [Unreleased]" not in changelog:
        found.append("CHANGELOG.md has no [Unreleased] section")
    try:
        release_notes(changelog, ver)
    except ValueError as error:
        found.append(str(error))
    if f"wallora-{ver}.tar.gz" not in (root / "README.md").read_text():
        found.append(f"README.md does not mention wallora-{ver}.tar.gz")
    if tag is not None and tag != f"v{ver}":
        found.append(f"tag {tag} does not match version {ver} (expected v{ver})")
    return found


def main(argv):
    if len(argv) >= 2 and argv[1] == "check":
        found = problems(tag=argv[2] if len(argv) > 2 else None)
        for problem in found:
            print(f"error: {problem}", file=sys.stderr)
        if not found:
            print(f"version {version()} is consistent")
        return 1 if found else 0
    if len(argv) == 3 and argv[1] == "notes":
        print(release_notes((ROOT / "CHANGELOG.md").read_text(), argv[2]))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
