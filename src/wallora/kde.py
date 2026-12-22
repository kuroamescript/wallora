"""KDE Plasma integration: the wallpaper stays below the desktop icons and pauses for fullscreen apps.

Off by default, because it changes Plasma's own settings. It needs two packages, which install.sh puts where Plasma
looks for them: a KWin script (stacking order, pause) and a transparent Plasma wallpaper, because Plasma would
otherwise paint its own picture over Wallora's. This module switches both on and off.
"""
import json, os, shutil, subprocess

from PyQt6.QtCore import QStandardPaths

from . import config
from .service import UNIT_TEMPLATE

SCRIPT = "wallora"
WALLPAPER = "io.github.kuroamescript.wallora"
SETTING = "plasma_wallpapers"   # settings.json, only while it is on: desktop ID → Plasma's wallpaper type before
PLASMA_UNIT = "plasma-plasmashell.service"


def _run(*cmd, check=True):
    return subprocess.run(cmd, check=check, capture_output=True, text=True, timeout=30)


def available():
    """Plasma on Wayland with both packages installed (they aren't when Wallora runs from a git checkout)."""
    data = QStandardPaths.StandardLocation.GenericDataLocation
    return ("KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") and bool(os.environ.get("WAYLAND_DISPLAY"))
            and all(shutil.which(tool) for tool in ("busctl", "kwriteconfig6"))
            and all(QStandardPaths.locate(data, f"{package}/metadata.json")
                    for package in (f"kwin/scripts/{SCRIPT}", f"plasma/wallpapers/{WALLPAPER}")))


def is_on(settings_path):
    return SETTING in config.load_json(settings_path, {})


def _kwinrc(run, group, key, *value):
    run("kwriteconfig6", "--file", "kwinrc", "--group", group, "--key", key, *value)


def _plasma_script(run, script):
    reply = run("busctl", "--user", "--json=short", "call", "org.kde.plasmashell", "/PlasmaShell",
                "org.kde.PlasmaShell", "evaluateScript", "s", script).stdout
    return json.loads(json.loads(reply)["data"][0])   # a script error is printed as text: ValueError


def cover_desktops(settings_path, run=_run):
    """Make all Plasma desktops transparent; run again, it only changes those added since (a new screen)."""
    before = _plasma_script(run, f"""
        const before = {{}};
        desktops().forEach(d => {{
            if (d.wallpaperPlugin === "{WALLPAPER}") return;
            before[d.id] = d.wallpaperPlugin;
            d.wallpaperPlugin = "{WALLPAPER}";
        }});
        print(JSON.stringify(before));""")
    settings = config.load_json(settings_path, {})
    settings.setdefault(SETTING, {}).update(before)
    config.save_json(settings_path, settings)
    if before:   # Plasma's desktop windows only become transparent when they are created again
        if run("systemctl", "--user", "is-active", "--quiet", PLASMA_UNIT, check=False).returncode == 0:
            run("systemctl", "--user", "reset-failed", PLASMA_UNIT, check=False)   # allows only 3 starts per minute
            run("systemctl", "--user", "restart", PLASMA_UNIT)
        else:
            subprocess.Popen(["plasmashell", "--replace"], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def update_pause(config_text, run=_run):
    """Tell the KWin script which screens keep running during fullscreen apps."""
    options = (line.partition(".opts=") for line in config_text.splitlines())
    screens = [screen for screen, _, flags in options if "--no-fullscreen-pause" in flags.split()]
    _kwinrc(run, f"Script-{SCRIPT}", "keepRunning", ",".join(screens))
    run("busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")   # also loads the script


def turn_on(settings_path, config_text, run=_run):
    cover_desktops(settings_path, run)   # first: if Plasma refuses (locked widgets), nothing has changed yet
    _kwinrc(run, "Plugins", f"{SCRIPT}Enabled", "true")
    update_pause(config_text, run)
    return True


def turn_off(settings_path, run=_run):
    settings = config.load_json(settings_path, {})
    _plasma_script(run, f"""
        const before = {json.dumps(settings.get(SETTING, {}))};
        desktops().forEach(d => {{
            if (d.wallpaperPlugin === "{WALLPAPER}") d.wallpaperPlugin = before[d.id] || "org.kde.image";
        }});
        print("{{}}");""")
    _kwinrc(run, "Plugins", f"{SCRIPT}Enabled", "--delete")
    _kwinrc(run, f"Script-{SCRIPT}", "keepRunning", "--delete")
    run("busctl", "--user", "call", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", SCRIPT)
    # KWin keeps the order of existing windows, so the wallpapers would stay hidden behind Plasma's until they restart
    for verb in ("thaw", "reset-failed", "try-restart"):   # like install.sh: frozen or often restarted units refuse
        run("systemctl", "--user", verb, UNIT_TEMPLATE.format("*"), check=False)
    settings.pop(SETTING, None)
    config.save_json(settings_path, settings)
    return True


if __name__ == "__main__":   # install.sh --uninstall
    path = config.data_dir(config.config_home()) / "settings.json"
    if is_on(path):
        turn_off(path)
