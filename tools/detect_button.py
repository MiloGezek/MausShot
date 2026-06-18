"""
MausShot - Phase 1: Tasten-Erkennung

Protokolliert global alle Maus- und Tastatur-Events. Damit findest du heraus,
welchen Code deine mittlere Daumentaste sendet (eine Maustaste, einen Tastencode
oder gar nichts Erfassbares).

Bedienung:
  1. Skript starten.
  2. Nacheinander die drei Daumentasten druecken (vor / zurueck / mitte).
  3. Beobachten, was jeweils in der Konsole erscheint.
  4. Mit der mittleren Taste mehrfach klicken und merken, welche Zeile dabei kommt.
  5. Beenden mit ESC (oder Strg+C).
"""

import sys
from datetime import datetime

from pynput import mouse, keyboard


def ts() -> str:
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def log(kind: str, text: str) -> None:
    print(f"[{ts()}] {kind:<9} {text}", flush=True)


# --- Maus ------------------------------------------------------------------

def on_click(x, y, button, pressed):
    state = "GEDRUECKT " if pressed else "losgelassen"
    # button ist z.B. Button.left, Button.x1, Button.x2, Button.middle ...
    log("MAUS", f"{state} -> {button!r}  (Position {x},{y})")


def on_scroll(x, y, dx, dy):
    log("MAUS", f"Scroll dx={dx} dy={dy}  (Position {x},{y})")


# --- Tastatur (falls die Taste per Treiber als Tastenkombi gesendet wird) ---

def on_press(key):
    if key == keyboard.Key.esc:
        log("INFO", "ESC erkannt - beende.")
        return False  # stoppt den Keyboard-Listener
    log("TASTATUR", f"GEDRUECKT  -> {key!r}")


def on_release(key):
    log("TASTATUR", f"losgelassen -> {key!r}")


def main() -> int:
    print("=" * 70)
    print(" MausShot - Tasten-Erkennung")
    print("=" * 70)
    print(" Druecke nacheinander deine drei Daumentasten.")
    print(" Achte darauf, welche Zeile bei der MITTLEREN Taste erscheint.")
    print(" Beenden: ESC  (oder Strg+C im Terminal)")
    print("-" * 70)

    mouse_listener = mouse.Listener(on_click=on_click, on_scroll=on_scroll)
    keyboard_listener = keyboard.Listener(on_press=on_press, on_release=on_release)

    mouse_listener.start()
    keyboard_listener.start()

    try:
        # Wir warten, bis der Keyboard-Listener (durch ESC) endet.
        keyboard_listener.join()
    except KeyboardInterrupt:
        log("INFO", "Strg+C - beende.")
    finally:
        mouse_listener.stop()
        keyboard_listener.stop()

    print("-" * 70)
    print(" Fertig. Welche Zeile kam bei der mittleren Taste?")
    return 0


if __name__ == "__main__":
    sys.exit(main())
