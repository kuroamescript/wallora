# Changelog

All notable changes to Wallora are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Long wallpaper titles wrap to two lines instead of being cut off, in the detail, the tiles and the live status line.
- The selection ring around a tile in the grid is no longer cut off at the edges.

### Improved

- Buttons shrink slightly while pressed, and their hover colour eases in.
- Every control can be used from the keyboard: Tab reaches it, Enter or Space activates it, and a visible focus ring shows where you are. Escape closes the delete dialog, and Left and Right change the volume.
- Every control has a name that screen readers announce.

### Changed

- New, calmer look: buttons are flat without gradients or glow, the background is a neutral dark, and the violet of the app icon is used only for the selection and the main action. Status colours (live, new, warning) stay.
- Type labels (Scene, Video, Web) are neutral grey, so colour only marks real states.
- LIVE is shown as a word instead of a pill, and the dot no longer pulses.
- New editorial layout: text-based navigation in the sidebar, the selected wallpaper described as text, and the wallpapers as a tile grid in varied widths. The list view is still one click away.
- Icons are replaced by words, except the window buttons. The selected wallpaper's image appears once, in the grid.
- New logo: a flat dark square with a violet W, the same colour as the interface. The title bar shows the name as text.
- The interface uses Fira Sans, the one typeface of the app.

## [0.4.0] - 2026-11-29

### Added

- Workshop presets (saved settings for another wallpaper) are listed and play with wallora-renderer 0.3 or newer. A preset shows up once the wallpaper it belongs to is downloaded too.

### Improved

- With wallora-renderer 0.3, web wallpapers use clearly less CPU: they keep to the frame rate set in Wallora instead of running at 60 frames per second or more, and only the changed parts of the page are redrawn.

### Fixed

- With wallora-renderer 0.3, stopping or switching a web wallpaper no longer crashes the renderer in the background.

### Known Issues

- Physics of animated characters (cloth, hair) isn't simulated yet.
- Images that a web preset brings along may not show, because web pages can't load files from disk for security reasons.
- Some scenes can still look different from Wallpaper Engine on Windows. Please use **Report problem**.
- Deleting needs one click in Steam: subscriptions can't be removed without your Steam login.
- So far only tested on KDE Plasma 6 (Wayland).

## [0.3.0] - 2026-11-29

### Added

- Web wallpapers are listed and play with wallora-renderer 0.2 or newer.

### Fixed

- Options are passed to the renderer as `--option=value`, which web wallpapers need (their Chromium helper processes mixed up space separated values). Existing settings keep working.

### Known Issues

- Physics of animated characters (cloth, hair) isn't simulated yet.
- Some scenes can still look different from Wallpaper Engine on Windows. Please use **Report problem**.
- Deleting needs one click in Steam: subscriptions can't be removed without your Steam login.
- So far only tested on KDE Plasma 6 (Wayland).

## [0.2.0] - 2026-11-29

### Added

- Support for [wallora-renderer](https://github.com/kuroamescript/wallora-renderer), a version of linux-wallpaperengine that shows animated characters ("puppet" models) correctly. Wallora uses it automatically when it is installed and falls back to linux-wallpaperengine otherwise.
- The settings page shows which renderer is in use.
- Wallora notices when the renderer reports errors during the live preview, marks the wallpaper with a warning sign and offers **Report problem**, which opens a prefilled GitHub issue (personal folders are left out).

### Changed

- The warning sign for animated characters only appears when the official linux-wallpaperengine is used.

### Improved

- The window can now be made much smaller (down to 1200 × 675 pixels), so Wallora fits on laptop screens. On small screens the whole interface scales down instead of being cut off.
- Wallora opens at a size that fits your screen.

### Fixed

- Applying several wallpapers in a row, or right after one crashed, no longer leaves the screen without a wallpaper.
- A Workshop wallpaper with a broken preview file name no longer stops Wallora from starting.
- Your wallpaper choice, favorites and settings are saved safely: a full disk or a crash can no longer empty these files. If saving fails, the previous wallpaper keeps running.
- A wallpaper can no longer be deleted while it is set for a screen that is unplugged right now.
- Resolution and length of video wallpapers now appear once ffmpeg is installed, even if Wallora was started without it before.
- Broken options edited by hand in `wallpapers.conf` no longer break the settings page.

### Known Issues

- Some scenes still look different from Wallpaper Engine on Windows or stay black. Wallora marks them when the renderer reports errors.
- With the official linux-wallpaperengine, animated characters look distorted; wallora-renderer animates them. Character physics (cloth, hair) isn't simulated yet.
- Web wallpapers are not listed: linux-wallpaperengine crashes or shows a black screen with them.
- Deleting needs one click in Steam: subscriptions can't be removed without your Steam login.
- So far only tested on KDE Plasma 6 (Wayland).

## [0.1.0] - 2026-11-28

First public development release.

### Added

- Browse your Wallpaper Engine wallpapers from the Steam Workshop in a list or grid, with animated previews, search and favorites.
- Live preview: click a wallpaper and it plays on your desktop right away. Apply keeps it, Cancel brings back the previous one.
- Safe apply: if a wallpaper crashes within the first seconds, the previous one is restored automatically.
- A separate wallpaper for every screen. Screens are detected automatically.
- Per-screen settings for sound, volume, frame rate, scaling and pausing while a fullscreen app runs.
- Newly subscribed wallpapers are marked as new and shown at the top for three days.
- Delete wallpapers: Wallora opens the Workshop page so you can unsubscribe, then removes the files.
- English and German user interface, switchable in the settings.
- Applied wallpapers start again automatically after you log in.
- Installer that works without root rights.

### Known Issues

- Wallpapers with animated characters ("puppet" models) can look distorted, because linux-wallpaperengine can't animate them yet. Wallora marks these wallpapers with a warning sign.
- Some scenes look different from Wallpaper Engine on Windows or stay black. This depends on linux-wallpaperengine.
- Deleting needs one click in Steam: subscriptions can't be removed without your Steam login.
- The window needs at least 1400 × 820 pixels, which is too large for small laptop screens.
- So far only tested on KDE Plasma 6 (Wayland).

[Unreleased]: https://github.com/kuroamescript/wallora/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/kuroamescript/wallora/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/kuroamescript/wallora/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/kuroamescript/wallora/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/kuroamescript/wallora/releases/tag/v0.1.0
