"""
MausShot - Phase 1b: HID-/Raw-Input-Erkennung

Liest die rohen Eingabe-Reports aller Maeuse/Tastaturen/HID-Geraete ueber die
Windows Raw-Input-API. Damit sehen wir auch Tasten, die Windows NICHT als
Standard-Event (Maustaste/Tastendruck) durchreicht - z.B. eine ungebundene
Daumentaste, die "scheinbar nichts macht".

Bedienung:
  1. Skript starten.
  2. Mittlere Daumentaste mehrmals druecken.
  3. Schauen, welche HID-Zeile dabei jedes Mal auftaucht (gleiche VID/PID,
     gleiches Byte-Muster). Reine Mausbewegung wird ausgeblendet.
  4. Beenden mit ESC (oder das Tool von aussen stoppen).

Die wichtige Info pro Tastendruck: das Geraet (VID/PID) + welches Byte/Bit im
Report sich aendert. Damit kann Phase 2 genau auf diese Taste reagieren.
"""

import ctypes
import sys
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# --- Typen -----------------------------------------------------------------
LRESULT = ctypes.c_ssize_t
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t
ULONG = wintypes.ULONG
USHORT = wintypes.USHORT
DWORD = wintypes.DWORD
LONG = wintypes.LONG
BYTE = ctypes.c_ubyte
UINT = wintypes.UINT
BOOL = wintypes.BOOL
HWND = wintypes.HWND
HANDLE = wintypes.HANDLE

# --- Konstanten ------------------------------------------------------------
WM_INPUT = 0x00FF
WM_DESTROY = 0x0002
RID_INPUT = 0x10000003
RIDI_DEVICEINFO = 0x2000000B
RIDI_DEVICENAME = 0x20000007
RIDEV_INPUTSINK = 0x00000100
RIM_TYPEMOUSE = 0
RIM_TYPEKEYBOARD = 1
RIM_TYPEHID = 2
HWND_MESSAGE = HWND(-3)
VK_ESCAPE = 0x1B


# --- Strukturen ------------------------------------------------------------
class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        ("usUsagePage", USHORT),
        ("usUsage", USHORT),
        ("dwFlags", DWORD),
        ("hwndTarget", HWND),
    ]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("dwType", DWORD),
        ("dwSize", DWORD),
        ("hDevice", HANDLE),
        ("wParam", WPARAM),
    ]


class _RM_BUTTONS(ctypes.Structure):
    _fields_ = [("usButtonFlags", USHORT), ("usButtonData", USHORT)]


class _RM_U(ctypes.Union):
    _anonymous_ = ("s",)
    _fields_ = [("ulButtons", ULONG), ("s", _RM_BUTTONS)]


class RAWMOUSE(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [
        ("usFlags", USHORT),
        ("u", _RM_U),
        ("ulRawButtons", ULONG),
        ("lLastX", LONG),
        ("lLastY", LONG),
        ("ulExtraInformation", ULONG),
    ]


class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [
        ("MakeCode", USHORT),
        ("Flags", USHORT),
        ("Reserved", USHORT),
        ("VKey", USHORT),
        ("Message", UINT),
        ("ExtraInformation", ULONG),
    ]


class RAWHID(ctypes.Structure):
    _fields_ = [
        ("dwSizeHid", DWORD),
        ("dwCount", DWORD),
        ("bRawData", BYTE * 1),
    ]


class _RI_U(ctypes.Union):
    _fields_ = [("mouse", RAWMOUSE), ("keyboard", RAWKEYBOARD), ("hid", RAWHID)]


class RAWINPUT(ctypes.Structure):
    _fields_ = [("header", RAWINPUTHEADER), ("data", _RI_U)]


class RAWINPUTDEVICELIST(ctypes.Structure):
    _fields_ = [("hDevice", HANDLE), ("dwType", DWORD)]


class RID_DEVICE_INFO_HID(ctypes.Structure):
    _fields_ = [
        ("dwVendorId", DWORD),
        ("dwProductId", DWORD),
        ("dwVersionNumber", DWORD),
        ("usUsagePage", USHORT),
        ("usUsage", USHORT),
    ]


class RID_DEVICE_INFO_MOUSE(ctypes.Structure):
    _fields_ = [
        ("dwId", DWORD),
        ("dwNumberOfButtons", DWORD),
        ("dwSampleRate", DWORD),
        ("fHasHorizontalWheel", BOOL),
    ]


class RID_DEVICE_INFO_KEYBOARD(ctypes.Structure):
    _fields_ = [
        ("dwType", DWORD),
        ("dwSubType", DWORD),
        ("dwKeyboardMode", DWORD),
        ("dwNumberOfFunctionKeys", DWORD),
        ("dwNumberOfIndicators", DWORD),
        ("dwNumberOfKeysTotal", DWORD),
    ]


class _RID_U(ctypes.Union):
    _fields_ = [
        ("mouse", RID_DEVICE_INFO_MOUSE),
        ("keyboard", RID_DEVICE_INFO_KEYBOARD),
        ("hid", RID_DEVICE_INFO_HID),
    ]


class RID_DEVICE_INFO(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("cbSize", DWORD), ("dwType", DWORD), ("u", _RID_U)]


WNDPROC = ctypes.WINFUNCTYPE(LRESULT, HWND, UINT, WPARAM, LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [
        ("style", UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


# --- Funktions-Prototypen --------------------------------------------------
user32.GetRawInputData.restype = UINT
user32.GetRawInputData.argtypes = [
    HANDLE, UINT, ctypes.c_void_p, ctypes.POINTER(UINT), UINT,
]
user32.GetRawInputDeviceList.restype = UINT
user32.GetRawInputDeviceList.argtypes = [
    ctypes.c_void_p, ctypes.POINTER(UINT), UINT,
]
user32.GetRawInputDeviceInfoW.restype = UINT
user32.GetRawInputDeviceInfoW.argtypes = [
    HANDLE, UINT, ctypes.c_void_p, ctypes.POINTER(UINT),
]
user32.RegisterRawInputDevices.restype = BOOL
user32.RegisterRawInputDevices.argtypes = [ctypes.c_void_p, UINT, UINT]
user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [HWND, UINT, WPARAM, LPARAM]
user32.RegisterClassW.restype = wintypes.ATOM
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
user32.CreateWindowExW.restype = HWND
user32.CreateWindowExW.argtypes = [
    DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p,
]
user32.GetMessageW.restype = BOOL
user32.GetMessageW.argtypes = [
    ctypes.POINTER(wintypes.MSG), HWND, UINT, UINT,
]
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.PostQuitMessage.argtypes = [ctypes.c_int]

_device_cache = {}


def device_label(hdevice):
    """Liefert eine lesbare Geraete-Bezeichnung (VID/PID + Typ) fuer ein Handle."""
    key = int(hdevice) if hdevice else 0
    if key in _device_cache:
        return _device_cache[key]
    info = RID_DEVICE_INFO()
    info.cbSize = ctypes.sizeof(RID_DEVICE_INFO)
    size = UINT(ctypes.sizeof(RID_DEVICE_INFO))
    res = user32.GetRawInputDeviceInfoW(
        hdevice, RIDI_DEVICEINFO, ctypes.byref(info), ctypes.byref(size)
    )
    label = f"Handle 0x{key:X}"
    if res != UINT(-1).value and res != 0:
        if info.dwType == RIM_TYPEHID:
            h = info.hid
            label = (f"HID  VID={h.dwVendorId:04X} PID={h.dwProductId:04X} "
                     f"UsagePage={h.usUsagePage:#06x} Usage={h.usUsage:#06x}")
        elif info.dwType == RIM_TYPEMOUSE:
            label = f"MAUS (Geraet, {info.mouse.dwNumberOfButtons} Tasten)"
        elif info.dwType == RIM_TYPEKEYBOARD:
            label = "TASTATUR (Geraet)"
    _device_cache[key] = label
    return label


_last_hid = {}


def handle_raw_input(hraw):
    size = UINT(0)
    user32.GetRawInputData(hraw, RID_INPUT, None, ctypes.byref(size),
                           ctypes.sizeof(RAWINPUTHEADER))
    if size.value == 0:
        return
    buf = (BYTE * size.value)()
    got = user32.GetRawInputData(hraw, RID_INPUT, buf, ctypes.byref(size),
                                 ctypes.sizeof(RAWINPUTHEADER))
    if got == UINT(-1).value:
        return
    ri = ctypes.cast(buf, ctypes.POINTER(RAWINPUT)).contents
    dtype = ri.header.dwType
    hdev = ri.header.hDevice

    if dtype == RIM_TYPEMOUSE:
        flags = ri.data.mouse.usButtonFlags
        raw = ri.data.mouse.ulRawButtons
        # Reine Bewegung (keine Tasten) ausblenden
        if flags == 0 and raw == 0:
            return
        print(f"  MAUS-Tasten  {device_label(hdev)}  "
              f"usButtonFlags=0x{flags:04X}  ulRawButtons=0x{raw:08X}",
              flush=True)

    elif dtype == RIM_TYPEKEYBOARD:
        kb = ri.data.keyboard
        print(f"  TASTATUR     {device_label(hdev)}  "
              f"VKey=0x{kb.VKey:02X}  MakeCode=0x{kb.MakeCode:02X}  "
              f"Flags=0x{kb.Flags:02X}", flush=True)
        if kb.VKey == VK_ESCAPE:
            user32.PostQuitMessage(0)

    elif dtype == RIM_TYPEHID:
        hid = ri.data.hid
        off = RAWINPUT.data.offset + RAWHID.bRawData.offset
        total = hid.dwSizeHid * hid.dwCount
        data = bytes(buf[off:off + total])
        hexstr = " ".join(f"{b:02X}" for b in data)
        # Geaenderte Bytes gegenueber dem letzten Report dieses Geraets markieren
        key = int(hdev)
        prev = _last_hid.get(key)
        marker = ""
        if prev and len(prev) == len(data):
            changed = [i for i in range(len(data)) if prev[i] != data[i]]
            if changed:
                marker = "   geaendert@Byte " + ",".join(str(i) for i in changed)
        _last_hid[key] = data
        print(f"  HID-Report   {device_label(hdev)}  "
              f"[{hexstr}]{marker}", flush=True)


_error_shown = [False]


def _py_wnd_proc(hwnd, msg, wparam, lparam):
    if msg == WM_INPUT:
        try:
            handle_raw_input(lparam)
        except Exception as exc:  # nur einmal melden, nicht fluten
            if not _error_shown[0]:
                _error_shown[0] = True
                print(f"  [Fehler im Handler, unterdruecke weitere: {exc!r}]",
                      flush=True)
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
    if msg == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


_wnd_proc = WNDPROC(_py_wnd_proc)  # global halten, sonst GC


def collect_usages():
    """Alle aktiven Geraete-Usages einsammeln, damit wir wirklich jedes
    Geraet (auch Vendor-Collections) abonnieren."""
    num = UINT(0)
    user32.GetRawInputDeviceList(None, ctypes.byref(num),
                                 ctypes.sizeof(RAWINPUTDEVICELIST))
    pairs = set()
    if num.value:
        arr = (RAWINPUTDEVICELIST * num.value)()
        n = user32.GetRawInputDeviceList(arr, ctypes.byref(num),
                                         ctypes.sizeof(RAWINPUTDEVICELIST))
        if n != UINT(-1).value:
            for i in range(n):
                d = arr[i]
                info = RID_DEVICE_INFO()
                info.cbSize = ctypes.sizeof(RID_DEVICE_INFO)
                sz = UINT(ctypes.sizeof(RID_DEVICE_INFO))
                r = user32.GetRawInputDeviceInfoW(
                    d.hDevice, RIDI_DEVICEINFO, ctypes.byref(info),
                    ctypes.byref(sz))
                if r == UINT(-1).value or r == 0:
                    continue
                if info.dwType == RIM_TYPEMOUSE:
                    pairs.add((0x01, 0x02))
                elif info.dwType == RIM_TYPEKEYBOARD:
                    pairs.add((0x01, 0x06))
                elif info.dwType == RIM_TYPEHID:
                    pairs.add((info.hid.usUsagePage, info.hid.usUsage))
    # Sinnvolle Standard-Seiten ergaenzen
    pairs.update({(0x01, 0x02), (0x01, 0x06), (0x01, 0x80), (0x0C, 0x01)})
    # Nur gueltige Paare (Page>=1, Usage>=1) - sonst Fehler 87
    pairs = {(p, u) for (p, u) in pairs if p >= 1 and u >= 1}
    return sorted(pairs)


def register_pairs(hwnd, pairs):
    """Registriert eine Liste von (UsagePage, Usage)-Paaren. Gibt True bei Erfolg."""
    if not pairs:
        return False
    devs = (RAWINPUTDEVICE * len(pairs))()
    for i, (page, usage) in enumerate(pairs):
        devs[i].usUsagePage = page
        devs[i].usUsage = usage
        devs[i].dwFlags = RIDEV_INPUTSINK
        devs[i].hwndTarget = hwnd
    return bool(user32.RegisterRawInputDevices(
        devs, len(pairs), ctypes.sizeof(RAWINPUTDEVICE)))


def list_devices():
    """Gibt alle erkannten Eingabegeraete mit VID/PID aus (zur Orientierung)."""
    num = UINT(0)
    user32.GetRawInputDeviceList(None, ctypes.byref(num),
                                 ctypes.sizeof(RAWINPUTDEVICELIST))
    if not num.value:
        return
    arr = (RAWINPUTDEVICELIST * num.value)()
    n = user32.GetRawInputDeviceList(arr, ctypes.byref(num),
                                     ctypes.sizeof(RAWINPUTDEVICELIST))
    if n == UINT(-1).value:
        return
    print(" Erkannte Geraete:")
    for i in range(n):
        print("   -", device_label(arr[i].hDevice), flush=True)


def main():
    print("=" * 72)
    print(" MausShot - HID / Raw-Input-Erkennung")
    print("=" * 72)
    hinst = kernel32.GetModuleHandleW(None)
    cls = WNDCLASS()
    cls.lpfnWndProc = _wnd_proc
    cls.hInstance = hinst
    cls.lpszClassName = "MausShotRawInput"
    if not user32.RegisterClassW(ctypes.byref(cls)):
        print("RegisterClassW fehlgeschlagen:", ctypes.get_last_error())
        return 1
    hwnd = user32.CreateWindowExW(0, "MausShotRawInput", "MausShot", 0,
                                  0, 0, 0, 0, HWND_MESSAGE, None, hinst, None)
    if not hwnd:
        print("CreateWindowExW fehlgeschlagen:", ctypes.get_last_error())
        return 1

    list_devices()

    usages = collect_usages()
    registered = []
    if register_pairs(hwnd, usages):
        registered = usages
    else:
        # Eine Seite ist ungueltig -> einzeln registrieren, schlechte ueberspringen
        for pair in usages:
            if register_pairs(hwnd, [pair]):
                registered.append(pair)
    if not registered:
        print("RegisterRawInputDevices fehlgeschlagen:",
              ctypes.get_last_error())
        return 1

    print(f" Abonnierte Usage-Seiten: {registered}")
    print("-" * 72)
    print(" Druecke jetzt die MITTLERE Daumentaste mehrmals.")
    print(" Reine Mausbewegung wird ausgeblendet; Tasten/HID-Reports erscheinen.")
    print(" Beenden: ESC")
    print("-" * 72)

    msg = wintypes.MSG()
    while True:
        ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if ret == 0 or ret == -1:
            break
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
