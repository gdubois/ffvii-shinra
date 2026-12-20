"""dsscreen.py - read DuckStation screenshots back as game state.

DuckStation saves F10 screenshots next to the executable; the QA fork is
portable, so that is tools/duckstation-mcp/screenshots (measured 2026-12-19:
the Documents folder only holds pre-fork shots and goes stale silently).
The PNG is the whole window (black margins around the game frame, and the
frame moves with the window), so every probe first locates the game frame -
the bounding box of non-black content - and then measures inside it with
frame-relative crops.

    python dsscreen.py hand     # title menu: which entry the hand points at
    python dsscreen.py scene    # coarse scene class (menu/slot/dark/other)

A drive loop uses these to verify a tap landed instead of trusting it: injected keys
drop intermittently (the window has to be active for Qt to dispatch them), so every
critical press is followed by a probe and retried when the state did not move.
"""
import os
import sys

from PIL import Image

SHOT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "duckstation-mcp",
    "screenshots",
)

# Title menu, frame-relative: the hand sprite sits left of its entry's label.
# Bands are (x0, y0, x1, y1) as fractions of the game frame; measured on the
# 1223x880 interior of a 1243x946 window shot of 2026-12-17 (hand sprite beside
# the Continue label at x .36-.40, y .49-.53; the New Game row is one band up).
MENU_HAND = {"new": (0.34, 0.42, 0.41, 0.49), "continue": (0.34, 0.48, 0.41, 0.55)}
SLOT_PANEL = (0.15, 0.25, 0.85, 0.45)  # frame-relative band across the slot panels
# Battle command menu, gauge full (a LIMIT row present): the hand sprite left of
# each row. Bands measured on the 2026-12-18 shots ...-03-17-19/-57: hand
# clusters at .752-.788 (Limit) and .808-.844 (Magic), row pitch .056. Only
# meaningful with the LIMIT row showing; without it the rows are Attack/Magic/Item.
BATTLE_HAND = {
    "limit": (0.17, 0.745, 0.24, 0.795),
    "magic": (0.17, 0.80, 0.24, 0.85),
    "item": (0.17, 0.855, 0.24, 0.905),
}
SWORD_BAND = (0.50, 0.55, 0.75, 0.85)  # blade region, frame-relative; measured
# 2026-12-18: title menu 14913 bright pixels, save-select 5598, boot logo 0.


def newest_shot(directory=SHOT_DIR):
    shots = [os.path.join(directory, n) for n in os.listdir(directory) if n.endswith(".png")]
    if not shots:
        raise SystemExit(f"no screenshots in {directory}")
    return max(shots, key=os.path.getmtime)


def frame_box(path):
    """The game frame inside the window PNG, or None if the interior is black.

    DuckStation renders the game across the whole window interior (the menu's
    black margins are the game's own background), so the frame is the window
    minus the Qt chrome; the content scan only decides black-vs-live.
    """
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        px = rgb.load()
        w, h = rgb.size
        # Skip the Qt window chrome (title bar + border): bright but outside the
        # game frame, so an untrimmed bbox would be the window, not the frame.
        content = False
        for y in range(45, h - 10, 6):
            for x in range(10, w - 10, 6):
                r, g, b = px[x, y]
                if (r + g + b) / 3.0 > 24 or b - max(r, g) > 40:
                    content = True
                    break
            if content:
                break
    if not content:
        return None
    return 10, 45, w - 10, h - 10


def _crop_rgb(path, box, rel):
    x0, y0, x1, y1 = box
    fw, fh = x1 - x0, y1 - y0
    a = (x0 + int(rel[0] * fw), y0 + int(rel[1] * fh),
         x0 + int(rel[2] * fw), y0 + int(rel[3] * fh))
    with Image.open(path) as im:
        return im.convert("RGB").crop(a)


def hand(path, box=None):
    """Which title-menu entry the hand points at: 'new', 'continue' or None."""
    box = box or frame_box(path)
    if box is None:
        return None
    scores = {}
    for name, rel in MENU_HAND.items():
        rgb = _crop_rgb(path, box, rel)
        scores[name] = sum(1 for (r, g, b) in rgb.getdata()
                           if (r + g + b) / 3.0 > 180)
    best = max(scores, key=scores.get)
    return best if scores[best] > 30 else None


def menu_sword(path, box=None):
    """True when the title menu's sword blade is on screen.

    The boot logo's white glyphs overlap the hand bands, so the hand score
    alone false-positives on logo frames; the blade band separates them.
    """
    box = box or frame_box(path)
    if box is None:
        return False
    rgb = _crop_rgb(path, box, SWORD_BAND)
    bright = sum(1 for (r, g, b) in rgb.getdata() if (r + g + b) / 3.0 > 90)
    return bright > 8000


def battle_hand(path, box=None):
    """Which battle command row the hand points at: 'limit', 'magic', 'item' or None."""
    box = box or frame_box(path)
    if box is None:
        return None
    scores = {}
    for name, rel in BATTLE_HAND.items():
        rgb = _crop_rgb(path, box, rel)
        scores[name] = sum(1 for (r, g, b) in rgb.getdata()
                           if r > 150 and g > 150 and b > 150)
    best = max(scores, key=scores.get)
    return best if scores[best] > 30 else None


def scene(path, box=None):
    """Coarse scene class: 'slot' (blue panels), 'dark' (fade/black), 'other'."""
    box = box or frame_box(path)
    if box is None:
        return "dark"
    rgb = _crop_rgb(path, box, SLOT_PANEL)
    blue = dark = total = 0
    for r, g, b in rgb.getdata():
        total += 1
        if b > 60 and b - r > 40 and b - g > 40:
            blue += 1
        elif (r + g + b) / 3.0 < 24:
            dark += 1
    if blue * 4 > total:
        return "slot"
    if dark * 4 > total:
        return "dark"
    return "other"


def main(argv):
    what = argv[1] if len(argv) > 1 else "scene"
    path = argv[2] if len(argv) > 2 else newest_shot()
    if what == "hand":
        print(hand(path))
    elif what == "bhand":
        print(battle_hand(path))
    elif what == "scene":
        print(scene(path))
    else:
        raise SystemExit(f"bad probe {what!r}")


if __name__ == "__main__":
    main(sys.argv)