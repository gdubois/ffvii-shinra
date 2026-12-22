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
from pathlib import Path

from PIL import Image, ImageChops

SHOT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "duckstation-mcp",
    "screenshots",
)

# Title menu, frame-relative: the hand sprite sits left of its entry's label.
# Bands are (x0, y0, x1, y1) as fractions of the game frame; re-measured on
# the calibrated title shot work/calib/s12.png (2026-12-20): glove blob at
# x .364-.424 on the Continue row y .501-.533, the New Game row one band up
# at y .448-.480; label text starts at x .433, outside the glove bands. The
# 2026-12-17 bands were measured on a mislabeled shot and sat ~.05 high.
MENU_HAND = {"new": (0.36, 0.445, 0.43, 0.485), "continue": (0.36, 0.498, 0.43, 0.537)}
# Save-slot screen chrome, frame-relative: the full-width blue title bar
# ("Please select a save slot." / "Load") re-measured on the 2026-12-20 shot
# work/qa_summon_ctrl3/load_5.png. The old mid-frame panel band sat above the
# small centred slot box and read the screen as dark, so the driver never
# tapped past it. White-text pixels gate the class: a night-sky top band is
# blue-dominant but carries no white text.
SLOT_PANEL = (0.02, 0.03, 0.98, 0.13)
# Everything below the slot panel is black; a blue-tinted field interior
# (e.g. the Midgar slums) also passes the top-bar test, so the slot class
# also requires this band to be dark.
SLOT_BOTTOM = (0.30, 0.60, 0.70, 0.90)
# The second slot screen ("Please select a save file", with the party
# portrait and the File/Empty panels) fills the mid-frame with flat panel
# blue; the field never does. Measured on work/wd_test/r.png (2026-12-20).
SLOT_FILL = (0.05, 0.45, 0.95, 0.95)
# SAVE POINT field dialog ("Access the menu and select Save."): the blue
# panel sits upper-left, frame-relative x .145-.49 y .05-.31 on the
# Temple spawn shots (qa_shiva_ctrl6/ow_08.png). scene() calls these
# frames 'dark' - the panel is outside SLOT_PANEL and the field below
# is dark in SLOT_FILL - so the dialog needs its own detector.
DIALOG_PANEL = (0.10, 0.03, 0.55, 0.33)
# Battle command menu, gauge full (a LIMIT row present): the hand sprite left of
# each row. Bands measured on the 2026-12-18 shots ...-03-17-19/-57: hand
# clusters at .752-.788 (Limit) and .808-.844 (Magic), row pitch .056. Only
# meaningful with the LIMIT row showing; without it the rows are Attack/Magic/Item.
# 3-row menu (Attack/Sum/Item): measured on ctrl8 2026-12-20, Attack
# glove at frame-y .757, Sum at .886 (pitch .13, not the .056 of the
# 4-row LIMIT menu the old bands came from). x capped at .215: the
# glove sits left of the row text.
BATTLE_HAND = {
    "limit": (0.17, 0.74, 0.215, 0.81),
    "magic": (0.17, 0.85, 0.215, 0.915),
    "item": (0.17, 0.93, 0.215, 1.0),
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


def is_battle(path, box=None) -> bool:
    """True when the battle command panel is on screen.

    White text in BOTH halves of the bottom 30% separates battle from
    the field (calibrated 2026-12-20: battle 15168/11387, field 0/424
    and 0/0; reactor flames put white only in the left half, so a
    whole-band count false-positives). The MODE word reads 1, not 2,
    on this build, so pixels are the gate.
    """
    box = box or frame_box(path)
    if box is None:
        return False
    counts = []
    for rel in ((0.0, 0.70, 0.5, 1.0), (0.5, 0.70, 1.0, 1.0)):
        rgb = _crop_rgb(path, box, rel)
        counts.append(sum(1 for (r, g, b) in rgb.getdata()
                          if r > 200 and g > 200 and b > 200))
    return counts[0] > 3000 and counts[1] > 3000


def frames_differ(a: Path, b: Path, frac: float = 0.01) -> bool:
    """True when two shots differ on more than *frac* of their pixels.

    The title menu is static while credits, logo and movies scroll, so
    stability separates the menu from bright scrolling text that lands in
    the hand bands (measured 2026-12-20). PNG is lossless: no noise floor.
    """
    ia = Image.open(a).convert("RGB")
    ib = Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return True
    gray = ImageChops.difference(ia, ib).convert("L")
    changed = sum(gray.histogram()[1:])
    return changed / (ia.size[0] * ia.size[1]) > frac


def region_diff_frac(a: Path, b: Path, rel) -> float:
    """Fraction of pixels differing inside a frame-relative rect.

    frames_differ over the whole shot fires on battle animation; the
    command box never animates, so menu-left detection scopes to it.
    """
    box = frame_box(a)
    if box is None or frame_box(b) is None:
        return 1.0
    ia = _crop_rgb(a, box, rel)
    ib = _crop_rgb(b, frame_box(b), rel)
    if ia.size != ib.size:
        return 1.0
    gray = ImageChops.difference(ia, ib).convert("L")
    changed = sum(gray.histogram()[1:])
    return changed / (ia.size[0] * ia.size[1])


def menu_sword(path, box=None):
    """True when the title menu's sword blade is on screen.

    The blade is a thin bright diagonal on black: ~17% of the band bright.
    Flat-bright boot screens (the gray SONY panel: 83%) and empty black
    logo frames (0.7%) fail the ratio gate, so the hand bands alone cannot
    false-positive on them. Scrolling credits do pass the band (11%); the
    caller's static-frame gate is what rejects those.
    """
    box = box or frame_box(path)
    if box is None:
        return False
    rgb = _crop_rgb(path, box, SWORD_BAND)
    data = rgb.getdata()
    bright = sum(1 for (r, g, b) in data if (r + g + b) / 3.0 > 90)
    frac = bright / (rgb.size[0] * rgb.size[1])
    return 0.05 < frac < 0.5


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


def glove_y(path, box=None):
    """Frame-relative y-centroid of the battle hand in the command column.

    Band-based battle_hand is calibrated for one menu shape; the glove's
    y-centroid separates the rows in both shapes: Limit/Attack/Magic sit
    below 0.85, Sum at ~0.88-0.90, Item at ~0.97. None if no glove.
    """
    box = box or frame_box(path)
    if box is None:
        return None
    crop = _crop_rgb(path, box, (0.17, 0.72, 0.215, 1.0))
    w, h = crop.size
    ys = [i // w for i, (r, g, b) in enumerate(crop.getdata())
          if r > 150 and g > 150 and b > 150]
    if len(ys) < 30:
        return None
    return 0.72 + (sum(ys) / len(ys)) / h * 0.28


# Sum label in the 3-row command column, frame-relative. Calibrated on
# work/qa_actors2/actor_cloud_down.png (2026-12-21): greyed Sum scores
# 144 bright pixels, enabled Item/Limit rows 771-931 in the same rect
# geometry. Threshold 400 separates them.
SUM_LABEL = (0.214, 0.850, 0.286, 0.870)


def sum_enabled(path, box=None) -> bool:
    """True when the Sum row is enabled (white text) for this actor.

    A greyed Sum (no summon materia in the actor's scanned slots)
    rejects circle confirms silently, so the cast driver checks this
    before firing and passes the turn with an Attack instead.
    """
    box = box or frame_box(path)
    if box is None:
        return False
    rgb = _crop_rgb(path, box, SUM_LABEL)
    return sum(1 for (r, g, b) in rgb.getdata()
               if r > 200 and g > 200 and b > 200) > 400


def scene(path, box=None):
    """Coarse scene class: 'slot' (blue panels), 'dark' (fade/black), 'other'."""
    box = box or frame_box(path)
    if box is None:
        return "dark"
    rgb = _crop_rgb(path, box, SLOT_PANEL)
    blue = dark = total = white = 0
    for r, g, b in rgb.getdata():
        total += 1
        if r > 200 and g > 200 and b > 200:
            white += 1
        elif b > 60 and b - r > 40 and b - g > 40:
            blue += 1
        elif (r + g + b) / 3.0 < 24:
            dark += 1
    if blue * 4 > total and white > 10:
        low = _crop_rgb(path, box, SLOT_BOTTOM)
        black = sum(1 for r, g, b in low.getdata() if (r + g + b) / 3.0 < 24)
        if black * 5 > low.size[0] * low.size[1] * 4:
            return "slot"
    fill = _crop_rgb(path, box, SLOT_FILL)
    # The full screen's panel gradient is deep blue (panel-blue fraction
    # only 0.26), so use blue-dominance, gated on the top bar's white
    # text: a blue field interior (spawn, 0.88) has none.
    blue_fill = sum(1 for r, g, b in fill.getdata()
                    if b > 60 and b - r > 40 and b - g > 40)
    if white > 10 and blue_fill * 10 > fill.size[0] * fill.size[1] * 3:
        return "slot"
    if dark * 4 > total:
        return "dark"
    return "other"


def is_savepoint_dialog(path, box=None):
    """True when the SAVE POINT field dialog is up (blue panel, white
    text, upper-left). Field-only use: slot screens have blue panels
    too, but dismiss() never runs there. Gated on white text so a
    blue-sky field interior (spawn, 0.88 blue in SLOT_FILL) reads
    False."""
    box = box or frame_box(path)
    if box is None:
        return False
    rgb = _crop_rgb(path, box, DIALOG_PANEL)
    total = rgb.size[0] * rgb.size[1]
    blue = white = 0
    for r, g, b in rgb.getdata():
        if r > 200 and g > 200 and b > 200:
            white += 1
        elif b > 60 and b - r > 40 and b - g > 40:
            blue += 1
    return blue * 3 > total and white > 20


def slot_kind(path, box=None):
    """'mini' (small centred slot box) or 'full' (party-portrait screen).

    Both classify as scene 'slot'; the full screen fills SLOT_FILL with
    panel blue, the mini screen leaves it black. The full screen always
    starts on File 01 regardless of the mini selection (measured
    2026-12-20), so a slot > 1 needs DOWN navigation on both screens.
    """
    box = box or frame_box(path)
    if box is None:
        return "mini"
    fill = _crop_rgb(path, box, SLOT_FILL)
    blue_fill = sum(1 for r, g, b in fill.getdata()
                    if b > 60 and b - r > 40 and b - g > 40)
    return "full" if blue_fill * 10 > fill.size[0] * fill.size[1] * 3 else "mini"


# Save-slot hand position, fractions of the raw window shot (verified on
# 2026-12-20 shots): the glove sprite bobs, so whole-frame differ fires on
# idle animation; position is read directly instead. Mini: the selected
# row's text is bright white, the other dim gray. Full: the glove sits at
# the far left edge (x .01-.06), one band per File row.
SLOT_TEXT = {"mini": [(0.44, 0.455, 0.53, 0.490), (0.44, 0.505, 0.53, 0.540)]}
SLOT_GLOVE_BANDS = [(0.24, 0.38), (0.47, 0.62), (0.70, 0.85)]


def glove_row(path, kind: str) -> int:
    """1-based slot row the hand points at on a save-slot screen."""
    im = Image.open(path).convert("L")
    w, h = im.size
    if kind == "mini":
        means = []
        for x0, y0, x1, y1 in SLOT_TEXT["mini"]:
            crop = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
            px = list(crop.getdata())
            means.append(sum(px) / len(px))
        return 1 if means[0] > means[1] else 2
    strip = im.crop((int(w * 0.01), 0, int(w * 0.06), h))
    counts = [
        sum(1 for p in list(strip.crop((0, int(h * lo), strip.width, int(h * hi))).getdata()) if p > 150)
        for lo, hi in SLOT_GLOVE_BANDS
    ]
    return counts.index(max(counts)) + 1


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