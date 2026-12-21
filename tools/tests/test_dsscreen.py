"""Unit tests for the screenshot probes in tools/qa/dsscreen.py."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "qa"))

import dsscreen
from PIL import Image


def _png(path, size=(100, 50), fill=(0, 0, 0)):
    Image.new("RGB", size, fill).save(path)
    return path


def test_frames_differ_ignores_static_frames(tmp_path):
    a = _png(tmp_path / "a.png")
    b = _png(tmp_path / "b.png")
    assert dsscreen.frames_differ(a, b) is False


def test_frames_differ_flags_scrolling_content(tmp_path):
    # the title-menu gate: scrolling credits must read as "moving" even
    # though each frame is dark-ish; a 2% text band clears the 1% floor
    a = _png(tmp_path / "a.png")
    b = _png(tmp_path / "b.png", fill=(255, 255, 255))
    Image.open(b).paste(Image.new("RGB", (20, 50), (0, 0, 0)), (0, 0))
    # b is white except a black 20-column band: the white band (80% of px)
    # differs from the black a, far past the 1% floor
    assert dsscreen.frames_differ(a, b) is True


def test_frames_differ_size_mismatch_is_differing(tmp_path):
    a = _png(tmp_path / "a.png", size=(100, 50))
    b = _png(tmp_path / "b.png", size=(80, 40))
    assert dsscreen.frames_differ(a, b) is True


def test_menu_sword_ratio_gate(tmp_path):
    # the blade is a thin bright diagonal (~17% of the band); a flat gray
    # boot panel fills the band (100%) and black logo frames leave it empty
    blade_path = _png(tmp_path / "blade.png", size=(300, 300))
    blade = Image.open(blade_path)
    px = blade.load()
    # 8px-wide 45-degree diagonal across the sword band: ~11% of the band
    for x in range(150, 236):
        y = 179 + (x - 150)
        for dy in range(8):
            px[x, min(y + dy, 299)] = (220, 220, 220)
    blade.save(blade_path)
    assert dsscreen.menu_sword(blade_path) is True
    assert dsscreen.menu_sword(_png(tmp_path / "gray.png", fill=(200, 200, 200))) is False
    dark_path = _png(tmp_path / "dark.png", size=(300, 300))
    dark = Image.open(dark_path)
    dark.load()[100, 100] = (255, 255, 255)  # content marker, band stays black
    dark.save(dark_path)
    assert dsscreen.menu_sword(dark_path) is False

def test_is_battle_needs_white_text_in_both_halves(tmp_path):
    # battle: blue panel with white command text in both bottom halves
    path = _png(tmp_path / "battle.png", size=(400, 300), fill=(16, 16, 166))
    im = Image.open(path)
    px = im.load()
    for y in range(220, 295):
        for x in range(15, 395):
            px[x, y] = (255, 255, 255)
    im.save(path)
    assert dsscreen.is_battle(path)
    # field with left-only flames (the reactor false positive)
    field = _png(tmp_path / "field.png", size=(400, 300), fill=(16, 60, 140))
    fim = Image.open(field)
    fpx = fim.load()
    for y in range(220, 295):
        for x in range(15, 180):
            fpx[x, y] = (255, 255, 255)
    fim.save(field)
    assert not dsscreen.is_battle(field)


def test_scene_slot_needs_blue_bar_and_white_text(tmp_path):
    # the save-slot screen's full-width blue title bar with white text; a
    # night-sky top band is blue-dominant but carries no white and must not
    # read as slot (it would make the driver tap on the field)
    slot_path = _png(tmp_path / "slot.png", size=(200, 150), fill=(0, 0, 0))
    im = Image.open(slot_path)
    px = im.load()
    for y in range(48, 59):  # inside frame_box's fallback box (y>=45)
        for x in range(4, 196):
            px[x, y] = (10, 10, 150)
    for x in range(20, 60):
        px[x, 50] = (255, 255, 255)
    im.save(slot_path)
    assert dsscreen.scene(slot_path) == "slot"
    night_path = _png(tmp_path / "night.png", size=(200, 150), fill=(10, 10, 80))
    assert dsscreen.scene(night_path) != "slot"

    # the second slot screen fills the mid-frame with panel blue under the
    # same blue title bar with white text; the white gate keeps a blue
    # field interior (no text) from reading as slot
    full_path = _png(tmp_path / "full.png", size=(200, 150), fill=(0, 0, 0))
    fim = Image.open(full_path)
    fpx = fim.load()
    for y in range(48, 59):
        for x in range(4, 196):
            fpx[x, y] = (10, 10, 150)
    for x in range(20, 60):
        fpx[x, 50] = (255, 255, 255)
    for y in range(70, 145):
        for x in range(12, 190):
            fpx[x, y] = (16, 16, 166)
    fim.save(full_path)
    assert dsscreen.scene(full_path) == "slot"
