"""dsmenu.py - drive the FF7 title menu to a New Game launch, verified by screenshot.

Injected pad keys drop intermittently (Qt dispatches key events only to the active
window, and activation lapses), so every critical press is followed by a dsscreen
probe and retried: tap W until the hand reads 'new', then circle, then confirm the
save-slot screen did NOT appear. The slot screen has no working cancel (start,
cross and circle all ignore it - measured 2026-12-18), so a slot landing means the
session must be restarted rather than unwound.

    python tools/qa/dsmenu.py            # drive; prints one word: new|slot|lost
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsinput
import dsscreen

SHOT_DIR = dsscreen.SHOT_DIR


def _fg():
    dsinput.foreground(dsinput.find_hwnd())
    time.sleep(0.15)


def _tap(vk, settle=1.2):
    _fg()
    dsinput.press(vk, hold_ms=80)
    time.sleep(settle)


def _shot():
    before = dsscreen.newest_shot()
    _fg()
    dsinput.press(dsinput.VK["F10"], hold_ms=80)
    time.sleep(1.0)
    after = dsscreen.newest_shot()
    return after if after != before else before


def drive(attempts=4):
    for _ in range(attempts):
        _tap(dsinput.VK["W"])
        if dsscreen.hand(_shot()) == "new":
            break
    else:
        return "lost"
    _tap(dsinput.VK["L"], settle=5.0)
    if dsscreen.scene(_shot()) == "slot":
        return "slot"
    return "new"


def main():
    print(drive())


if __name__ == "__main__":
    main()