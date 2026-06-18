# Contributing

Glad you want to contribute. This is a small, practical tool. Bug reports,
ideas, and modest improvements are welcome. For larger changes, please open an
issue first so we don't work past each other.

## Development setup
Windows 10/11, Python 3.10 or newer:

```powershell
git clone https://github.com/MiloGezek/MausShot.git
cd MausShot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

## Before a pull request
- Lint: `.\.venv\Scripts\python.exe -m flake8 .`
- Tests: `.\.venv\Scripts\python.exe -m pytest -q`
- Test changes to the GUI or mouse hook by hand (single and collect mode, tray
  menu, short press = navigation).

## Style
- PEP 8, line length up to 100 characters (see `.flake8`).
- Code comments are currently in German, matching the existing code. Please
  match the surrounding style.

## Branches
- Changes go against `staging`.
- `main` is the published state.

## Reporting bugs
Please open an issue with your Windows version, mouse type/model, and a short
description: what you did, what happened, and what you expected.
