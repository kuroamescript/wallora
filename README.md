<p align="center">
  <img src="src/wallora/assets/wallora-256.png" width="120" alt="Wallora logo">
</p>

<h1 align="center">Wallora</h1>

<p align="center">Pick your Wallpaper Engine wallpapers on Linux – with a live preview on your desktop.</p>

<p align="center">
  <a href="https://github.com/kuroamescript/wallora/releases"><img src="https://img.shields.io/github/v/release/kuroamescript/wallora?include_prereleases&label=version" alt="Version"></a>
  <a href="https://github.com/kuroamescript/wallora/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/kuroamescript/wallora/ci.yml?branch=main&label=tests" alt="Tests"></a>
  <img src="https://img.shields.io/badge/platform-Linux-informational" alt="Platform: Linux">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/kuroamescript/wallora" alt="License: MIT"></a>
</p>

![Wallora main window](docs/screenshots/main.png)

Wallora is a desktop app for people who own [Wallpaper Engine](https://store.steampowered.com/app/431960/) on Steam but use Linux.
It lists the wallpapers you subscribed to in the Steam Workshop, plays each one on your desktop as soon as you click it, and keeps it when you press **Apply**.
The wallpapers themselves are rendered by [wallora-renderer](https://github.com/kuroamescript/wallora-renderer), a version of [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) with fixes that aren't in the official one yet (animated characters, more Workshop shaders). Wallora also works with the official linux-wallpaperengine.

**Current version: 0.5.0** (development release) · [Download](https://github.com/kuroamescript/wallora/releases) · [Changelog](CHANGELOG.md)

## Features

- **Live preview** on your real desktop – Apply keeps the wallpaper, Cancel restores the previous one
- **Every screen separately**, screens are detected automatically
- List and grid view with animated previews, search and favorites
- Newly subscribed wallpapers are marked as new and shown at the top
- Per-screen settings: sound, volume, frame rate, scaling, pause while a fullscreen app runs
- **Safe apply**: a wallpaper that crashes right away is replaced by the previous one
- **Animated characters** ("puppet" models) and many more Workshop wallpapers display correctly with wallora-renderer
- **Web wallpapers** play with wallora-renderer 0.2 or newer
- **Workshop presets** (saved settings for another wallpaper) play with wallora-renderer 0.3 or newer
- **Problem detection**: wallpapers for which the renderer reports errors get a warning sign, and **Report problem** opens a prefilled bug report
- **Wallpaper settings**: scene wallpapers that bring their own options (colors, switches, sliders, choices, text) can be adjusted with **Customize**, with a live preview (music pickers play with wallora-renderer 0.6 or newer)
- **KDE Plasma:** a switch keeps your desktop icons visible above the wallpaper and makes the fullscreen pause work
- Delete wallpapers together with their Workshop subscription
- English and German interface
- Applied wallpapers start again automatically after login

| Grid view | Settings |
|---|---|
| ![Grid view](docs/screenshots/grid.png) | ![Settings](docs/screenshots/settings.png) |

<sub>The screenshots show real Steam Workshop wallpapers from the author's library.</sub>

## Requirements

- **Linux** with a systemd user session
- **Desktop:** tested on KDE Plasma 6 (Wayland). Other desktops that linux-wallpaperengine supports may work but are untested. GNOME on Wayland is not supported by linux-wallpaperengine.
- **Wallpaper Engine** bought and installed through Steam (it provides the Workshop wallpapers and shared assets)
- **A renderer:** [wallora-renderer](https://github.com/kuroamescript/wallora-renderer) (recommended) or the official [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine)
- **Python 3.10+** and **PyQt6** with **Qt 6.9 or newer** (Qt Quick and Qt SVG)
- **ffmpeg** (optional, shows resolution and length of video wallpapers)

On Arch Linux and Arch-based distributions:

```bash
sudo pacman -S --needed python-pyqt6 qt6-declarative qt6-svg ffmpeg
curl -LO https://github.com/kuroamescript/wallora-renderer/releases/download/v0.6.0/wallora-renderer-0.6.0-1-x86_64.pkg.tar.zst
curl -L -o wallora-renderer.SHA256SUMS https://github.com/kuroamescript/wallora-renderer/releases/download/v0.6.0/SHA256SUMS
sha256sum -c wallora-renderer.SHA256SUMS
sudo pacman -U wallora-renderer-0.6.0-1-x86_64.pkg.tar.zst
```

On other distributions, install the same components with your package manager and build wallora-renderer from source as described in [its README](https://github.com/kuroamescript/wallora-renderer#readme), or install the official linux-wallpaperengine. If your distribution ships a Qt older than 6.9, install PyQt6 with `python3 -m pip install --user "PyQt6>=6.9"` instead.

## Installation

Download the latest release, check it and run the installer. It installs into `~/.local` and needs no root rights.

```bash
curl -LO https://github.com/kuroamescript/wallora/releases/download/v0.5.0/wallora-0.5.0.tar.gz
curl -LO https://github.com/kuroamescript/wallora/releases/download/v0.5.0/SHA256SUMS
sha256sum -c SHA256SUMS
tar xzf wallora-0.5.0.tar.gz
cd wallora-0.5.0
./install.sh
```

- **Update:** run `./install.sh` from the newer release. Your settings are kept.
- **Uninstall:** `./install.sh --uninstall` (also gives KDE Plasma its own wallpaper back)

## Usage

1. Start **Wallora** from your application menu.
2. Choose a screen on the left.
3. Click a wallpaper – it plays on that screen right away.
4. Press **Apply** to keep it or **Cancel** to go back to the previous one.

Many scene wallpapers bring their own settings, such as colors, a clock or rain. Click **Customize** under the title to change them: every change plays on your desktop right away, **Apply** keeps it for this wallpaper and **Cancel** undoes it.

Use **Get more wallpapers** to open the Steam Workshop. Wallpapers you subscribe to there show up in Wallora automatically.
Sound, frame rate, scaling and the interface language are in **Settings**.

**On KDE Plasma (Wayland)**, the wallpaper covers your desktop icons at first. Switch on **Keep desktop icons visible** in **Settings** to bring them back; it also makes **Pause for fullscreen apps** work. The switch is off by default because it changes Plasma's own settings: it sets the wallpaper type of all your desktops to a transparent one called “Wallora”, enables a small KWin script and restarts the Plasma panel once. Switching it off restores your previous wallpaper.

Wallora stores your choice per screen in `~/.config/wallora/wallpapers.conf`. A systemd user service (`wallora-wallpaper@<screen>.service`) runs the renderer for every screen, so wallpapers keep running after you close Wallora.

## Known limitations

- Some scenes still look different from Wallpaper Engine on Windows or stay black. Wallora marks wallpapers for which the renderer reports errors – please use **Report problem**, so they can be fixed.
- With the official linux-wallpaperengine, animated characters ("puppet" models) look distorted; wallora-renderer animates them. Physics of characters (cloth, hair) isn't simulated yet.
- Images that a web preset brings along may not show: for security, web pages can't load files from disk.
- **Customize** works for scene wallpapers only: the renderer can't pass settings to web wallpapers yet. Settings that pick an image, a file or a keyboard shortcut aren't offered.
- Deleting a wallpaper needs one click in Steam, because subscriptions can't be removed without your Steam login.
- Web wallpapers and presets are only listed with wallora-renderer (web from 0.2, presets from 0.3); the official linux-wallpaperengine currently crashes with web wallpapers ([#628](https://github.com/Almamu/linux-wallpaperengine/issues/628)) and stops at presets ([#600](https://github.com/Almamu/linux-wallpaperengine/issues/600)).
- Wallpapers don't react to the mouse. Otherwise they would take every click, and the desktop's right-click menu wouldn't open.
- On KDE Plasma, **Pause for fullscreen apps** only works while **Keep desktop icons visible** is on, because KWin doesn't tell the renderer about fullscreen windows. A desktop you add later (a new screen or activity) is included the next time you start Wallora.
- The window needs at least 1200 × 675 pixels. Below 1672 × 941 the interface is scaled down, so text gets smaller on small screens.

## Development

```bash
git clone https://github.com/kuroamescript/wallora.git
cd wallora
PYTHONPATH=src python3 -m wallora              # run from source
python3 -m unittest discover -s tests -t .     # run the tests
python3 scripts/release.py check               # check version consistency
```

Bug reports and ideas are welcome in the [issue tracker](https://github.com/kuroamescript/wallora/issues).
Commits follow [Conventional Commits](https://www.conventionalcommits.org/), and every user-facing change is added to the `[Unreleased]` section of the [changelog](CHANGELOG.md).

## License

Wallora is released under the [MIT License](LICENSE).
It is not affiliated with Wallpaper Engine, Valve or Steam. Workshop wallpapers belong to their creators.
