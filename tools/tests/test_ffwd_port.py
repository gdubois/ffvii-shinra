"""Tests for tools/ffwd_port.py (the L1+R1 hold-to-skip hook, engine edit 5)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ffwd_port


def _sac_base() -> bytearray:
    """A SAC engine with the hook site at the retail lhu and the cave zeroed."""
    sac = bytearray(ffwd_port.ENGINE)
    sac[ffwd_port.HOOK_OFFSET : ffwd_port.HOOK_OFFSET + 4] = ffwd_port.HOOK_RETAIL
    return sac


def test_patch_engine_hooks_the_tick_and_writes_the_cave() -> None:
    sac = _sac_base()
    sac[0x1000] = 3  # a bystander that must survive untouched
    out = ffwd_port.patch_engine(bytes(sac))
    c0 = ffwd_port.CAVE - 0x800A0000
    code, data = ffwd_port.assemble_cave()
    assert out[c0 : c0 + len(code)] == code
    assert out[c0 + ffwd_port.D_DEPTH : c0 + ffwd_port.D_DEPTH + len(data)] == data
    assert out[ffwd_port.HOOK_OFFSET : ffwd_port.HOOK_OFFSET + 4] == (
        (0x0C000000 | ((ffwd_port.CAVE >> 2) & 0x03FFFFFF)).to_bytes(4, "little")
    )
    assert out[0x1000] == 3
    # everything before the hook is untouched
    assert out[: ffwd_port.HOOK_OFFSET] == sac[: ffwd_port.HOOK_OFFSET]


def test_hook_site_drift_is_rejected() -> None:
    sac = _sac_base()
    sac[ffwd_port.HOOK_OFFSET] ^= 0xFF
    with pytest.raises(ValueError, match="hook site"):
        ffwd_port.patch_engine(bytes(sac))


def test_occupied_cave_is_rejected() -> None:
    sac = _sac_base()
    sac[ffwd_port.CAVE - 0x800A0000 + 8] = 1
    with pytest.raises(ValueError, match="cave"):
        ffwd_port.patch_engine(bytes(sac))


def test_cave_is_within_its_region() -> None:
    code, data = ffwd_port.assemble_cave()
    assert len(code) <= ffwd_port.CAVE_LEN - ffwd_port.D_DEPTH
    assert ffwd_port.D_DEPTH + len(data) <= ffwd_port.CAVE_LEN


def test_cave_data_accesses_address_the_cave_not_the_module_base() -> None:
    """lw/sw through $at must carry the CAVE&0xFFFF page offset: a bare slot offset
    lands inside BATTLE.X's own data tables at runtime (the 2026-12-10 qa_ffwd4 bug)."""
    code, _ = ffwd_port.assemble_cave()
    lo = ffwd_port.CAVE & 0xFFFF
    for i in range(0, len(code), 4):
        word = int.from_bytes(code[i : i + 4], "little")
        if (word >> 26) in (0x23, 0x2B) and ((word >> 21) & 0x1F) == 1:  # lw/sw $at
            assert (word & 0xFFFF) >= lo, hex(i)
