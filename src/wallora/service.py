"""Live preview and safe apply for ONE monitor.

Preview: stop the monitor's systemd user unit and run the renderer as a child process.
Apply:   write the config, (re)start the unit, check it after a few seconds, roll back on failure.
"""
import contextlib, ctypes, shutil, signal, subprocess, time
from pathlib import Path

from . import catalog, config, properties

UNIT_TEMPLATE = "wallora-wallpaper@{}.service"
# wallora-renderer is the linux-wallpaperengine fork with fixes upstream doesn't have yet (puppet characters ...)
RENDERERS = ("wallora-renderer", "linux-wallpaperengine")
CHECK_SECONDS = 8
PR_SET_PDEATHSIG = 1


def find_renderer():
    """The installed renderer, wallora-renderer first; the official name if neither is installed (for messages)."""
    return next((name for name in RENDERERS if shutil.which(name)), RENDERERS[-1])


def _systemctl(*args):
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True)


_prctl = ctypes.CDLL(None, use_errno=True).prctl  # resolve up front: no dlopen in the child after fork


def _die_with_parent():
    _prctl(PR_SET_PDEATHSIG, signal.SIGTERM)


def _start_renderer(cmd, log_path=None):
    # PDEATHSIG fires when the calling THREAD exits, so this must only be called from the GUI thread.
    # The output goes to a log, so Wallora can spot rendering errors of the previewed wallpaper.
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        output = open(log_path, "w")
    except (AttributeError, OSError):
        output = None
    try:
        return subprocess.Popen(cmd, preexec_fn=_die_with_parent, stdout=output or subprocess.DEVNULL,
                                stderr=subprocess.STDOUT)
    finally:
        if output:
            output.close()


class WallpaperService:
    def __init__(self, monitor, config_path, workshop_dir, systemctl=_systemctl, start=_start_renderer,
                 wait=time.sleep, renderer=None, log_dir=None):
        self.monitor, self.config_path, self.workshop_dir = monitor, Path(config_path), Path(workshop_dir)
        self.renderer = renderer or find_renderer()
        self.log_path = Path(log_dir or config.cache_home() / "wallora") / f"renderer-{monitor}.log"
        self.unit = UNIT_TEMPLATE.format(monitor)
        self._systemctl, self._wait = systemctl, wait
        self._start = start if start is not _start_renderer else (lambda cmd: _start_renderer(cmd, self.log_path))
        self._process = None
        self.preview_active = False

    def _config(self):
        return config.read_text(self.config_path)

    def _flags(self):
        return (config.get_value(self._config(), f"{self.monitor}.opts")
                or config.options_to_flags(config.DEFAULT_OPTIONS))

    def _properties_path(self, wallpaper_id):
        return properties.args_path(self.config_path, wallpaper_id)

    def _command(self, wallpaper_id, draft):
        # Full folder path and assets dir: the renderer itself only searches the default Steam locations.
        # Per-output flags such as --scaling must come after --screen-root/--bg to apply to that output.
        assets = catalog.assets_dir(self.workshop_dir)
        texts = {**properties.read(self._properties_path(wallpaper_id)), **(draft or {})}
        # --option=value throughout: Chromium's helper processes (web wallpapers) scramble space separated values
        return [self.renderer, *([f"--assets-dir={assets}"] if assets.is_dir() else []),
                *properties.arguments(texts),
                f"--screen-root={self.monitor}", f"--bg={self.workshop_dir / wallpaper_id}",
                *config.normalize_flags(self._flags()).split()]

    def _stop_process(self):
        process, self._process = self._process, None
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    def _launch(self, verb):
        # Manual starts count towards the unit's start limit too; without the reset a few quick
        # applies (or a crash and its rollback) make systemd refuse the next start.
        self._systemctl("reset-failed", self.unit)
        return self._systemctl(verb, self.unit)

    def preview(self, wallpaper_id, draft=None):
        """Start the preview, with changed but not yet applied property values in draft (key → text).
        False if it could not start at all (the unit is then running again)."""
        if not self.preview_active:
            self._systemctl("stop", self.unit)
            self.preview_active = True
        self._stop_process()
        try:
            self._process = self._start(self._command(wallpaper_id, draft))
        except OSError:
            self.cancel()
            return False
        return True

    def renderer_output(self):
        """What the renderer of the current preview printed so far ('' if nothing)."""
        try:
            return self.log_path.read_text(errors="replace")
        except OSError:
            return ""

    def preview_running(self):
        return self._process is not None and self._process.poll() is None

    def cancel(self):
        self._stop_process()
        if self.preview_active:
            self.preview_active = False
            if config.get_value(self._config(), self.monitor):   # nothing to restore on a fresh monitor
                self._launch("start")

    def _restart_count(self):
        out = self._systemctl("show", "-p", "NRestarts", "--value", self.unit).stdout.strip()
        return int(out or 0)

    def _write_properties(self, path, texts):
        if path:
            properties.write(path, texts)

    def apply(self, wallpaper_id=None, flags=None, property_texts=None):
        """Persist the change and verify the unit survives it; restore the old config otherwise.
        property_texts replaces the saved property values of wallpaper_id (key → text)."""
        self._stop_process()
        self.preview_active = False
        old = self._config()
        new = old
        if wallpaper_id is not None:
            new = config.set_value(new, self.monitor, wallpaper_id)
        if flags is not None:
            new = config.set_value(new, f"{self.monitor}.opts", flags)
        props = self._properties_path(wallpaper_id) if wallpaper_id is not None and property_texts is not None else None
        old_texts = properties.read(props)
        try:
            self._write_properties(props, property_texts)
            config.write_text(self.config_path, new)
        except OSError:   # e.g. disk full: keep the old wallpaper running
            with contextlib.suppress(OSError):
                self._write_properties(props, old_texts)
            if config.get_value(old, self.monitor):
                self._launch("start")
            return False
        if not config.get_value(new, self.monitor):   # options for a screen without wallpaper: nothing to run yet
            return True
        self._systemctl("enable", self.unit)   # start again after the next login
        self._launch("restart")
        before = self._restart_count()
        self._wait(CHECK_SECONDS)
        if self._systemctl("is-active", "--quiet", self.unit).returncode == 0 and self._restart_count() == before:
            return True
        config.write_text(self.config_path, old)
        self._write_properties(props, old_texts)
        if config.get_value(old, self.monitor):
            self._launch("restart")
        else:
            self._systemctl("disable", "--now", self.unit)
        return False
