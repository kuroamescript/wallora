# Changelog

All notable changes to Wallora are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.6.0] - 2026-12-22

### Added

- **Keep desktop icons visible (KDE Plasma):** a new switch in Settings keeps the wallpaper below your desktop icons, also after a restart. It also makes **Pause for fullscreen apps** work, which had no effect on KDE Plasma (Wayland) before. The switch is off by default because it changes Plasma's own settings: a transparent wallpaper type and a small KWin script, both called “Wallora”. Switching it off or uninstalling Wallora restores your previous wallpaper.

### Changed

- **Wallpapers no longer react to the mouse.** This is what makes the desktop's right-click menu work again (see below). Effects that follow the mouse pointer stay still.

### Fixed

- **Right-click on the desktop did nothing** while a wallpaper was running, because the wallpaper took every click. Clicks now go to the desktop, older saved settings included.
- **Black desktop after a compositor crash:** when KWin crashed and restarted, the wallpapers stayed off until the next login. They now start again by themselves.
- **Hand-written renderer options were lost:** options added to `wallpapers.conf` by hand (e.g. `--layer=background`) are kept when you press Apply on the Settings page.
- **Everything marked as new:** when the Steam library wasn't available for a moment (e.g. a drive that isn't mounted), all wallpapers counted as new afterwards.
- **Deleting a wallpaper that a running preset needs** is now refused, like deleting a running wallpaper. Before, the preset lost its files.

## [0.5.0] - 2026-12-05

### Added

- **Wallpaper settings:** scene wallpapers that bring their own options (colors, switches, sliders, choices, text) get a **Customize** panel. Every change plays on your desktop right away; **Apply** keeps it for that wallpaper, **Cancel** undoes it, and **Reset to defaults** goes back to the creator's values. Wallpapers that pick their music in their settings play it with wallora-renderer 0.6 or newer.
- **Version in the corner:** the bottom left of the window shows which version is running. A build run from a git checkout also shows the commit (e.g. `0.4.1-3-g81bb072`), so a test build never looks like the release.

### Changed

- **Wallora stays open** after Apply and Cancel, and says “Applied” when the new wallpaper runs. Before, both buttons closed the window, which looked like a crash, above all after customizing a wallpaper. Close Wallora with the × as usual.
- **Settings during a preview:** Apply on the Settings page now works while a wallpaper is previewed or customized. The options are saved for that screen and the preview restarts with them, so turning the sound on is heard right away. Before, Wallora refused with “Apply or cancel the preview first”.
- **Sound hint in Customize:** while the sound is off on a screen, the Customize panel says so and offers **Turn sound on**, so music settings are no longer changed without being heard.

### Fixed

- **Sound never played** while another app had an audio stream open, even a silent one (a desktop pet, a browser, a chat app): the renderer's automute counts every open stream as playing. With sound on, Wallora now always passes `--noautomute`, older saved settings included.

## [0.4.1] - 2026-11-30

### Changed

- New editorial layout with text-based navigation and a tile grid, keyboard support for every control, Fira Sans and a new icon. Long wallpaper titles wrap to two lines.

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

[Unreleased]: https://github.com/kuroamescript/wallora/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/kuroamescript/wallora/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/kuroamescript/wallora/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/kuroamescript/wallora/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/kuroamescript/wallora/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/kuroamescript/wallora/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/kuroamescript/wallora/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/kuroamescript/wallora/releases/tag/v0.1.0
