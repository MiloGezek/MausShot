# MausShot

A small Windows tool that triggers screenshots from a mouse thumb button: hold
the button, drag a rectangle, done. The result goes to the clipboard and is also
saved as a PNG. Think of it like the Windows Snipping Tool, but triggered with
the mouse's forward/back buttons instead of a keyboard shortcut.

> Deutsche Version: [README.de.md](README.de.md)

This tool started as a small helper for my own workflow. I cleaned it up and
published it because it might be useful to others as well. It is not a big
product, just a focused little utility.

## Why it exists

My mouse has three thumb buttons: forward, back, and a middle one that did
nothing for me. I originally wanted to use that middle button for screenshots.
It turned out that the button sends no signal to Windows at all in its default
state (not even at the HID level). Without the vendor's software there is
nothing to capture.

So instead MausShot uses the forward/back buttons, which work anyway: a short
press stays normal navigation, a long press starts a screenshot. That way I need
no extra drivers and don't have to permanently reassign a button.

## What it does

- **Single screenshot:** hold the forward button (X2), drag a region, and it
  lands in the clipboard and as a PNG file.
- **Collect mode:** hold the back button (X1). The selection window stays open
  and you drag several regions one after another (numbered, with a counter).
  Holding again or right-clicking stitches them into one image, stacked
  vertically.
- **Navigation still works:** a short press is replayed as a real click, so
  forward/back keep working.
- **Multi-monitor and HiDPI:** capture spans the whole virtual desktop,
  pixel-accurate.
- **Tray icon:** shows active/paused, can be toggled; open folder; quit.
- **Clipboard and file:** every result is in the clipboard right away and saved
  under `Pictures\MausShot\`.
- **Autostart** can be set up optionally.

## What it is not

- Not an image editor: no arrows, text, or blurring.
- Not a cloud service: nothing is uploaded, no account, no telemetry.
- No OCR, no scrolling capture, no video.
- Not cross-platform: it uses Windows APIs and runs on Windows only.
- Not a replacement for full tools like ShareX. It is a focused helper for this
  one motion.

## Screenshots

To follow. The selection overlay and the tray menu would make sense here; there
is room for them under `docs/`.

## Requirements

- Windows 10 or 11
- Python 3.10 or newer (developed and tested with 3.13)
- A mouse with forward/back thumb buttons that send the standard **X1/X2**
  mouse buttons (most do). Buttons that are only bound through vendor software
  and otherwise send nothing cannot be used (see "Why it exists").

## Installation

```powershell
git clone https://github.com/MiloGezek/MausShot.git
cd MausShot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Running it

Start:

```powershell
.\.venv\Scripts\python.exe mausshot.py
```

Or use `start_mausshot.bat`, which starts without a console window, just the
tray icon. Quit via the tray menu or `stop_mausshot.bat`.

Usage:

| Action | Result |
|--------|--------|
| Hold forward (X2) ~0.4 s | Single screenshot: drag a region, goes to clipboard and file |
| Hold back (X1) ~0.4 s | Collect mode: several regions; hold again or right-click to stitch into one image |
| Short press | normal forward/back navigation |
| ESC or right-click (single) | cancel the selection |
| Tray icon right-click | Active/Paused, language, open folder, quit |

While dragging, a small label shows the size and position of the region; after
saving, a short confirmation appears.

### Autostart

To start automatically at sign-in, put a shortcut to `pythonw.exe` with the
argument `mausshot.py` into the startup folder (`shell:startup`). Using
`pythonw.exe` (instead of `python.exe`) keeps it from opening a console window.
Only one instance runs at a time.

## Configuration

Settings live at the top of `mausshot.py` in the `EINSTELLUNGEN` block:

| Constant | Meaning |
|----------|---------|
| `SINGLE_BUTTON` | button for a single screenshot: `"x2"`=forward, `"x1"`=back, `None`=off |
| `BATCH_BUTTON` | button for collect mode: `"x1"`=back, `"x2"`=forward, `None`=off |
| `LONG_PRESS_MS` | hold duration in ms before it triggers (default 400) |
| `SAVE_DIR` | target folder for screenshots |
| `DIM` | dimming of the frozen image while selecting (0.0 to 1.0) |
| `COMBINE_GAP` | gap (px) between images in the stitched collect image |
| `LANGUAGE` | UI language: `"de"` or `"en"` (also switchable at runtime via the tray) |

There is deliberately no separate config file. For a tool this size a few
constants in the script are easier to follow.

The interface starts in the language set by `LANGUAGE` and can be switched
anytime from the tray menu (Sprache / Language).

## Examples

- **Quickly paste into a chat:** hold forward, drag a region, then Ctrl+V in the
  chat.
- **Combine several spots:** hold back, drag three regions one after another,
  hold back again. The result is one image with all three stacked, right in the
  clipboard.

## Diagnostic tools (optional)

Under `tools/` there are two small scripts to check what signals a mouse button
actually sends:

- `tools/detect_button.py`: shows mouse and keyboard events (via `pynput`).
- `tools/detect_raw.py`: reads raw HID / Raw Input reports (via `ctypes`).

Handy when a button "does nothing" and you want to know whether it sends a
standard signal, a key code, or really nothing at all.

## Known limitations

- Windows only.
- Works only with buttons that send X1/X2. Buttons bound exclusively through
  vendor software send nothing otherwise, and MausShot cannot capture those.
- The selection overlay dims with a stipple pattern (not a true alpha layer).
  It works, but looks a bit coarse.
- On Windows 11 the tray icon often ends up in the overflow behind the `^`
  arrow at first.
- No automated tests for the GUI and hook parts (see below).

## Tests

There are a few unit tests for the pure helper functions:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

The GUI and mouse-hook parts (overlay, global hook, clipboard) cannot be tested
sensibly in an automated way and are checked by hand.

## Roadmap

Nothing here is promised, more a list of what would make sense next:

- Stitch regions side by side as an option, not only vertically
- Quick capture without a selection (whole screen or active window)
- Optional config file instead of constants in the script
- A standalone `.exe` (PyInstaller) so Python isn't required

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bugs and ideas are welcome via GitHub
issues.

## License

MIT, see [LICENSE](LICENSE).

## Contact

Questions, bugs, ideas: best as an issue in the GitHub repository.
