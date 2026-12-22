"""Tests for the summon driver's slot-screen gate (tools/qa/dssummon.py)."""
from __future__ import annotations

import io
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


class _MenuMCP:
    """MENU word driven by circle presses: main -> submenu -> cast.

    ``submenu_word`` is the MENU value the submenu reads; ``lone_ffff``
    makes the first confirm close the menu for one read before reopening
    (a transition, not a cast).
    """

    def __init__(self, submenu_word: int, lone_ffff: bool = False,
                 direct_cast: bool = False) -> None:
        self.state = 1
        self.submenu_word = submenu_word
        self.lone_ffff = lone_ffff
        self.direct_cast = direct_cast
        self._transient = False
        self.calls: list[tuple] = []
        self.presses: list[tuple] = []

    def read_mem16(self, addr: int) -> int:
        if addr == dssummon.ep.MENU:
            if self._transient:
                self._transient = False
                return 0xFFFF
            return self.state
        return 1

    def read_mem(self, addr: int, n: int) -> bytes:
        return b"\x00" * n

    def write_mem(self, addr: int, data: bytes) -> None:
        pass

    def press(self, key: str, frames: int) -> None:
        self.presses.append((key, frames))
        if key == "circle" and self.state == 1:
            if self.lone_ffff:
                self.lone_ffff = False
                self._transient = True
            elif self.direct_cast:
                self.state = 0xFFFF
            else:
                self.state = self.submenu_word
        elif key == "circle" and self.state == self.submenu_word:
            self.state = 0xFFFF

    def call(self, name: str, **args: object) -> None:
        self.calls.append((name, args))

    def shot(self, path) -> None:
        pass


def _cast_rig(monkeypatch):
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    monkeypatch.setattr(dssummon.ep, "open_menu", lambda mcp, s, log: 0.0)
    monkeypatch.setattr(dssummon.ep, "sample_clock_span",
                        lambda mcp, s, log: [33, 34])
    return SimpleNamespace(write=lambda s: None)


def test_cast_limit_submenu_0x001a_arms_l2(monkeypatch):
    # regression: the Limit submenu reads 0x001a (measured 2026-12-21);
    # the loop once keyed on 0x001b and never saw the submenu, so the
    # cast never fired and L2 never went down
    log = _cast_rig(monkeypatch)
    mcp = _MenuMCP(0x001A)
    assert dssummon.cast_summon(mcp, log, Path("p.png"), 15.0, True) == [33, 34]
    assert ("press_button", {"button": "l2", "duration_frames": 60 * 15 + 1800}) in mcp.calls
    assert ("release_button", {"button": "l2"}) in mcp.calls


def test_cast_control_never_presses_l2(monkeypatch):
    log = _cast_rig(monkeypatch)
    mcp = _MenuMCP(0x001A)
    assert dssummon.cast_summon(mcp, log, Path("p.png"), 15.0, False) == [33, 34]
    assert not any(name == "press_button" for name, _ in mcp.calls)


def test_cast_lone_ffff_transition_does_not_break(monkeypatch):
    # a single FFFF read is a menu transition: the loop must keep
    # confirming until a real submenu + two consecutive FFFF reads
    log = _cast_rig(monkeypatch)
    mcp = _MenuMCP(0x0007, lone_ffff=True)
    assert dssummon.cast_summon(mcp, log, Path("p.png"), 15.0, True) == [33, 34]
    circles = [p for p in mcp.presses if p[0] == "circle"]
    assert len(circles) >= 3  # transient press, submenu open, cast confirm


def _open_menu_once(monkeypatch):
    # Real open_menu returns None once the cast has closed the menu;
    # a always-0.0 mock re-enters the round loop and re-fires hooks.
    calls = {"n": 0}

    def open_menu(mcp, s, log):
        calls["n"] += 1
        return 0.0 if calls["n"] == 1 else None

    monkeypatch.setattr(dssummon.ep, "open_menu", open_menu)


def test_cast_direct_ffff_streak_fires_without_submenu(monkeypatch):
    # confirm walk 1 -> 0xffff directly: no submenu word is ever read,
    # so only the 4-poll FFFF streak can recognize the cast
    log = _cast_rig(monkeypatch)
    _open_menu_once(monkeypatch)
    mcp = _MenuMCP(0x001A, direct_cast=True)
    seen = []
    assert dssummon.cast_summon(mcp, log, Path("p.png"), 15.0, True,
                                after_cast=seen.append) == [33, 34]
    assert seen == [mcp]
    assert ("press_button", {"button": "l2", "duration_frames": 60 * 15 + 1800}) in mcp.calls


def test_cast_after_cast_hook_fires_once_on_cast(monkeypatch):
    log = _cast_rig(monkeypatch)
    _open_menu_once(monkeypatch)
    mcp = _MenuMCP(0x001A)
    seen = []
    assert dssummon.cast_summon(mcp, log, Path("p.png"), 15.0, True,
                                after_cast=seen.append) == [33, 34]
    assert seen == [mcp]  # exactly once, at cast-fire


def test_cast_after_cast_hook_not_fired_when_never_casts(monkeypatch):
    # MENU stuck at 1: all rounds exhaust, hook must not fire
    _cast_rig(monkeypatch)
    mcp = _MenuMCP(0x001A)
    mcp.state = 1
    mcp.press = lambda key, frames: None  # never advances
    seen = []
    assert dssummon.cast_summon(mcp, SimpleNamespace(write=lambda s: None),
                                Path("p.png"), 15.0, True,
                                after_cast=seen.append) == [33, 34]
    assert seen == []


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


class _FakeMCP:
    """MENU state machine + press recorder for cast_summon tests."""

    def __init__(self, menu_seq):
        self.menu_seq = list(menu_seq)
        self.presses = []
        self.calls = []
        self.shots = []

    def read_mem(self, addr, n):
        return b"\x00" * n

    def read_mem16(self, addr):
        return self.menu_seq.pop(0) if self.menu_seq else 1

    def press(self, key, frames=0):
        self.presses.append((key, frames))

    def call(self, method, **kwargs):
        self.calls.append((method, kwargs))

    def shot(self, path):
        self.shots.append(path)


def _summon_rig(monkeypatch, walk_results):
    """Stub nav/walk/attack; walk_results are (fired, l2_held) per call."""
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    monkeypatch.setattr(dssummon.ep, "open_menu", lambda mcp, timeout, log: 1)
    monkeypatch.setattr(dssummon.ep, "sample_clock_span",
                        lambda mcp, seconds, log: [31, 32])
    nav_calls = []
    atk_calls = []
    results = iter(walk_results)

    def nav(mcp, log, probe):
        nav_calls.append(1)
        return True

    def walk(mcp, log, ffwd, seconds, after_cast=None):
        return next(results)

    def atk(mcp, log, probe):
        atk_calls.append(1)
        return True

    monkeypatch.setattr(dssummon, "nav_to_sum", nav)
    monkeypatch.setattr(dssummon, "_confirm_walk", walk)
    monkeypatch.setattr(dssummon, "attack_turn", atk)
    return nav_calls, atk_calls


def test_cast_summon_casts_first_actor(monkeypatch, tmp_path):
    import io
    mcp = _FakeMCP([1] * 6)
    nav_calls, atk_calls = _summon_rig(monkeypatch, [(True, False)])
    pcs = dssummon.cast_summon(mcp, io.StringIO(), tmp_path / "probe.png",
                               10.0, ffwd=False, summon=True)
    assert pcs == [31, 32]
    assert len(nav_calls) == 1 and len(atk_calls) == 0


def test_cast_summon_passes_actor_whose_walk_never_fires(monkeypatch, tmp_path):
    import io
    mcp = _FakeMCP([1] * 6)
    nav_calls, atk_calls = _summon_rig(monkeypatch,
                                       [(False, False), (True, False)])
    pcs = dssummon.cast_summon(mcp, io.StringIO(), tmp_path / "probe.png",
                               10.0, ffwd=False, summon=True)
    assert pcs == [31, 32]
    assert len(nav_calls) == 2 and len(atk_calls) == 1


def test_cast_summon_gives_up_when_no_walk_fires(monkeypatch, tmp_path):
    import io
    mcp = _FakeMCP([1] * 6)
    nav_calls, atk_calls = _summon_rig(monkeypatch, [(False, False)] * 3)
    pcs = dssummon.cast_summon(mcp, io.StringIO(), tmp_path / "probe.png",
                               10.0, ffwd=False, summon=True)
    assert pcs == []
    assert len(nav_calls) == 3 and len(atk_calls) == 3


def test_confirm_walk_fires_on_two_ffff_and_arms_l2(monkeypatch):
    import io
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    # Each poll reads MENU twice (poll + _trace). Round check 1;
    # poll 0 menu 0x0007 (submenu), poll 1/2 menu 0xffff x2 -> fire.
    mcp = _FakeMCP([1, 0x0007, 1, 0xFFFF, 1, 0xFFFF])
    casted = []
    fired, l2 = dssummon._confirm_walk(mcp, io.StringIO(), True, 10.0,
                                       after_cast=lambda m: casted.append(1))
    assert fired is True and l2 is True and casted == [1]
    assert any(c == ("press_button", {"button": "l2",
                                      "duration_frames": 2400}) for c in mcp.calls)


def test_confirm_walk_no_fire_when_menu_stuck(monkeypatch):
    import io
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    mcp = _FakeMCP([])
    fired, l2 = dssummon._confirm_walk(mcp, io.StringIO(), True, 10.0)
    assert fired is False and l2 is False


def test_attack_turn_waits_for_menu_close_then_reopen(monkeypatch, tmp_path):
    import io
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    # up-press glove reads: still Sum (0.89), then top row (0.75)
    ys = iter([0.89, 0.75])
    monkeypatch.setattr(dssummon.dsscreen, "glove_y", lambda p: next(ys))
    # confirm loop: main (1) -> submenu (0x001a) -> cast (0xffff);
    # reopen loop: closed (0), then the next menu (1, 1)
    mcp = _FakeMCP([1, 0x001a, 0xFFFF, 0, 1, 1])
    assert dssummon.attack_turn(mcp, io.StringIO(), tmp_path / "probe.png") is True
    assert mcp.presses[:2] == [("up", 8), ("up", 8)]


def test_nav_to_sum_converges_on_second_down(monkeypatch, tmp_path):
    monkeypatch.setattr(dssummon, "time", _FakeTime())
    mcp = _FakeMCP([])
    ys = iter([0.75, 0.89])
    monkeypatch.setattr(dssummon.dsscreen, "glove_y", lambda p: next(ys))
    assert dssummon.nav_to_sum(mcp, io.StringIO(), tmp_path / "probe.png") is True
    assert mcp.presses == [("down", 8), ("down", 8)]
