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

SCALING_MODES = ("fill", "fit", "stretch")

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


def screens_using(text, wallpaper_id):
    """Screens configured to show this wallpaper, also ones that are unplugged right now."""
    return [key for key, _, value in (line.partition("=") for line in text.splitlines())
            if value == wallpaper_id and key and "." not in key and not key.startswith("#")]


def set_value(text, key, value):
    lines = text.splitlines()
    updated = [f"{key}={value}" if line.startswith(key + "=") else line for line in lines]
    if updated == lines and get_value(text, key) != value:
        updated.append(f"{key}={value}")
    return "\n".join(updated) + "\n"


def write_text(path, text):
    """Write through a temporary file, so a full disk or a crash never leaves a truncated file behind."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(text)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


VALUE_FLAGS = ("--volume", "--scaling", "--fps", "--layer")
# What options_to_flags and normalize_flags write themselves; anything else was added to the config by hand
OWN_FLAGS = ("--silent", "--volume", "--scaling", "--fps", "--no-fullscreen-pause", "--noautomute", "--disable-mouse")


def options_to_flags(options, saved=None):
    """The renderer flags for these options, plus the ones added by hand to the saved flags (e.g. --layer)."""
    # --option=value: the renderer's Chromium helpers (web wallpapers) scramble space separated values
    flags = [f"--volume={options['volume']}"] if options["sound"] else ["--silent"]
    flags.append(f"--scaling={options['scaling']}")
    if options["fps"] != DEFAULT_OPTIONS["fps"]:
        flags.append(f"--fps={options['fps']}")
    if not options["fullscreen_pause"]:
        flags.append("--no-fullscreen-pause")
    flags += [word for word in normalize_flags(saved).split() if word.split("=", 1)[0] not in OWN_FLAGS]
    return " ".join(flags)


def normalize_flags(flags):
    """Space separated values of older configs ("--fps 60") in the --option=value form."""
    words, result = (flags or "").split(), []
    for word in words:
        if result and result[-1] in VALUE_FLAGS and not word.startswith("-"):
            result[-1] += "=" + word
        else:
            result.append(word)
    # The renderer's automute counts every open audio stream of another app as playing, even a silent one (a
    # desktop pet, a browser): with sound on the wallpaper would never be heard. Added here, so older configs get it too.
    if any(word.startswith("--volume") for word in result) and "--noautomute" not in result:
        result.append("--noautomute")
    # Without it the wallpaper takes every click on the desktop, and the desktop's right-click menu never opens
    if "--disable-mouse" not in result:
        result.append("--disable-mouse")
    return " ".join(result)


def flags_to_options(flags):
    options = dict(DEFAULT_OPTIONS)
    words = [part for word in normalize_flags(flags).split() for part in word.split("=", 1)]
    for i, word in enumerate(words):
        following = words[i + 1] if i + 1 < len(words) else ""
        if word == "--silent":
            options["sound"] = False
        elif word == "--volume" and following.isdigit():   # hand-edited values may be broken: skip those
            options["sound"], options["volume"] = True, min(int(following), 100)
        elif word == "--scaling" and following in SCALING_MODES:
            options["scaling"] = following
        elif word == "--fps" and following.isdigit() and int(following) > 0:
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
    if ids and seen != previous:   # no IDs: the Steam library isn't mounted right now, don't forget them all
        save_json(path, seen)
    return seen
