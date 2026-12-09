"""Tests for tools/atb_port.py (the four engine edits the shipped images carry)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import atb_port


def _sac_base() -> bytearray:
    """A SAC engine at the retail bytes all four edits assert, plus one bystander byte."""
    sac = bytearray(atb_port.ENGINE)
    sac[atb_port.WAIT_ENTRY : atb_port.WAIT_ENTRY + 4] = atb_port.WAIT_NO_PAUSE
    off = atb_port.TIMER_OFFSET
    sac[off : off + len(atb_port.TIMER_RETAIL)] = atb_port.TIMER_RETAIL
    go = atb_port.GATE_OFFSET
    sac[go : go + len(atb_port.GATE_RETAIL)] = atb_port.GATE_RETAIL
    po = atb_port.PAUSE_OFFSET
    sac[po : po + atb_port.PAUSE_LEN] = atb_port.PAUSE_RETAIL
    sac[0x1000] = 3  # a bystander that must survive untouched
    return sac


def test_patch_engine_applies_all_four_edits() -> None:
    sac = _sac_base()
    out = atb_port.patch_engine(bytes(sac))
    # Edit 1: the Wait table entry is retargeted to the pause stub.
    assert out[atb_port.WAIT_ENTRY : atb_port.WAIT_ENTRY + 4] == atb_port.WAIT_PAUSE
    # Edit 2: the timer region holds the CTB bytes.
    off = atb_port.TIMER_OFFSET
    assert out[off : off + len(atb_port.TIMER_CT)] == atb_port.TIMER_CT
    # Edit 3: the Wait-by-default menu-hold gate holds the even-mode test.
    go = atb_port.GATE_OFFSET
    assert out[go : go + len(atb_port.GATE_DEFAULT)] == atb_port.GATE_DEFAULT
    # Edit 4: the pause-check function holds the CTB Wait Plus rewrite.
    po = atb_port.PAUSE_OFFSET
    assert out[po : po + atb_port.PAUSE_LEN] == atb_port.PAUSE_CT
    # Nothing else changed.
    assert out[: atb_port.WAIT_ENTRY] == bytes(sac)[: atb_port.WAIT_ENTRY]
    between = slice(atb_port.WAIT_ENTRY + 4, atb_port.PAUSE_OFFSET)
    assert out[between] == bytes(sac)[between]
    between = slice(atb_port.PAUSE_OFFSET + atb_port.PAUSE_LEN, atb_port.GATE_OFFSET)
    assert out[between] == bytes(sac)[between]
    between = slice(atb_port.GATE_OFFSET + len(atb_port.GATE_DEFAULT), off)
    assert out[between] == bytes(sac)[between]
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


def test_patch_engine_rejects_a_drifted_gate() -> None:
    sac = _sac_base()
    go = atb_port.GATE_OFFSET
    sac[go : go + len(atb_port.GATE_RETAIL)] = b"\x00" * len(atb_port.GATE_RETAIL)
    with pytest.raises(ValueError):
        atb_port.patch_engine(bytes(sac))


def test_patch_engine_rejects_a_drifted_pause_function() -> None:
    sac = _sac_base()
    po = atb_port.PAUSE_OFFSET
    sac[po : po + atb_port.PAUSE_LEN] = b"\x00" * atb_port.PAUSE_LEN
    with pytest.raises(ValueError):
        atb_port.patch_engine(bytes(sac))