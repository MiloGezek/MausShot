"""
MausShot - Screenshot per Daumentaste (Snippy-Stil), Zwischenablage & Sammel-Modus

Ausloeser (Daumentaste lange halten; kurzer Tipp = normale Navigation):
  - VOR-Taste (x2) halten -> Einzel-Screenshot: Rechteck aufziehen
        -> Zwischenablage + Datei
  - ZURUECK-Taste (x1) halten -> Sammel-Modus: das Auswahl-Fenster bleibt offen,
        beliebig viele Ausschnitte nacheinander aufziehen (hell + nummeriert,
        mit Zaehler). ZURUECK-Taste erneut halten (oder Rechtsklick) = fertig:
        alle Ausschnitte untereinander zu EINEM Bild -> Zwischenablage + Datei.
        ESC = Sammlung verwerfen.

Auswahl-Bedienung: linke Maustaste halten, Rechteck aufziehen, loslassen.

Tray-Icon (unten rechts): Rechtsklick -> Aktiv/Pausiert umschalten,
Screenshot-Ordner oeffnen, Beenden.

Konfiguration: siehe Block "EINSTELLUNGEN".
"""

import ctypes
import io
import os
import queue
import sys
import threading
import time
import traceback
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

# DPI-Awareness MUSS vor jeglicher GUI gesetzt werden (tkinter & Screenshot
# muessen in denselben physischen Pixeln rechnen).
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_DPI_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import tkinter as tk  # noqa: E402
import mss  # noqa: E402
import pystray  # noqa: E402
from pystray import Menu, MenuItem  # noqa: E402
from PIL import Image, ImageTk, ImageDraw  # noqa: E402

__version__ = "0.1.0"


# ============================ EINSTELLUNGEN ================================
# Welche Daumentaste macht einen EINZEL-Screenshot? "x2"=Vor, "x1"=Zurueck, None=aus
SINGLE_BUTTON = "x2"
# Welche Daumentaste SAMMELT Ausschnitte? "x1"=Zurueck, "x2"=Vor, None=aus
BATCH_BUTTON = "x1"
# Ab welcher Haltedauer (Millisekunden) gilt es als "lang gedrueckt"?
LONG_PRESS_MS = 400
# Zielordner fuer die Screenshots:
SAVE_DIR = Path.home() / "Pictures" / "MausShot"
# Abdunklung des eingefrorenen Bildes beim Auswaehlen (0.0=schwarz .. 1.0=hell):
DIM = 0.45
# Abstand (px) zwischen den Bildern im kombinierten Sammel-Bild:
COMBINE_GAP = 10
# ==========================================================================


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# --- Konstanten ------------------------------------------------------------
WH_MOUSE_LL = 14
WM_XBUTTONDOWN = 0x020B
WM_XBUTTONUP = 0x020C
LLMHF_INJECTED = 0x00000001
XBUTTON1 = 0x0001  # Zurueck
XBUTTON2 = 0x0002  # Vor
INPUT_MOUSE = 0
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
CF_DIB = 8
GMEM_MOVEABLE = 0x0002
ERROR_ALREADY_EXISTS = 183

ULONG_PTR = ctypes.c_size_t
LRESULT = ctypes.c_ssize_t


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUT_UNION)]


HOOKPROC = ctypes.CFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM,
                            wintypes.LPARAM)

# --- Prototypen (restype wichtig wegen 64-Bit-Handles!) --------------------
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC,
                                     wintypes.HINSTANCE, wintypes.DWORD]
user32.CallNextHookEx.restype = LRESULT
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int,
                                  wintypes.WPARAM, wintypes.LPARAM]
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.SendInput.restype = wintypes.UINT
user32.SendInput.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                               wintypes.UINT, wintypes.UINT]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL,
                                  wintypes.LPCWSTR]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.restype = wintypes.BOOL
user32.SetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.CloseClipboard.restype = wintypes.BOOL


# --- Zwischenablage: Bild als CF_DIB ablegen -------------------------------
def image_to_clipboard(img):
    """Legt ein PIL-Bild als DIB in die Windows-Zwischenablage."""
    output = io.BytesIO()
    img.convert("RGB").save(output, "BMP")
    data = output.getvalue()[14:]  # BITMAPFILEHEADER (14 Byte) abschneiden
    output.close()

    opened = False
    for _ in range(20):
        if user32.OpenClipboard(None):
            opened = True
            break
        time.sleep(0.02)
    if not opened:
        print("Zwischenablage nicht verfuegbar.", flush=True)
        return False
    try:
        user32.EmptyClipboard()
        hglob = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not hglob:
            return False
        ptr = kernel32.GlobalLock(hglob)
        if not ptr:
            return False
        ctypes.memmove(ptr, data, len(data))
        kernel32.GlobalUnlock(hglob)
        user32.SetClipboardData(CF_DIB, hglob)  # System uebernimmt hglob
        return True
    finally:
        user32.CloseClipboard()


def _send_xbutton_click(xbutton):
    """Vollstaendiger XBUTTON-Klick (down+up) - haelt normale Navigation bei
    kurzem Tipp am Leben."""
    arr = (INPUT * 2)()
    for i, flag in enumerate((MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP)):
        arr[i].type = INPUT_MOUSE
        arr[i].u.mi.mouseData = xbutton
        arr[i].u.mi.dwFlags = flag
    user32.SendInput(2, ctypes.byref(arr), ctypes.sizeof(INPUT))


def _code(button):
    if button == "x1":
        return XBUTTON1
    if button == "x2":
        return XBUTTON2
    return None


class GestureTrigger(threading.Thread):
    """Low-Level-Maus-Hook. mapping: {XBUTTON-Code: modus}. Langes Halten ->
    on_long(modus); kurzer Tipp -> Klick nachsenden (Navigation bleibt)."""

    def __init__(self, on_long, mapping, long_ms=400):
        super().__init__(daemon=True)
        self.on_long = on_long
        self.mapping = mapping
        self.long_ms = long_ms
        self.enabled = True  # vom Tray-Icon umschaltbar
        self._hook = None
        self._proc = HOOKPROC(self._hook_proc)  # Referenz halten!
        self._press_t = {}

    def _hook_proc(self, nCode, wParam, lParam):
        # Bei "pausiert" alle Tasten unveraendert durchreichen.
        if nCode == 0 and self.enabled:
            ms = ctypes.cast(lParam,
                             ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            injected = ms.flags & LLMHF_INJECTED
            xbtn = (ms.mouseData >> 16) & 0xFFFF
            if not injected and xbtn in self.mapping:
                if wParam == WM_XBUTTONDOWN:
                    self._press_t[xbtn] = time.monotonic()
                    return 1
                if wParam == WM_XBUTTONUP:
                    t = self._press_t.pop(xbtn, None)
                    held = (time.monotonic() - t) * 1000 if t else 0
                    if held >= self.long_ms:
                        self.on_long(self.mapping[xbtn])
                    else:
                        _send_xbutton_click(xbtn)
                    return 1
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def run(self):
        hmod = kernel32.GetModuleHandleW(None)
        self._hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._proc, hmod, 0)
        if not self._hook:
            print("FEHLER: Maus-Hook nicht gesetzt:",
                  ctypes.get_last_error(), flush=True)
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass

    def stop(self):
        if self._hook:
            user32.UnhookWindowsHookEx(self._hook)
            self._hook = None


# --- Bildschirm-Capture ----------------------------------------------------
def virtual_screen():
    g = user32.GetSystemMetrics
    return g(76), g(77), g(78), g(79)  # X, Y, Breite, Hoehe


def grab_virtual(sct, vx, vy, vw, vh):
    """Friert den virtuellen Desktop ein. Nutzt eine wiederverwendete
    MSS-Instanz (kein Neu-Aufbau pro Aufnahme -> schneller)."""
    raw = sct.grab({"left": vx, "top": vy, "width": vw, "height": vh})
    return Image.frombytes("RGB", (raw.width, raw.height), raw.rgb)


def combine_vertical(images, gap=COMBINE_GAP, bg=(255, 255, 255)):
    """Setzt mehrere Bilder untereinander zu einem zusammen (zentriert)."""
    w = max(im.width for im in images)
    h = sum(im.height for im in images) + gap * (len(images) - 1)
    canvas = Image.new("RGB", (w, h), bg)
    y = 0
    for im in images:
        canvas.paste(im, ((w - im.width) // 2, y))
        y += im.height + gap
    return canvas


def make_icon(active=True):
    """Tray-Icon als kleines Kamera-Symbol. Blau = aktiv, grau = pausiert."""
    body = (10, 132, 255, 255) if active else (130, 130, 130, 255)
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([22, 12, 36, 22], fill=body)            # Sucher-Aufsatz
    d.rounded_rectangle([6, 20, 58, 54], radius=7, fill=body)  # Gehaeuse
    d.ellipse([23, 28, 41, 46], fill=(255, 255, 255, 255))     # Linse aussen
    d.ellipse([27, 32, 37, 42], fill=body)                     # Linse innen
    return img


# --- Auswahl-Overlay (Snippy-Stil) -----------------------------------------
class SnipOverlay:
    """Einzel-Auswahl: Rechteck aufziehen -> on_done(crop) bzw. on_done(None).
    Schleier/Outline/Info werden EINMAL angelegt und beim Ziehen nur per
    coords()/itemconfigure() bewegt -> fluessiges Ziehen ohne Item-Neuerzeugung.
    Live-Info zeigt Groesse und Bildschirm-Position."""

    def __init__(self, root, full_img, vx, vy, vw, vh, on_done):
        self.full = full_img
        self.vx, self.vy = vx, vy
        self.on_done = on_done
        self.start = None
        self.w, self.h = full_img.width, full_img.height

        self.top = tk.Toplevel(root)
        self.top.overrideredirect(True)
        self.top.geometry(f"{vw}x{vh}+{vx}+{vy}")
        self.top.attributes("-topmost", True)
        self.top.configure(cursor="crosshair")

        self.canvas = tk.Canvas(self.top, width=vw, height=vh,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.photo = ImageTk.PhotoImage(full_img)
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)

        st = "gray50" if DIM <= 0.5 else "gray25"
        self._veil = [self.canvas.create_rectangle(
            0, 0, 0, 0, fill="black", stipple=st, width=0) for _ in range(4)]
        self._outline = self.canvas.create_rectangle(
            0, 0, 0, 0, outline="#ff3b30", width=2, state="hidden")
        self._info = self.canvas.create_text(
            0, 0, anchor="sw", fill="#ff3b30",
            font=("Segoe UI", 10, "bold"), state="hidden")
        self._set_veil(0, 0, 0, 0)   # ganzen Schirm abdunkeln

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.top.bind("<Escape>", lambda e: self._cancel())
        self.canvas.bind("<ButtonPress-3>", lambda e: self._cancel())
        self.top.focus_force()

    def _set_veil(self, x0, y0, x1, y1):
        w, h = self.w, self.h
        coords = [(0, 0, w, y0), (0, y1, w, h),
                  (0, y0, x0, y1), (x1, y0, w, y1)]
        for item, c in zip(self._veil, coords):
            self.canvas.coords(item, *c)

    def _on_press(self, e):
        self.start = (e.x, e.y)

    def _on_drag(self, e):
        if not self.start:
            return
        x0, y0 = self.start
        ax, bx = sorted((x0, e.x))
        ay, by = sorted((y0, e.y))
        self._set_veil(ax, ay, bx, by)
        self.canvas.coords(self._outline, ax, ay, bx, by)
        self.canvas.coords(self._info, ax + 4, ay - 6)
        self.canvas.itemconfigure(self._outline, state="normal")
        self.canvas.itemconfigure(
            self._info, state="normal",
            text=f"{bx - ax} × {by - ay} px   "
                 f"({ax + self.vx}, {ay + self.vy})")
        self.canvas.tag_raise(self._outline)
        self.canvas.tag_raise(self._info)

    def _on_release(self, e):
        if not self.start:
            return self._cancel()
        x0, y0 = self.start
        ax, bx = sorted((x0, e.x))
        ay, by = sorted((y0, e.y))
        self.top.destroy()
        if (bx - ax) >= 3 and (by - ay) >= 3:
            self.on_done(self.full.crop((ax, ay, bx, by)))
        else:
            self.on_done(None)

    def _cancel(self):
        self.top.destroy()
        self.on_done(None)


class MultiSnipOverlay:
    """Bleibendes Sammel-Overlay: mehrere Ausschnitte nacheinander aufziehen.
    Committete Bereiche werden hell + nummeriert dargestellt; ein Zaehler zeigt
    die Anzahl. Abschluss von aussen via finish() (zweiter Tastendruck); ESC =
    abbrechen. on_finish(crops_or_None) wird genau einmal aufgerufen."""

    def __init__(self, root, full_img, vx, vy, vw, vh, on_finish):
        self.full = full_img
        self.vx, self.vy = vx, vy
        self.on_finish = on_finish
        self.crops = []
        self.start = None
        self.w, self.h = full_img.width, full_img.height
        self._photos = []   # PhotoImage-Referenzen halten (sonst GC)
        self._done = False

        self.top = tk.Toplevel(root)
        self.top.overrideredirect(True)
        self.top.geometry(f"{vw}x{vh}+{vx}+{vy}")
        self.top.attributes("-topmost", True)
        self.top.configure(cursor="crosshair")

        w, h = self.w, self.h
        self.canvas = tk.Canvas(self.top, width=w, height=h,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self._base = ImageTk.PhotoImage(full_img)
        self.canvas.create_image(0, 0, anchor="nw", image=self._base)
        st = "gray50" if DIM <= 0.5 else "gray25"
        self.canvas.create_rectangle(0, 0, w, h, fill="black",
                                     stipple=st, width=0)
        self.hint = self.canvas.create_text(
            w // 2, 24, anchor="n", fill="white",
            font=("Segoe UI", 12, "bold"),
            text="Ausschnitt aufziehen   •   Zurueck-Taste / Rechtsklick = "
                 "fertig   •   ESC = abbrechen")
        self.counter = self.canvas.create_text(
            w // 2, 48, anchor="n", fill="#30d158",
            font=("Segoe UI", 11, "bold"), text="Gesammelt: 0")
        # persistente Live-Elemente (nur per coords/itemconfigure bewegt)
        self._live = self.canvas.create_rectangle(
            0, 0, 0, 0, outline="#ff3b30", width=2, state="hidden")
        self._live_info = self.canvas.create_text(
            0, 0, anchor="sw", fill="#ff3b30",
            font=("Segoe UI", 10, "bold"), state="hidden")

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<ButtonPress-3>", lambda e: self.finish())
        self.top.bind("<Escape>", lambda e: self.cancel())
        self.top.focus_force()

    def _on_press(self, e):
        self.start = (e.x, e.y)

    def _on_drag(self, e):
        if not self.start:
            return
        x0, y0 = self.start
        ax, bx = sorted((x0, e.x))
        ay, by = sorted((y0, e.y))
        self.canvas.coords(self._live, ax, ay, bx, by)
        self.canvas.coords(self._live_info, ax + 4, ay - 6)
        self.canvas.itemconfigure(self._live, state="normal")
        self.canvas.itemconfigure(
            self._live_info, state="normal",
            text=f"{bx - ax} × {by - ay} px   "
                 f"({ax + self.vx}, {ay + self.vy})")
        self.canvas.tag_raise(self._live)
        self.canvas.tag_raise(self._live_info)

    def _on_release(self, e):
        if not self.start:
            return
        x0, y0 = self.start
        self.start = None
        ax, bx = sorted((x0, e.x))
        ay, by = sorted((y0, e.y))
        self.canvas.itemconfigure(self._live, state="hidden")
        self.canvas.itemconfigure(self._live_info, state="hidden")
        if (bx - ax) < 3 or (by - ay) < 3:
            return
        crop = self.full.crop((ax, ay, bx, by))
        self.crops.append(crop)
        n = len(self.crops)
        # committeten Bereich wieder hell zeigen + nummerieren
        photo = ImageTk.PhotoImage(crop)
        self._photos.append(photo)
        self.canvas.create_image(ax, ay, anchor="nw", image=photo)
        self.canvas.create_rectangle(ax, ay, bx, by, outline="#30d158",
                                     width=2)
        self.canvas.create_oval(ax, ay, ax + 22, ay + 22, fill="#30d158",
                                width=0)
        self.canvas.create_text(ax + 11, ay + 11, fill="white",
                                font=("Segoe UI", 10, "bold"), text=str(n))
        self.canvas.itemconfigure(self.counter, text=f"Gesammelt: {n}")
        self.canvas.tag_raise(self.hint)
        self.canvas.tag_raise(self.counter)

    def finish(self):
        if self._done:
            return
        self._done = True
        self.top.destroy()
        self.on_finish(self.crops if self.crops else None)

    def cancel(self):
        if self._done:
            return
        self._done = True
        self.top.destroy()
        self.on_finish(None)


# --- Hauptanwendung --------------------------------------------------------
class MausShot:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.q = queue.Queue()
        self.busy = False
        self.multi_active = False
        self.multi_overlay = None
        self.enabled = True
        self.icon = None
        self.trig = None
        self._sct = mss.MSS()  # wiederverwendet -> schnellerer Aufnahme-Aufbau
        SAVE_DIR.mkdir(parents=True, exist_ok=True)

    # aus dem Hook-Thread aufgerufen -> nur signalisieren
    def on_long(self, mode):
        self.q.put(mode)

    def _poll(self):
        try:
            while True:
                mode = self.q.get_nowait()
                if mode == "__quit__":
                    self._shutdown()
                    return
                try:
                    self._dispatch(mode)
                except Exception:
                    print(f"[Fehler bei '{mode}']\n{traceback.format_exc()}",
                          flush=True)
        except queue.Empty:
            pass
        self.root.after(40, self._poll)

    def _dispatch(self, mode):
        if mode == "single":
            if not self.busy and not self.multi_active:
                self._capture(self._finish_single)
        elif mode == "batch":
            if self.multi_active and self.multi_overlay is not None:
                self.multi_overlay.finish()   # zweiter Druck -> fertig
            elif not self.busy:
                self._start_multi()

    def _shutdown(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
        if self.trig is not None:
            self.trig.stop()
        self.root.quit()

    def _capture(self, on_done):
        self.busy = True
        vx, vy, vw, vh = virtual_screen()
        full = grab_virtual(self._sct, vx, vy, vw, vh)
        SnipOverlay(self.root, full, vx, vy, vw, vh, on_done)

    def _save(self, img, suffix=""):
        ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = SAVE_DIR / f"Screenshot_{ts}{suffix}.png"
        img.save(path)
        return path

    def _flash(self, text, ms=1300):
        """Kurze Bestaetigungs-Einblendung unten mittig (kein Konsolenfenster)."""
        try:
            t = tk.Toplevel(self.root)
            t.overrideredirect(True)
            t.attributes("-topmost", True)
            tk.Label(t, text=text, bg="#1b1b1b", fg="white",
                     font=("Segoe UI", 11, "bold"), padx=18, pady=10).pack()
            t.update_idletasks()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            t.geometry(f"+{(sw - t.winfo_width()) // 2}+{sh - t.winfo_height() - 90}")
            t.after(ms, t.destroy)
        except Exception:
            pass

    def _finish_single(self, crop):
        self.busy = False
        if crop is None:
            print("Abgebrochen.", flush=True)
            return
        path = self._save(crop)
        ok = image_to_clipboard(crop)
        print(f"Gespeichert: {path}  ({crop.width}x{crop.height})"
              f"{'  + Zwischenablage' if ok else ''}", flush=True)
        self._flash("✔ Screenshot gespeichert"
                    + ("  +  Zwischenablage" if ok else ""))

    def _start_multi(self):
        self.busy = True
        self.multi_active = True
        vx, vy, vw, vh = virtual_screen()
        full = grab_virtual(self._sct, vx, vy, vw, vh)
        self.multi_overlay = MultiSnipOverlay(self.root, full, vx, vy, vw, vh,
                                              self._multi_finished)
        print("Sammel-Modus: Ausschnitte aufziehen, Zurueck-Taste = fertig.",
              flush=True)

    def _multi_finished(self, crops):
        self.multi_active = False
        self.multi_overlay = None
        self.busy = False
        if not crops:
            print("Sammlung abgebrochen.", flush=True)
            return
        combined = crops[0] if len(crops) == 1 else combine_vertical(crops)
        path = self._save(combined, suffix="_kombiniert")
        ok = image_to_clipboard(combined)
        print(f"Sammlung ({len(crops)}) -> {path}  "
              f"({combined.width}x{combined.height})"
              f"{'  + Zwischenablage' if ok else ''}", flush=True)
        self._flash(f"✔ {len(crops)} Ausschnitt(e) kombiniert"
                    + ("  +  Zwischenablage" if ok else ""))

    # --- Tray-Icon ---------------------------------------------------------
    def _build_icon(self):
        menu = Menu(
            MenuItem("Aktiv", self._toggle,
                     checked=lambda item: self.enabled),
            Menu.SEPARATOR,
            MenuItem("Screenshot-Ordner öffnen", self._open_folder),
            MenuItem("Beenden", self._quit),
        )
        self.icon = pystray.Icon("MausShot", make_icon(True),
                                 "MausShot - aktiv", menu)

    def _toggle(self, icon, item):
        self.enabled = not self.enabled
        if self.trig is not None:
            self.trig.enabled = self.enabled
        icon.icon = make_icon(self.enabled)
        icon.title = "MausShot - aktiv" if self.enabled else "MausShot - pausiert"
        print("Aktiv." if self.enabled else "Pausiert.", flush=True)

    def _open_folder(self, icon, item):
        try:
            os.startfile(str(SAVE_DIR))
        except Exception:
            pass

    def _quit(self, icon, item):
        self.q.put("__quit__")  # Beenden auf dem Hauptthread abwickeln

    # --- Start -------------------------------------------------------------
    def run(self):
        mapping = {}
        if _code(SINGLE_BUTTON):
            mapping[_code(SINGLE_BUTTON)] = "single"
        if _code(BATCH_BUTTON):
            mapping[_code(BATCH_BUTTON)] = "batch"
        trig = GestureTrigger(self.on_long, mapping, LONG_PRESS_MS)
        self.trig = trig
        trig.start()

        self._build_icon()
        threading.Thread(target=self.icon.run, daemon=True).start()

        print("=" * 62)
        print(" MausShot laeuft.")
        if SINGLE_BUTTON:
            print(f"  {SINGLE_BUTTON.upper()} halten >= {LONG_PRESS_MS} ms"
                  "  -> Einzel-Screenshot (Zwischenablage + Datei)")
        if BATCH_BUTTON:
            print(f"  {BATCH_BUTTON.upper()} halten >= {LONG_PRESS_MS} ms"
                  "  -> Sammeln (mehrere Ausschnitte), erneut halten = fertig")
        print("  Kurzer Tipp = normale Navigation.")
        print(f"  Speicherort: {SAVE_DIR}")
        print("  Tray-Icon unten rechts: Rechtsklick -> Aktiv/Pausiert/Beenden")
        print("=" * 62, flush=True)

        if "--test" in sys.argv:
            self.root.after(1000, lambda: self.on_long("single"))
        self.root.after(40, self._poll)
        try:
            self.root.mainloop()
        finally:
            trig.stop()


def _single_instance():
    """True, wenn dies die erste Instanz ist; False, wenn schon eine laeuft."""
    kernel32.CreateMutexW(None, False, "MausShot_SingleInstance_Mutex")
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


if __name__ == "__main__":
    if not _single_instance():
        print("MausShot laeuft bereits.", flush=True)
        sys.exit(0)
    try:
        MausShot().run()
    except Exception:
        log = Path(__file__).with_name("mausshot_error.log")
        with open(log, "a", encoding="utf-8") as f:
            f.write(datetime.now().isoformat() + "\n")
            f.write(traceback.format_exc() + "\n")
        raise
