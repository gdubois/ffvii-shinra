"""Tests for tools/sac_atb.py (--members overlay staging)."""

import os
import struct
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "psxkit"))
import sac_atb as M

from psxkit import cave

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


CAVE_BASE = 0x800A0000


def _le(word: int) -> bytes:
    return struct.pack("<I", word)


def _le_image(ref_word: int | None = None, ref_off: int = 100) -> bytes:
    """A synthetic little-endian module image: zeros plus one optional word.

    Little-endian is the word order of every image in this repo's pipeline
    (file words LE; see psxkit.cave). gate_caves must validate with it: the
    2026-12-17 bug passed endian="big", which decoded the reference below
    as a different, harmless word and waved an invalid cave through.
    """
    img = bytearray(4096)
    if ref_word is not None:
        img[ref_off : ref_off + 4] = _le(ref_word)
    return bytes(img)


def test_gate_caves_rejects_a_little_endian_jump_into_the_cave_span(
    tmp_path, monkeypatch
) -> None:
    # A jal at guest 0x800A0064 targeting 0x800A0808 - inside the claimed
    # span [0x800A0800, 0x800A0840). Its LE bytes 02 82 02 0C decode to
    # opcode 0 under endian="big": the census sees no reference at all.
    jal = (3 << 26) | (((CAVE_BASE + 2056) & 0x03FFFFFF) >> 2)
    monkeypatch.setattr(M, "CAVE_MAP_FILE", str(tmp_path / "cave_map.json"))

    with pytest.raises(cave.CaveError) as excinfo:
        M.gate_caves(
            "d9:BATTLE/BATTLE.X",
            _le_image(ref_word=jal),
            [("test_hook", CAVE_BASE + 2048, 64)],
            base=CAVE_BASE,
        )
    # The span itself is zero padding; only the census caught it.
    assert "references=1" in str(excinfo.value)


def test_gate_caves_records_a_clean_span_in_the_map_file(tmp_path, monkeypatch) -> None:
    map_file = tmp_path / "cave_map.json"
    monkeypatch.setattr(M, "CAVE_MAP_FILE", str(map_file))

    M.gate_caves(
        "d9:BATTLE/BATTLE.X",
        _le_image(),
        [("test_hook", CAVE_BASE + 2048, 64)],
        base=CAVE_BASE,
    )

    entry = cave.load_registry(str(map_file))["d9:BATTLE/BATTLE.X"]
    assert [(c.name, c.start, c.size) for c in entry.claims] == [
        ("test_hook", CAVE_BASE + 2048, 64)
    ]
    assert entry.span == (CAVE_BASE, CAVE_BASE + 4096)


def test_gate_caves_rejects_overlapping_claims(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(M, "CAVE_MAP_FILE", str(tmp_path / "cave_map.json"))

    with pytest.raises(cave.CaveError):
        M.gate_caves(
            "d9:BATTLE/BATTLE.X",
            _le_image(),
            [("first", CAVE_BASE + 2048, 64), ("second", CAVE_BASE + 2056, 64)],
            base=CAVE_BASE,
        )
