# KDE Snip

A screenshot tool for **KDE Plasma 6 on Wayland**, inspired by the Windows 11 Snipping Tool.
Press **PrtSc** or **Win+Shift+S**: the screen freezes, a toolbar appears, and you select what to capture.

![Selecting an area](screenshots/panel.png)

It can also copy text straight from the screen:

![Picking words to copy](screenshots/copy-text.png)

## Features

- **Four capture modes:** rectangle, window, full screen and freeform
- **Window mode** captures the chosen window even if another window covers it
- **Text mode:** select words and copy them. Text is read from the app itself when possible,
  otherwise with OCR (Tesseract)
- **Editing and screen recording** through Spectacle
- **Light and dark** colors that follow your Plasma theme
- **Works offline:** the code makes no network connections

Every capture is copied to the clipboard and saved to `Screenshots` in your Pictures folder.

> The tooltips and notifications are currently in Uzbek.

## Requirements

- KDE Plasma 6 with a Wayland session. It does not work on GNOME.
- Python 3 with PySide6 (QtWidgets and QtDBus)
- `wl-clipboard`, `notify-send`, Spectacle and `gcc`
- For text mode: Tesseract with language data, `python3-gi` and the AT-SPI bindings

Tested on Kubuntu 26.04. On Debian-based systems the installer adds missing packages with `apt`;
on other distributions, install them yourself first.

## Installation

```bash
git clone https://github.com/sardor-io/kde-snip.git
cd kde-snip
bash install.sh
```

Run it without `sudo`. The installer:

- copies the program to `~/.local/bin` and `~/.local/share/snip`
- moves **PrtSc** and **Win+Shift+S** from Spectacle to Snip
- turns on desktop accessibility (AT-SPI) at login, which text mode needs to read text from apps

To remove it, run `bash uninstall.sh`, then give PrtSc back to Spectacle in
**System Settings → Keyboard → Shortcuts**.

## Usage

| Action | How |
|---|---|
| Capture an area | Drag, then release |
| Change mode | Third button on the toolbar |
| Copy text | Turn on the text button, select an area, pick words, press **Ctrl+C** |
| Stop a recording | **Win+Shift+R** |
| Cancel | **Esc** or right-click |

## How it works

- `snip` is the interface, written in Python with PySide6.
- `snip-grab.c` is a small helper that gets the screen image from KWin over D-Bus.
  If it fails, Snip falls back to Spectacle, which is slower.
- `a11y_text.py` reads text from the app under the selection.

Unexpected errors are written to `~/.cache/snip.log`. Code comments are in Uzbek.

## License

GNU GPL v3 (`GPL-3.0-only`), see [LICENSE](LICENSE).

Some icons in `icons/` come from Microsoft's
[Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) and are under the
[MIT License](icons/LICENSE-Fluent.txt). This project is not affiliated with Microsoft or KDE.
