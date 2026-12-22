"""dsinput.py - keyboard/mouse injection for DuckStation autonomous QA.

DuckStation's Qt loop consumes queued WM_KEYDOWN/WM_KEYUP but ignores desktop-level
injection: SendInput keys never reach it (verified 2026-12-17 - a Notepad control test
accepted the same SendInput burst), while PostMessageW of the same keys does. Keys are
therefore posted straight to the window (no focus needed); mouse stays on SendInput
absolute clicks, which DuckStation accepts.

One config gate above all of this: with `[InputSources] RawInput = true` in settings.ini,
DuckStation reads the keyboard via Windows raw input, which never sees posted or injected
keys at all - only Qt hotkeys fire, so taps look dead while the emulator runs. Set
RawInput = false so the Qt key path feeds the pad (verified 2026-12-17; docs/skill-gotchas.md).

    python dsinput.py fg
    python dsinput.py press RETURN 3 150     # vk name, count, hold ms
    python dsinput.py hold RETURN 3000       # one press held for ms
    python dsinput.py tap UP 100             # single press, hold ms
    python dsinput.py click 832 333          # screen-coordinate left click
    python dsinput.py min                    # minimize the window (keys still land)
"""
import ctypes
import sys
import time

user32 = ctypes.windll.user32

VK = {
    "ENTER": 0x0D, "RETURN": 0x0D, "SPACE": 0x20, "ESC": 0x1B, "BACK": 0x08, "TAB": 0x09,
    "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25, "RIGHT": 0x27,
    "F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73, "F5": 0x74, "F6": 0x75,
    "F7": 0x76, "F8": 0x77, "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
}
for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    VK[c] = ord(c)
for d in range(10):
    VK[str(d)] = 0x30 + d


def _pid_of(hwnd):
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
    return pid.value


def find_hwnd(name="duckstation"):
    """The top-level window of the duckstation process (title is the game name)."""
    import subprocess
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                         check=False).stdout
    pids = {int(line.split(",")[1].strip('"')) for line in out.splitlines()
            if line.startswith('"') and name in line.lower()}
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, _):
        if _pid_of(hwnd) in pids and user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
            found.append(hwnd)
        return True

    user32.EnumWindows(cb, None)
    if not found:
        raise SystemExit("duckstation window not found")
    # Z-order first entry can be a secondary dialog (updater); pad taps posted to
    # it are silently lost, so prefer the window whose title names the disc.
    for hwnd in found:
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(ctypes.c_void_p(hwnd), buf, 256)
        if "Final Fantasy" in buf.value:
            return hwnd
    return found[0]


def foreground(hwnd) -> bool:
    """Raise *hwnd* and return whether it actually became foreground.

    The pad is read via RawInput, which follows the focused window, so taps only
    land on the focused one. Windows refuses a foreground steal from a background
    process (QA jobs run backgrounded); the AttachThreadInput dance is the
    standard workaround and succeeds from any thread that can see the desktop.
    """
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    if user32.GetForegroundWindow() == ctypes.c_void_p(hwnd).value:
        return True
    fg = user32.GetForegroundWindow()
    tid_fg = user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), None)
    tid_me = ctypes.windll.kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_me, tid_fg, True)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_me, tid_fg, False)
    return user32.GetForegroundWindow() == ctypes.c_void_p(hwnd).value


def offscreen(hwnd, activate: bool = True):
    """Park the window at -32000,-32000 so the desktop never shows it.

    A minimized window takes Qt hotkeys (F10) but NOT pad keys (verified
    2026-12-17), so parking must keep the window restored. `activate` makes it
    foreground as well: Qt dispatches key events only to the active window, so
    pad-tap callers need it; the resident parker passes False so parking never
    raises DS on top of the user's windows (user ruling 2026-12-19).

    Trap (2026-12-19): the SWP mask must NOT include SWP_NOMOVE (0x2) - with it
    the x/y are ignored and the "parked" window stays on the desktop.
    """
    user32.ShowWindow(ctypes.c_void_p(hwnd), 5)  # SW_RESTORE
    user32.SetWindowPos(ctypes.c_void_p(hwnd), 0, -32000, -32000, 0, 0,
                        0x0001 | 0x0004 | 0x0010)  # NOSIZE|NOZORDER|NOACTIVATE
    if activate:
        foreground(hwnd)  # includes the AttachThreadInput steal for background callers
        time.sleep(0.15)
        return user32.GetForegroundWindow() == hwnd
    return True


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.c_ulonglong)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_ulonglong)]


class INPUT(ctypes.Structure):
    # The OS validates cbSize against its own sizeof(INPUT) (40 on x64): the union
    # must carry the largest variant (mouse), not just the keyboard one.
    class _Union(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    _fields_ = [("type", ctypes.c_ulong), ("union", _Union)]
    _anonymous_ = ("union",)


_HWND = None


def _hwnd():
    """The main window handle, cached only once it names the disc.

    Caching the first handle found is fatal when that handle is a
    secondary dialog (the updater appears Z-order first at launch):
    every post goes to a window that never forwards keys, and the
    session reads pad-dead for its whole life. Re-find until the
    disc-titled window shows up, then cache that one.
    """
    global _HWND
    if _HWND is not None and user32.IsWindow(ctypes.c_void_p(_HWND)):
        return _HWND
    hwnd = find_hwnd()
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(ctypes.c_void_p(hwnd), buf, 256)
    if "Final Fantasy" in buf.value:
        _HWND = hwnd
    return hwnd


def _send(vk, down):
    # Qt key events carry the scan code in lParam bits 16-23; bit 30 marks a repeat.
    scan = user32.MapVirtualKeyW(vk, 0)
    lparam = 1 | (scan << 16) | (0 if down else 0xC0000000)
    msg = 0x0100 if down else 0x0101
    if user32.PostMessageW(ctypes.c_void_p(_hwnd()), msg, vk, lparam) == 0:
        raise SystemExit(f"PostMessage failed err={ctypes.get_last_error()}")


def click(x, y):
    sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    for flags in (0x0001 | 0x0002, 0x0001 | 0x0004):
        inp = INPUT(type=0, mi=MOUSEINPUT(dx=int((x + 0.5) * 65536 / sw),
                                          dy=int((y + 0.5) * 65536 / sh), dwFlags=flags))
        if user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp)) != 1:
            raise SystemExit(f"SendInput click failed err={ctypes.get_last_error()}")
        time.sleep(0.12)


def press(vk, hold_ms=60):
    _send(vk, True)
    time.sleep(hold_ms / 1000.0)
    _send(vk, False)


def hold(vk, ms):
    _send(vk, True)
    time.sleep(ms / 1000.0)
    _send(vk, False)


def main(argv):
    mode = argv[1]
    if mode == "fg":
        hwnd = find_hwnd()
        if not foreground(hwnd):
            raise SystemExit("could not raise the window")
        return
    if mode == "click":
        click(float(argv[2]), float(argv[3]))
        return
    if mode == "off":
        # park off-screen but keep focus: RawInput keyboard events follow the
        # focused window, so the pad needs focus while the desktop stays clean
        hwnd = find_hwnd()
        if not user32.SetWindowPos(ctypes.c_void_p(hwnd), None, -32000, -32000, 0, 0,
                                   0x01 | 0x04 | 0x40):
            raise SystemExit("SetWindowPos failed")
        return
    if mode == "min":
        # minimize keeps the window alive for PostMessage keys while taking it
        # off the desktop; PauseOnFocusLoss=false keeps emulation running
        hwnd = find_hwnd()
        user32.PostMessageW(ctypes.c_void_p(hwnd), 0x0112, 0xF027, 0)
        return
    vk = VK[argv[2].upper()]
    if mode == "press":
        for _ in range(int(argv[3])):
            press(vk, int(argv[4]) if len(argv) > 4 else 60)
            time.sleep(0.12)
    elif mode == "hold":
        hold(vk, int(argv[3]))
    elif mode == "tap":
        press(vk, int(argv[3]) if len(argv) > 3 else 60)
    else:
        raise SystemExit(f"bad mode {mode}")


if __name__ == "__main__":
    main(sys.argv)