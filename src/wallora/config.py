"""Small persistence helpers: the wallpaper config file, favorites, "seen" timestamps and app settings."""
import json, os
from pathlib import Path


def config_home():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def cache_home():
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")


DATA_DIR_NAME = "wallora"

# Per-monitor options, translated to linux-wallpaperengine flags. Defaults match the
# renderer's own behaviour, so a fresh install looks exactly like running it by hand.
DEFAULT_OPTIONS = {"sound": False, "volume": 15, "fps": 30, "scaling": "fill", "fullscreen_pause": True}

NEW_FOR_SECONDS = 3 * 24 * 3600  # how long a freshly subscribed wallpaper is marked as "new"


def data_dir(base):
    return Path(base) / DATA_DIR_NAME


# --- wallpapers.conf: "DP-1=<workshop id>" and "DP-1.opts=<renderer flags>" -----------

def read_text(path):
    try:
        return Path(path).read_text()
    except FileNotFoundError:
        return ""


def get_value(text, key):
    return next((line.split("=", 1)[1] for line in text.splitlines() if line.startswith(key + "=")), None)


def set_value(text, key, value):
    lines = text.splitlines()
    updated = [f"{key}={value}" if line.startswith(key + "=") else line for line in lines]
    if updated == lines and get_value(text, key) != value:
        updated.append(f"{key}={value}")
    return "\n".join(updated) + "\n"


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def options_to_flags(options):
    flags = ["--volume", str(options["volume"])] if options["sound"] else ["--silent"]
    flags += ["--scaling", options["scaling"]]
    if options["fps"] != DEFAULT_OPTIONS["fps"]:
        flags += ["--fps", str(options["fps"])]
    if not options["fullscreen_pause"]:
        flags.append("--no-fullscreen-pause")
    return " ".join(flags)


def flags_to_options(flags):
    options = dict(DEFAULT_OPTIONS)
    words = (flags or "").split()
    for i, word in enumerate(words):
        following = words[i + 1] if i + 1 < len(words) else ""
        if word == "--silent":
            options["sound"] = False
        elif word == "--volume":
            options["sound"], options["volume"] = True, int(following)
        elif word == "--scaling":
            options["scaling"] = following
        elif word == "--fps":
            options["fps"] = int(following)
        elif word == "--no-fullscreen-pause":
            options["fullscreen_pause"] = False
    return options


# --- JSON files in the data directory --------------------------------------------------

def load_json(path, default):
    try:
        value = json.loads(Path(path).read_text())
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default


def save_json(path, value):
    write_text(path, json.dumps(value, indent=1))


def load_favorites(path):
    return set(load_json(path, []))


def save_favorites(path, favorites):
    save_json(path, sorted(favorites))


def update_seen(path, ids, now):
    """Remember when each ID first appeared. On the very first run nothing counts as new (0)."""
    try:
        previous = json.loads(Path(path).read_text())
        if not isinstance(previous, dict):
            raise ValueError("not a mapping")
        first_run = False
    except (OSError, ValueError):
        previous, first_run = {}, True
    seen = {i: previous.get(i, 0 if first_run else now) for i in ids}
    if seen != previous:
        save_json(path, seen)
    return seen
