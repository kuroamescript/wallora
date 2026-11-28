"""Spot rendering problems in the renderer's output and prepare a problem report for GitHub."""
import re
from pathlib import Path
from urllib.parse import urlencode

REPORT_URL = "https://github.com/kuroamescript/wallora/issues/new"
ITEM_URL = "https://steamcommunity.com/sharedfiles/filedetails/?id={}"
MAX_EXCERPT = 1500   # keeps the prefilled issue URL well below browser limits

# (kind, pattern) – the same kinds the renderer's compatibility check reports
KINDS = (
    ("shader", re.compile(r"GLSL .*(parsing|linking) Failed|Program Linking Failed")),
    ("object", re.compile(r"Failed to setup object")),
    ("puppet", re.compile(r"Unsupported puppet|usable mesh block|Could not load puppet|Invalid puppet")),
    ("web", re.compile(r"close symbol missing")),
)
_ERROR_LINE = re.compile("|".join(pattern.pattern for _, pattern in KINDS) + r"|ERROR: |error C\d{4}")


def detect(text):
    """Kinds of problems found in renderer output, in a fixed order."""
    return [kind for kind, pattern in KINDS if pattern.search(text)]


def excerpt(text, home=str(Path.home())):
    """The error lines only, without the home folder (no user names in public reports), size-limited."""
    lines, seen = [], set()
    for line in text.splitlines():
        if _ERROR_LINE.search(line) and line not in seen:
            seen.add(line)
            lines.append(line.replace(home, "~"))
    return "\n".join(lines)[:MAX_EXCERPT]


def report_url(wallpaper_id, title, version, renderer, kinds, log_excerpt):
    """New-issue link with the wallpaper form (.github/ISSUE_TEMPLATE/wallpaper.yml) filled in."""
    return REPORT_URL + "?" + urlencode({
        "template": "wallpaper.yml",
        "title": f"Wallpaper doesn't display correctly: {title}",
        "wallpaper": ITEM_URL.format(wallpaper_id),
        "renderer": f"{renderer} · Wallora {version}",
        "what": f"Detected: {', '.join(kinds)}",
        "log": log_excerpt,
    })
