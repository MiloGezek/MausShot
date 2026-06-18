# Security

MausShot runs entirely locally. There are no network features, no telemetry, and
no uploads. Technically, the tool does the following:

- It installs a global low-level mouse hook (Windows) to detect the thumb
  buttons. Keystrokes are not recorded.
- On trigger, it captures the screen contents (all monitors) and crops the
  selected region.
- It puts the result on the clipboard and saves it as a PNG under
  `Pictures\MausShot\`.

Screenshots can contain sensitive content. The saved files are stored
unencrypted in that folder, which is worth keeping in mind when sharing or
cleaning up.

The diagnostic scripts under `tools/` log mouse and keyboard events to the
console for debugging. They are not needed for normal use and should not be left
running.

## Supported versions
The latest version is maintained (currently 0.1.x).

## Reporting a vulnerability
Please use the "Report a vulnerability" feature under the *Security* tab of the
GitHub repository (private vulnerability reporting), or open an issue without
sensitive details. I will look into it when I can, with no fixed response time
(this is a hobby project).
