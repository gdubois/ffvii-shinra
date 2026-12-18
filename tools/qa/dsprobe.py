"""dsprobe.py - step-verified input liveness probe for a DuckStation session.

The 2026-12-18 session lost pad input mid-run (menu hand frozen, hotkeys still
alive) and the cause was never pinned: PostMessage lands in the window queue
regardless of focus, the window was parked offscreen, not minimized. This tool
walks the first input-bearing moments of a boot (credits skip, menu cursor,
New Game launch) and VERIFIES each tap landed before moving on, so a dead pad
path is caught at the step that died instead of minutes later.

    python tools/qa/dsprobe.py --out work/ds_probe
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsinput
import dsscreen

SHOT_DIR = Path(dsscreen.SHOT_DIR)
PAD_START = "RETURN"
PAD_UP = "W"
PAD_CIRCLE = "L"


def shot(tag: Path):
    dsinput.press(dsinput.VK["F10"], 80)
    time.sleep(1.0)
    newest = max(SHOT_DIR.glob("*.png"), key=lambda p: p.stat().st_mtime)
    dst = tag.with_suffix(".png")
    dst.write_bytes(newest.read_bytes())
    return dst


def hand(tag: Path):
    return dsscreen.hand(shot(tag))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("work/ds_probe"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    h = dsinput.find_hwnd()
    print("offscreen ok:", dsinput.offscreen(h))
    # credits: Start skips the roll once it has started; probe the hand as the
    # menu-arrival signal (the only visible one).
    for i in range(20):
        dsinput.press(dsinput.VK[PAD_START], 80)
        time.sleep(1.5)
        if hand(a.out / f"credits_{i}") is not None:
            print(f"menu after {i + 1} starts")
            break
    else:
        print("menu never came up")
        return 1
    # cursor: up must move the hand from Continue to New Game
    for i in range(5):
        dsinput.press(dsinput.VK[PAD_UP], 80)
        time.sleep(0.8)
        if hand(a.out / f"up_{i}") == "new":
            print(f"cursor moved after {i + 1} ups")
            break
    else:
        print("cursor never moved")
        return 1
    # launch: circle on New Game leaves the menu for the opening movie
    for i in range(5):
        dsinput.press(dsinput.VK[PAD_CIRCLE], 80)
        time.sleep(1.5)
        if hand(a.out / f"launch_{i}") is None:
            print(f"menu left after {i + 1} circles")
            return 0
    print("menu never left")
    return 1


if __name__ == "__main__":
    main()