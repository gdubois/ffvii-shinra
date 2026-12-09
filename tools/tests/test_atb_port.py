"""Tests for tools/atb_port.py (the two engine edits the shipped images carry)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import atb_port


def _sac_base() -> bytearray:
    """A SAC engine at the retail bytes both edits assert, plus one bystander byte."""
    sac = bytearray(atb_port.ENGINE)
    sac[atb_port.WAIT_ENTRY : atb_port.WAIT_ENTRY + 4] = atb_port.WAIT_NO_PAUSE
    off = atb_port.TIMER_OFFSET
    sac[off : off + len(atb_port.TIMER_RETAIL)] = atb_port.TIMER_RETAIL
    sac[0x1000] = 3  # a bystander that must survive untouched
    return sac


def test_patch_engine_applies_both_edits() -> None:
    sac = _sac_base()
    out = atb_port.patch_engine(bytes(sac))
    # Edit 1: the Wait table entry is retargeted to the pause stub.
    assert out[atb_port.WAIT_ENTRY : atb_port.WAIT_ENTRY + 4] == atb_port.WAIT_PAUSE
    # Edit 2: the timer region holds the CTB bytes.
    off = atb_port.TIMER_OFFSET
    assert out[off : off + len(atb_port.TIMER_CT)] == atb_port.TIMER_CT
    # Nothing else changed.
    assert out[: atb_port.WAIT_ENTRY] == bytes(sac)[: atb_port.WAIT_ENTRY]
    assert out[atb_port.WAIT_ENTRY + 4 : off] == bytes(sac)[atb_port.WAIT_ENTRY + 4 : off]
    tail = off + len(atb_port.TIMER_CT)
    assert out[tail:] == bytes(sac)[tail:]
    assert out[0x1000] == 3


def test_patch_engine_rejects_a_moved_wait_table() -> None:
    sac = _sac_base()
    sac[atb_port.WAIT_ENTRY : atb_port.WAIT_ENTRY + 4] = b"\x00\x00\x00\x00"  # table moved
    with pytest.raises(ValueError):
        atb_port.patch_engine(bytes(sac))


def test_patch_engine_rejects_a_drifted_timer_region() -> None:
    sac = _sac_base()
    off = atb_port.TIMER_OFFSET
    sac[off : off + len(atb_port.TIMER_RETAIL)] = b"\x00" * len(atb_port.TIMER_RETAIL)
    with pytest.raises(ValueError):
        atb_port.patch_engine(bytes(sac))