"""Read the Steam Workshop wallpapers: project.json, resolution (scene.pkg / ffprobe), length, size – cached."""
import json, re, shutil, struct, subprocess
from pathlib import Path

from . import properties
from .config import cache_home

APP_ID = "431960"  # Wallpaper Engine
CACHE = cache_home() / "wallora/catalog.json"
TYPES = {"scene": "Scene", "video": "Video", "web": "Web"}
STEAM_ROOTS = [Path.home() / ".local/share/Steam", Path.home() / ".steam/steam",
               Path.home() / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]


# --- Steam's VDF text format ("key" "value" / "key" { … }) ------------------------------

def parse_vdf(text):
    stack, key = [{}], None
    for value, brace in re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text):
        if brace == "{":
            if key is None:
                raise ValueError("{ without key")
            child = {}
            stack[-1][key] = child
            stack.append(child)
            key = None
        elif brace == "}":
            if len(stack) == 1 or key is not None:
                raise ValueError("} without {")
            stack.pop()
        elif key is None:
            key = value
        else:
            stack[-1][key] = value
            key = None
    if len(stack) != 1 or key is not None:
        raise ValueError("incomplete")
    return stack[0]


def steam_libraries(roots=STEAM_ROOTS):
    """All Steam library folders (from libraryfolders.vdf), without duplicates."""
    libraries = []
    for root in roots:
        try:
            folders = parse_vdf((root / "steamapps/libraryfolders.vdf").read_text(errors="replace"))["libraryfolders"]
            paths = [Path(f["path"]) for f in folders.values() if isinstance(f, dict) and "path" in f]
        except (OSError, ValueError, KeyError, TypeError):
            paths = [root] if root.is_dir() else []
        for path in paths:
            if path.resolve() not in [p.resolve() for p in libraries]:
                libraries.append(path)
    return libraries


def find_workshop_dir(roots=STEAM_ROOTS):
    """The Wallpaper Engine workshop folder (…/steamapps/workshop/content/431960), or the default path."""
    for library in steam_libraries(roots):
        candidate = library / "steamapps/workshop/content" / APP_ID
        if candidate.is_dir():
            return candidate
    return roots[0] / "steamapps/workshop/content" / APP_ID


def assets_dir(workshop_dir):
    """Wallpaper Engine's shared assets in the same library: …/steamapps/common/wallpaper_engine/assets."""
    return Path(workshop_dir).parents[2] / "common/wallpaper_engine/assets"


def subscription_file(workshop_dir):
    """Steam's subscription list next to the workshop content: …/workshop/appworkshop_431960.acf."""
    return Path(workshop_dir).parent.parent / f"appworkshop_{APP_ID}.acf"


def subscribed_ids(acf_text):
    """IDs subscribed according to appworkshop_431960.acf; None if the file can't be read reliably."""
    try:
        details = parse_vdf(acf_text)["AppWorkshop"]["WorkshopItemDetails"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(details, dict):
        return None
    return {i for i, d in details.items() if isinstance(d, dict) and d.get("subscribedby", "0") not in ("", "0")}


def delete_folder(workshop_dir, wallpaper_id):
    """Delete exactly one folder directly inside workshop_dir. False for suspicious IDs; True once it's gone."""
    if not wallpaper_id or wallpaper_id in (".", "..") or Path(wallpaper_id).name != wallpaper_id:
        return False
    target = Path(workshop_dir) / wallpaper_id
    if target.is_symlink() or target.resolve().parent != Path(workshop_dir).resolve():
        return False
    shutil.rmtree(target, ignore_errors=True)
    return not target.exists()


# --- scene.pkg (only the header and scene.json are read; packages can exceed 100 MB) ----

def _pkg_index(f):
    def u32():
        return struct.unpack("<I", f.read(4))[0]

    def text():
        n = u32()
        if n > 4096:
            raise ValueError("corrupt header")
        return f.read(n).decode()

    if not text().startswith("PKGV"):
        raise ValueError("not a scene.pkg")
    count = u32()
    if count > 100000:
        raise ValueError("corrupt header")
    entries = [(text(), u32(), u32()) for _ in range(count)]
    return entries, f.tell()


def pkg_has_puppet(path):
    """True if the scene contains a puppet character (.mdl); linux-wallpaperengine can't animate those yet."""
    try:
        with open(path, "rb") as f:
            return any(name.endswith(".mdl") for name, _, _ in _pkg_index(f)[0])
    except (OSError, struct.error, ValueError, UnicodeDecodeError):
        return False


def pkg_resolution(path):
    try:
        with open(path, "rb") as f:
            entries, data_start = _pkg_index(f)
            for name, offset, size in entries:
                if name == "scene.json" and size < 50 * 1024 ** 2:
                    f.seek(data_start + offset)
                    projection = json.loads(f.read(size))["general"]["orthogonalprojection"]
                    return int(projection["width"]), int(projection["height"])
    except (OSError, struct.error, ValueError, KeyError, TypeError, UnicodeDecodeError, OverflowError, RecursionError):
        pass
    return None


def video_info(path):
    try:
        result = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height:format=duration", "-of", "json", str(path)],
                                capture_output=True, text=True, timeout=20)
        data = json.loads(result.stdout)
        stream = data["streams"][0]
        return int(stream["width"]), int(stream["height"]), float(data["format"]["duration"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError, OverflowError):
        return None


def _folder_size(folder):
    total = 0
    try:
        for f in folder.rglob("*"):
            try:
                if f.is_file():
                    total += f.stat().st_size
            except OSError:
                pass  # Steam is replacing files right now
    except OSError:
        pass
    return total


def _inside(folder, name):
    """folder/name if it stays inside folder (project.json is untrusted), else None."""
    try:
        path = (folder / str(name or "")).resolve()
        return path if path.parent == folder.resolve() and path.is_file() else None
    except (OSError, ValueError):   # NUL bytes, lone surrogates, names longer than the file system allows
        return None


def _preset_host(folder, project):
    """Folder of the wallpaper a Workshop preset runs (a preset only holds settings for it), else None."""
    dependency, kind = str(project.get("dependency", "")), str(project.get("type", "")).lower()
    if not (dependency.isascii() and dependency.isdigit()) or kind not in ("", "preset"):
        return None   # an ordinary wallpaper, or a dependency that could point outside the Workshop folder
    return folder.parent / dependency


def _project(folder):
    """project.json, the host folder if it is a preset, and the project.json describing what runs."""
    project = json.loads((folder / "project.json").read_text(encoding="utf-8-sig"))
    host = _preset_host(folder, project)
    # a preset's host may still be downloading; presets of presets aren't followed (no type)
    content = json.loads((host / "project.json").read_text(encoding="utf-8-sig")) if host else project
    return project, host, content


def _properties(project, host, content):
    if str(content.get("type", "")).lower() != "scene":   # the renderer passes properties to scenes only
        return []
    return properties.definitions(content, project.get("preset") if host else None)


def wallpaper_properties(workshop_dir, wallpaper_id):
    """The properties of one wallpaper (see properties.py); [] if it has none or can't be read."""
    if not (wallpaper_id.isascii() and wallpaper_id.isdigit()):
        return []
    try:
        return _properties(*_project(Path(workshop_dir) / wallpaper_id))
    except (OSError, ValueError, AttributeError, TypeError, RecursionError):
        return []


def _metadata(folder, kind, project):
    width = height = length = None
    puppet = False
    video = _inside(folder, project.get("file"))
    if kind == "Video" and video:
        info = video_info(video)
        if info:
            width, height, length = info
    else:
        resolution = pkg_resolution(folder / "scene.pkg")
        if resolution:
            width, height = resolution
        puppet = pkg_has_puppet(folder / "scene.pkg")
    return {"width": width, "height": height, "length": length, "size": _folder_size(folder), "puppet": puppet}


def entries(workshop_dir, cache_path=CACHE):
    """One dict per valid wallpaper, sorted by title. Incomplete downloads and other types are skipped."""
    workshop_dir, cache_path = Path(workshop_dir), Path(cache_path)
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    new_cache, result = {}, []
    for folder in (workshop_dir.iterdir() if workshop_dir.is_dir() else []):
        if not folder.name.isdigit():   # Workshop IDs are numeric; anything else could pose as a renderer option
            continue
        project_file = folder / "project.json"
        try:
            project, host, content = _project(folder)
            kind = TYPES[str(content.get("type", "")).lower()]
            customizable = properties.has_controls(_properties(project, host, content))
            mtime = project_file.stat().st_mtime
            cached = cache.get(folder.name)
            reusable = cached and cached.get("mtime") == mtime and "puppet" in cached \
                and not (kind == "Video" and cached.get("width") is None)   # failed probe, e.g. no ffmpeg yet
            meta = cached if reusable else dict(_metadata(host or folder, kind, content), mtime=mtime)
        except (OSError, ValueError, KeyError, AttributeError, TypeError, OverflowError, RecursionError):
            continue   # still downloading, broken or unsupported (e.g. application wallpapers)
        new_cache[folder.name] = meta
        title = str(project.get("title") or folder.name)
        preview = _inside(folder, project.get("preview", "preview.jpg"))
        result.append({
            "id": folder.name, "title": title, "type": kind,
            "preview": preview.as_uri() if preview else "",
            "width": meta["width"], "height": meta["height"], "length": meta["length"], "size": meta["size"],
            "is4k": (meta["width"] or 0) >= 3840 or "4k" in title.casefold(),
            "puppet": meta["puppet"], "preset": host is not None, "host": host.name if host else "",
            "customizable": customizable,
            "workshop_url": f"https://steamcommunity.com/sharedfiles/filedetails/?id={folder.name}",
        })
    if new_cache != cache:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(new_cache))
    return sorted(result, key=lambda e: e["title"].casefold())


def format_size(size):
    if size >= 1024 ** 3:
        return f"{size / 1024 ** 3:.1f} GB"
    return f"{round(size / 1024 ** 2)} MB"


def format_length(seconds):
    if seconds is None:
        return "—"
    s = int(round(seconds))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
