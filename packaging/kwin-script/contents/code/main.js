// KWin stacks the wallpaper and Plasma's desktop in the order they appeared: whichever restarts last covers the other.
// Keep the wallpaper below, also for windows that are created later (a new wallpaper, a Plasma restart, a new screen).
function isWallpaper(w) {
    return w.desktopWindow && String(w.resourceClass) === "linux-wallpaperengine";
}
function isPlasmaDesktop(w) {
    return w.desktopWindow && String(w.resourceClass) === "plasmashell";
}
function keepBelow(w) {
    for (const other of workspace.stackingOrder) {
        if (isWallpaper(w) && isPlasmaDesktop(other)) workspace.constrain(w, other);
        if (isPlasmaDesktop(w) && isWallpaper(other)) workspace.constrain(other, w);
    }
}

// KWin doesn't tell the renderer about fullscreen windows, so freeze the wallpaper services from here.
// keepRunning: the screens where "Pause for fullscreen apps" is off (written by Wallora).
let paused;
function updatePause() {
    const w = workspace.activeWindow;
    const fullscreen = !!(w && w.normalWindow && w.fullScreen && !w.minimized);
    if (paused === fullscreen) return;
    paused = fullscreen;
    const keepRunning = String(readConfig("keepRunning", "")).split(",");
    for (const screen of workspace.screens) {
        if (fullscreen && keepRunning.includes(screen.name)) continue;
        callDBus("org.freedesktop.systemd1", "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager",
                 fullscreen ? "FreezeUnit" : "ThawUnit", "wallora-wallpaper@" + screen.name + ".service");
    }
}
function watch(w) {
    w.fullScreenChanged.connect(updatePause);
    w.minimizedChanged.connect(updatePause);
}

workspace.stackingOrder.forEach(keepBelow);
workspace.windowList().forEach(watch);
workspace.windowAdded.connect(w => { keepBelow(w); watch(w); });
workspace.windowActivated.connect(updatePause);
// A screen that was off when the others were thawed would stay frozen
workspace.screensChanged.connect(() => { paused = undefined; updatePause(); });
updatePause();
