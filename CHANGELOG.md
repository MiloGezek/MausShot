# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-06-18

### Added
- Switchable interface language (German/English): set via the `LANGUAGE` option
  and changeable at runtime from the tray menu (Sprache / Language).

## [0.1.0] - 2026-06-18

First public release. The tool has been in daily personal use for a while and is
now cleaned up and published.

### Added
- Single screenshot by holding the forward thumb button (X2): drag a region, it
  goes to the clipboard and is saved as a PNG file.
- Collect mode by holding the back thumb button (X1): drag several regions one
  after another (the selection window stays open, each region is numbered);
  holding again or right-clicking stitches them into one image, stacked
  vertically.
- A short button press stays normal forward/back navigation (the click is
  replayed).
- Tray icon with status (active/paused), toggle, open folder, quit.
- Multi-monitor and HiDPI aware capture.
- Optional autostart and desktop shortcuts (set up via the included scripts).
- Diagnostic tools under `tools/` to detect what signals the mouse buttons send
  (`detect_button.py`, `detect_raw.py`).

[Unreleased]: https://github.com/MiloGezek/MausShot/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/MiloGezek/MausShot/releases/tag/v0.1.1
[0.1.0]: https://github.com/MiloGezek/MausShot/releases/tag/v0.1.0
