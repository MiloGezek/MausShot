"""Minimaler Test-Satz fuer die reinen Hilfsfunktionen.

Die GUI- und Hook-Teile lassen sich nicht sinnvoll automatisiert testen
(globaler Maus-Hook, Vollbild-Overlay, Zwischenablage). Hier werden daher
nur die logiknahen, reinen Funktionen geprueft. Das Importieren von
``mausshot`` benoetigt Windows (ctypes/win32) und ist daher Windows-only.
"""

from PIL import Image

import mausshot


def test_code_mapping():
    assert mausshot._code("x1") == mausshot.XBUTTON1
    assert mausshot._code("x2") == mausshot.XBUTTON2
    assert mausshot._code(None) is None


def test_combine_vertical_size():
    a = Image.new("RGB", (100, 40))
    b = Image.new("RGB", (80, 30))
    combined = mausshot.combine_vertical([a, b], gap=10)
    # Breite = groesste Einzelbreite, Hoehe = Summe + ein Abstand
    assert combined.size == (100, 80)


def test_combine_vertical_single_image():
    a = Image.new("RGB", (50, 20))
    assert mausshot.combine_vertical([a], gap=10).size == (50, 20)


def test_make_icon():
    img = mausshot.make_icon(True)
    assert img.size == (64, 64)
    assert img.mode == "RGBA"
