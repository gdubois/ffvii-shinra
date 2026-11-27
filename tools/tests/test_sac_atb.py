"""Tests for tools/sac_atb.py (--members overlay staging)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "psxkit"))
import sac_atb as M

KERNEL = bytes(range(256)) * 3


@pytest.fixture
def mirror(tmp_path):
    """A `--members` mirror: two members, one nested member, two layout.json."""
    src = tmp_path / "members"
    (src / "INIT").mkdir(parents=True)
    (src / "INIT" / "KERNEL.BIN").write_bytes(KERNEL)
    (src / "BATTLE").mkdir()
    (src / "BATTLE" / "BATINI.X").write_bytes(b"batini")
    (src / "MAGAZINE" / "SUB").mkdir(parents=True)
    (src / "MAGAZINE" / "SUB" / "deep.bin").write_bytes(b"deep")
    (src / "layout.json").write_text('{"BATTLE/BATTLE.X": [1, 2, null, null]}')
    (src / "BATTLE" / "layout.json").write_text("{}")
    (src / "notes.txt").write_text("top level names no member")
    return src


def test_collect_members_stages_every_member_at_its_tree_path(mirror, tmp_path) -> None:
    overlay = tmp_path / "overlay"

    mods = M.collect_members(str(mirror), str(overlay))

    assert mods == {
        "INIT/KERNEL.BIN": KERNEL,
        "BATTLE/BATINI.X": b"batini",
        "MAGAZINE/SUB/DEEP.BIN": b"deep",
    }
    assert (overlay / "INIT" / "KERNEL.BIN").read_bytes() == KERNEL
    assert (overlay / "BATTLE" / "BATINI.X").read_bytes() == b"batini"
    assert (overlay / "MAGAZINE" / "SUB" / "deep.bin").read_bytes() == b"deep"


def test_collect_members_skips_layout_and_top_level(mirror, tmp_path) -> None:
    overlay = tmp_path / "overlay"

    mods = M.collect_members(str(mirror), str(overlay))

    assert not (overlay / "layout.json").exists()
    assert not (overlay / "BATTLE" / "layout.json").exists()
    assert not (overlay / "notes.txt").exists()
    assert not any("LAYOUT" in key for key in mods)


def test_collect_members_overwrites_an_existing_overlay_file(mirror, tmp_path) -> None:
    overlay = tmp_path / "overlay"
    os.makedirs(os.path.join(overlay, "INIT"))
    (overlay / "INIT" / "KERNEL.BIN").write_bytes(b"stale staged copy")

    mods = M.collect_members(str(mirror), str(overlay))

    assert mods["INIT/KERNEL.BIN"] == KERNEL
    assert (overlay / "INIT" / "KERNEL.BIN").read_bytes() == KERNEL
