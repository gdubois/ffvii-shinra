"""Tests for the summon driver's slot-screen gate (tools/qa/dssummon.py)."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "qa"))

import dssummon


class _FakeTime:
    def __init__(self) -> None:
        self.t = 0.0

    def monotonic(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.t += s


def _slot_rig(monkeypatch, scenes, kinds, rows):
    """Fake slot screens; rows[kind] is the hand's row, DOWN advances it."""
    taps: list[str] = []
    state = dict(rows)
    current = {"kind": "mini"}

    def tap(key, hold_ms=0):
        taps.append(key)
        if key == dssummon.ep.PAD_DOWN:
            state[current["kind"]] += 1
        if key == dssummon.ep.PAD_CIRCLE:
            hand["on_title"] = False  # the Continue confirm leaves the title

    def menu_hand(mcp, path):
        return "continue" if hand["on_title"] else None

    def slot_kind(path):
        current["kind"] = next(kinds)
        return current["kind"]

    monkeypatch.setattr(dssummon, "time", _FakeTime())
    monkeypatch.setattr(dssummon.dsscreen, "scene", lambda p: next(scenes))
    monkeypatch.setattr(dssummon.dsscreen, "slot_kind", slot_kind)
    monkeypatch.setattr(dssummon.dsscreen, "glove_row", lambda p, kind: state[kind])
    hand = {"on_title": True}
    monkeypatch.setattr(dssummon.ep, "menu_hand", menu_hand)
    monkeypatch.setattr(dssummon.ep, "tap", tap)
    return taps


def test_load_save_picks_slot_then_field(monkeypatch):
    # mini slot, full slot ('other' while it fades in), fade, field: one
    # circle per slot screen and none on the field
    taps = _slot_rig(
        monkeypatch,
        iter(["slot", "other", "slot", "other"]),
        iter(["mini", "full"]),
        {"mini": 1, "full": 1},
    )
    mcp = SimpleNamespace(shot=lambda path: None)
    log = SimpleNamespace(write=lambda s: None)
    assert dssummon.load_save(mcp, log, Path("p.png"), 30.0)
    # confirm on Continue, one circle per slot screen; the field ends it
    assert taps == [dssummon.ep.PAD_CIRCLE] * 3

def test_load_save_field_via_fade_not_other(monkeypatch):
    # The field's Save Point dialog classifies as 'slot' (run 13), so
    # after the full confirm the dark fade is the field signal: the
    # next non-dark shot ends the load, no extra circles pressed.
    taps = _slot_rig(
        monkeypatch,
        iter(["slot", "slot", "dark", "slot"]),
        iter(["mini", "full"]),
        {"mini": 1, "full": 1},
    )
    mcp = SimpleNamespace(shot=lambda path: None)
    log = SimpleNamespace(write=lambda s: None)
    assert dssummon.load_save(mcp, log, Path("p.png"), 30.0)
    assert taps == [dssummon.ep.PAD_CIRCLE] * 3


def test_load_save_navigates_to_card_two(monkeypatch):
    # the target save lives on the second memory card: one down-tap on the
    # mini screen to Slot 2, then circle on both screens, no full-screen move
    taps = _slot_rig(
        monkeypatch,
        iter(["slot", "other", "slot", "other"]),
        iter(["mini", "full"]),
        {"mini": 1, "full": 1},
    )
    mcp = SimpleNamespace(shot=lambda path: None)
    log = SimpleNamespace(write=lambda s: None)
    assert dssummon.load_save(mcp, log, Path("p.png"), 30.0, card=2)
    assert taps == [dssummon.ep.PAD_CIRCLE, dssummon.ep.PAD_DOWN,
                    dssummon.ep.PAD_CIRCLE, dssummon.ep.PAD_CIRCLE]


def test_run_fails_fast_on_dead_pad(monkeypatch, tmp_path):
    # a session whose injected keys never land reads a 0x0 pad word for its
    # whole life; the run must fail fast with a marker the wrapper retries on
    monkeypatch.setattr(dssummon.dsinput, "offscreen", lambda h: None)
    monkeypatch.setattr(dssummon.dsinput, "find_hwnd", lambda: 1)
    monkeypatch.setattr(dssummon.dsmcp, "MCP",
                        lambda: SimpleNamespace(initialize=lambda: None))
    monkeypatch.setattr(dssummon.ep, "pad_alive", lambda mcp, log: False)
    assert dssummon.run(tmp_path, 10.0, False) == []
    assert "pad dead" in (tmp_path / "log.txt").read_text()


def test_load_save_navigates_to_slot_two(monkeypatch):
    # the user's cards carry the target save in File 02: the mini screen
    # picks the memory card (stays on Slot 1), the full screen restarts on
    # File 01, so one down-tap there, then circle on both screens
    taps = _slot_rig(
        monkeypatch,
        iter(["slot", "other", "slot", "other"]),
        iter(["mini", "full"]),
        {"mini": 1, "full": 1},
    )
    mcp = SimpleNamespace(shot=lambda path: None)
    log = SimpleNamespace(write=lambda s: None)
    assert dssummon.load_save(mcp, log, Path("p.png"), 30.0, slot=2)
    # confirm on Continue, circle the mini, down to File 02, circle the full
    assert taps == [dssummon.ep.PAD_CIRCLE, dssummon.ep.PAD_CIRCLE,
                    dssummon.ep.PAD_DOWN, dssummon.ep.PAD_CIRCLE]
