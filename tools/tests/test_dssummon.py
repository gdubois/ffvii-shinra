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


def test_load_save_picks_slot_then_field(monkeypatch):
    # mini slot, full slot (reads 'other' right after the slot tap), fade,
    # field: one circle per slot screen and none on the field
    scenes = iter(["slot", "other", "dark", "other"])
    taps: list[str] = []
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    monkeypatch.setattr(dssummon.dsscreen, "scene", lambda p: next(scenes))
    monkeypatch.setattr(dssummon.ep, "menu_hand", lambda mcp, path: "continue")
    monkeypatch.setattr(dssummon.ep, "tap", lambda key, hold_ms=0: taps.append(key))
    mcp = SimpleNamespace(shot=lambda path: None)
    log = SimpleNamespace(write=lambda s: None)
    assert dssummon.load_save(mcp, log, Path("p.png"), 30.0)
    # confirm on Continue, one circle per slot screen; the field ends it
    assert taps == [dssummon.ep.PAD_CIRCLE] * 3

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
