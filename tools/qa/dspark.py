"""dspark.py - keep the DuckStation window off the desktop forever.

The user rules (2026-12-19) that DS must never sit on top of their windows.
dslaunch parks once at readiness, but anything DS does later (a dialog, a
state load, Qt raising itself) can bring the window back; this watcher re-parks
it without ever activating it, so parking never steals focus or Z-order.

    python3 -X utf8 tools/qa/dspark.py            # watch until Ctrl-C / kill
"""
from __future__ import annotations

import ctypes
import time

import dsinput

user32 = ctypes.windll.user32
POLL_SECONDS = 0.7
OFFSCREEN_LIMIT = -16000  # anything left of this is parked


def rect_left(hwnd: int) -> int:
    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
    rect = RECT()
    user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(rect))
    return rect.left


def main() -> int:
    hwnd = None
    while True:
        if hwnd is None or not user32.IsWindow(ctypes.c_void_p(hwnd)):
            hwnd = dsinput.find_hwnd()
            if hwnd is None:
                time.sleep(POLL_SECONDS)
                continue
        if rect_left(hwnd) > OFFSCREEN_LIMIT:
            dsinput.offscreen(hwnd, activate=False)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    raise SystemExit(main())