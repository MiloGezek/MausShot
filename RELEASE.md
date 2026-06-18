# Release guide

A short, manual process for cutting a new version. MausShot is a single Python
script, so there is no build step and (so far) no packaged distribution; it runs
directly from source.

## Prerequisites
- Git and the GitHub CLI (`gh`) set up
- A dev environment with the dev dependencies:

  ```powershell
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
  ```

## 1. Check
```powershell
.\.venv\Scripts\python.exe -m flake8 .
.\.venv\Scripts\python.exe -m pytest -q
```
The GUI and hook parts cannot be tested automatically (see the note in the
README). Before a release, start the tool by hand once and try both modes.

## 2. Set the version
- Update `__version__` in `mausshot.py`.
- In `CHANGELOG.md`, rename the `Unreleased` section to the new version and set
  a date.

## 3. Commit and tag
```powershell
git add -A
git commit -m "Release v0.1.0"
git tag -a v0.1.0 -m "MausShot 0.1.0"
git push origin main
git push origin v0.1.0
```

## 4. Create the GitHub release
```powershell
gh release create v0.1.0 --title "MausShot 0.1.0" --notes "See CHANGELOG.md"
```

## 5. Artifacts (optional)
No binaries are shipped at the moment. If you want a standalone `.exe` without a
Python install, you can build it later with PyInstaller (see the roadmap) and
attach it to the release:
```powershell
gh release upload v0.1.0 dist\MausShot.exe
```

## Branch model
- `staging`: collection branch for ongoing work.
- `main`: published, stable state. **Only `main` is public.**

`staging` is merged into `main` before a release.
