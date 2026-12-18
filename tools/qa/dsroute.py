"""dsroute.py - wall-clock route driver for DuckStation autonomous QA.

Same `<frames> <key>` route format as the PCSX-Redux pad scripts (see
tools/routes/*.txt), but timed in wall-clock milliseconds instead of emulator
frames: DuckStation runs at ~59.82 VPS, so a frame is ~16.72 ms and a route
plays back at whatever speed the host keeps up with (input is injected by
PostMessage, which DuckStation's Qt loop consumes even while minimized -
see dsinput.py). Keys are DuckStation keyboard bindings, not emulator pad
names: up/down/left/right are W/S/A/D, circle/cross/square/triangle are
L/X/Z/C, start is RETURN.

    python dsroute.py tools/routes/ds1-opening-battle.txt            # play a route
    python dsroute.py route.txt --minimize                           # window minimized
    python dsroute.py route.txt --shots work/qa_dir --shot-every 20  # F10 checkpoints
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsinput

FRAME_MS = 1000.0 / 59.82  # DuckStation VPS as reported by PerfMon
CHUNK_S = 5.0  # waits are chunked so --shot-every checkpoints stay on schedule

PAD_KEYS = {
    "up": "W", "down": "S", "left": "A", "right": "D",
    "circle": "L", "cross": "K", "square": "Z", "triangle": "C",
    "l1": "Q", "r1": "E", "l2": "1", "r2": "3", "select": "BACK", "start": "RETURN",
}


def vk_of(token):
    low = token.lower()
    if low in PAD_KEYS:
        return dsinput.VK[PAD_KEYS[low]]
    if token in dsinput.VK:
        return dsinput.VK[token]
    for name, value in dsinput.VK.items():
        if name.lower() == low:
            return value
    raise SystemExit(f"unknown route key {token!r}")


def parse(path):
    steps = []
    with open(path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) != 2:
                raise SystemExit(f"{path}:{lineno}: expected '<frames> <key>', got {line!r}")
            frames, key = parts
            steps.append((float(frames), None if key == "-" else vk_of(key)))
    return steps


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("route")
    ap.add_argument("--minimize", action="store_true",
                    help="minimize the window; pad keys do NOT land minimized (Qt hotkeys do), "
                        "so prefer --offscreen")
    ap.add_argument("--offscreen", action="store_true",
                    help="move the window off-screen and keep it foreground: pad keys land, "
                        "the user never sees it")
    ap.add_argument("--shots", help="directory for F10 checkpoint screenshots")
    ap.add_argument("--shot-every", type=float, default=20.0, help="seconds between checkpoints")
    ap.add_argument("--dry-run", action="store_true", help="print the schedule, send nothing")
    a = ap.parse_args(argv[1:])
    steps = parse(a.route)

    if a.dry_run:
        t = 0.0
        for frames, vk in steps:
            t += frames * FRAME_MS / 1000.0
            print(f"{t:8.1f}s  {'wait' if vk is None else dsinput_name(vk)}")
        return
    hwnd = dsinput.find_hwnd()
    if a.minimize:
        dsinput_user32_minimize(hwnd)
    if a.offscreen:
        dsinput_user32_offscreen(hwnd)
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    next_shot = time.monotonic() + a.shot_every
    for frames, vk in steps:
        if vk is not None and not a.minimize:
            # Qt dispatches key events only to the ACTIVE window: if DS lost activation
            # the tap vanishes while F10 hotkeys still fire. Re-assert before every press.
            dsinput.foreground(hwnd)
        ms = frames * FRAME_MS / 1000.0
        if vk is None:
            end = time.monotonic() + ms
            while True:
                left = end - time.monotonic()
                if left <= 0:
                    break
                time.sleep(min(left, CHUNK_S))
                if a.shots and time.monotonic() >= next_shot:
                    dsinput.press(dsinput.VK["F10"], hold_ms=60)
                    next_shot = time.monotonic() + a.shot_every
        else:
            dsinput.press(vk, hold_ms=max(ms * 1000.0, 60.0))
        now = time.monotonic()
        if a.shots and now >= next_shot:
            dsinput.press(dsinput.VK["F10"], hold_ms=60)
            next_shot = now + a.shot_every
    print(f"route done: {sum(f for f, _ in steps) * FRAME_MS / 1000.0:.0f}s of game time")


def dsinput_name(vk):
    for name, value in dsinput.VK.items():
        if value == vk:
            return name
    return str(vk)


def dsinput_user32_minimize(hwnd):
    import ctypes
    ctypes.windll.user32.ShowWindow(ctypes.c_void_p(hwnd), 6)


def dsinput_user32_offscreen(hwnd):
    dsinput.offscreen(hwnd)


if __name__ == "__main__":
    main(sys.argv)