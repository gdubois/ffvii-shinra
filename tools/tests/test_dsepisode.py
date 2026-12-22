"""Unit tests for the DuckStation episode driver in tools/qa/dsepisode.py.

The driver's recipe constants are copied from tools/qa/probe_limcin.lua (the
PCSX-Redux probe that validated the episode class). If the probe moves, the
driver must move with it, so the test pins the two together by parsing the
Lua source instead of duplicating literals.
"""
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "qa"))

import dsepisode

LUA = os.path.join(
    os.path.dirname(__file__), "..", "qa", "probe_limcin.lua"
)


def _lua() -> str:
    with open(LUA, encoding="utf-8") as f:
        return f.read()


def test_word_addresses_match_probe():
    lua = _lua()
    m = re.search(
        r"local MODE, MENU, CLK = (0x[0-9A-Fa-f]+), (0x[0-9A-Fa-f]+), "
        r"(0x[0-9A-Fa-f]+)",
        lua,
    )
    assert m, "probe word declarations not found"
    assert dsepisode.MODE == int(m.group(1), 16)
    assert dsepisode.MENU == int(m.group(2), 16)
    assert dsepisode.CLK == int(m.group(3), 16)


def test_party_structs_and_bar_offset_match_probe():
    lua = _lua()
    m = re.search(r"local P = \{([^}]*)\}", lua)
    assert m, "party struct table not found"
    addrs = tuple(int(a, 16) for a in re.findall(r"0x[0-9A-Fa-f]+", m.group(1)))
    assert dsepisode.PARTY == addrs
    assert re.search(r"w8\(p \+ (0x[0-9A-Fa-f]+), 0xFF\)", lua), "bar write"
    off = int(re.search(r"w8\(p \+ (0x[0-9A-Fa-f]+), 0xFF\)", lua).group(1), 16)
    assert dsepisode.BAR_OFF == off


def test_menu_offsets_match_probe_frames():
    lua = _lua()
    m = re.search(
        r"f == opened \+ (\d+) or f == opened \+ (\d+) or f == opened \+ (\d+)\)"
        r" then\s*\n\s*pad\.setOverride\(B\.DOWN\)",
        lua,
    )
    assert m, "probe DOWN walk not found"
    assert tuple(int(g) for g in m.groups()) == dsepisode.DOWN_FRAMES
    # the probe taps circle twice in the menu phase: LIMIT row, then Braver
    confirms = re.findall(
        r"f == opened \+ (\d+) then\s*\n\s*pad\.setOverride\(B\.CIRCLE\)", lua
    )
    assert tuple(int(c) for c in confirms) == dsepisode.CONFIRM_FRAMES


def test_prologue_shape():
    # two Starts skip the credits (the skip input locks after the first);
    # from the title menu there is no credits to skip. The New Game hand
    # move + confirm are probe-verified in confirm_new_game, not a table.
    assert [k for _, k in dsepisode.prologue(False)] == [dsepisode.PAD_START] * 2
    assert dsepisode.prologue(True) == []

def test_menu_hand_static_gate(monkeypatch, tmp_path):
    # scrolling credits false-positive the hand bands and the gray SONY panel
    # false-positives hand+static; the static and sword gates must each
    # return None on their class and pass only the real title menu
    monkeypatch.setattr(dsepisode, "time", _FakeTime())
    gates = {"moves": True, "sword": True}
    monkeypatch.setattr(dsepisode.dsscreen, "frames_differ",
                        lambda a, b: gates["moves"])
    monkeypatch.setattr(dsepisode.dsscreen, "menu_sword", lambda p: gates["sword"])
    monkeypatch.setattr(dsepisode.dsscreen, "hand", lambda p: "new")
    p = tmp_path / "probe.png"
    bus = SimpleNamespace(shot=lambda path: None)
    assert dsepisode.menu_hand(bus, p) is None  # scrolling: not the menu
    gates["moves"] = False
    gates["sword"] = False
    assert dsepisode.menu_hand(bus, p) is None  # static but no blade: logo
    gates["sword"] = True
    assert dsepisode.menu_hand(bus, p) == "new"  # static + blade: the menu


def test_tap_alternates_injection_paths(monkeypatch):
    # both injection paths are session-flaky alone; alternating per tap means
    # a whole-session-dead path still lands on the other
    presses: list[tuple[str, int]] = []
    qt: list[object] = []
    monkeypatch.setattr(dsepisode, "_ALT", iter([0, 1, 0]))
    monkeypatch.setattr(dsepisode, "_MCP",
                        SimpleNamespace(press=lambda b, f: presses.append((b, f))))
    monkeypatch.setattr(dsepisode, "_HWND", 1)
    monkeypatch.setattr(dsepisode.dsinput, "foreground", lambda h: None)
    monkeypatch.setattr(dsepisode.dsinput, "press", lambda vk, ms: qt.append(vk))
    for _ in range(3):
        dsepisode.tap(dsepisode.PAD_START)
    frames = max(8, round(dsepisode.HOLD_MS * 60 / 1000))
    assert presses == [("start", frames), ("start", frames)]
    assert len(qt) == 1
    # keys with no MCP pad equivalent (TAB: the speed hotkey) stay on Qt
    monkeypatch.setattr(dsepisode, "_ALT", iter([0]))
    dsepisode.tap("TAB")
    assert len(qt) == 2


def test_confirm_new_game_verifies_before_launch(monkeypatch):
    # the hand must be verified on New Game before CIRCLE is tapped, and the
    # launch confirmed by the RAM mode word leaving the title's value: a
    # dropped circle retry, a landed launch reported once
    taps: list[str] = []
    hands = iter(["continue", "new"])
    modes = iter([dsepisode.TITLE_MODE, 0x0000])
    monkeypatch.setattr(dsepisode, "tap", lambda key, hold_ms=0: taps.append(key))
    monkeypatch.setattr(dsepisode, "menu_hand", lambda mcp, path: next(hands))
    mcp = SimpleNamespace(read_mem16=lambda addr: next(modes))
    monkeypatch.setattr(dsepisode, "time", _FakeTime())
    assert dsepisode.confirm_new_game(mcp, _Log(), Path("p.png"))
    assert taps == [dsepisode.PAD_UP, dsepisode.PAD_CIRCLE, dsepisode.PAD_CIRCLE]


class _Log:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, s: str) -> None:
        self.lines.append(s)


class _FakeTime:
    """Stand-in for the time module: monotonic() reads a controllable clock and
    sleep() advances it, so the deadline-driven pad gate runs instantly and
    deterministically in unit tests."""

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.now += s

class _WordBus:
    """Bus stand-in: yields queued pad words, then reads dead (0x0000)."""

    def __init__(self, words) -> None:
        self.words = words

    def read_mem(self, addr: int, size: int) -> bytes:
        try:
            return next(self.words)
        except StopIteration:
            return b"\x00\x00"

    def call(self, name: str, **args: object) -> dict:
        # pad_alive's MCP hold probes: no bus side effect in the fake
        return {}


def test_pad_alive_gate_gives_up_for_dead_pad(monkeypatch):
    # a dead-pad session must keep retrying until the deadline and then give
    # up: it must not hang, not report a live pad, and not declare defeat on
    # the first read (a merely-booting pad reads 0x0 for a while)
    monkeypatch.setattr(dsepisode, "time", _FakeTime())
    monkeypatch.setattr(dsepisode.dsinput, "_send", lambda vk, down: None)
    log = _Log()
    assert dsepisode.pad_alive(_WordBus(iter([])), log, seconds=3.0) is False
    # more than one probe: the gate must outlast a pad that is still booting
    assert sum("pad probe" in ln for ln in log.lines) >= 2


def test_pad_alive_gate_passes_when_word_goes_live(monkeypatch):
    # the pad word can read 0x0 while the game is still booting and then go
    # live; the gate must keep probing and pass the moment it lands
    monkeypatch.setattr(dsepisode, "time", _FakeTime())
    monkeypatch.setattr(dsepisode.dsinput, "_send", lambda vk, down: None)
    words = iter([b"\x00\x00", b"\x00\x00", b"\x00\x40"])
    assert dsepisode.pad_alive(_WordBus(words), _Log()) is True


def test_ff_taps_only_on_state_change(monkeypatch):
    # TAB is a toggle hotkey; ff() tracks the desired state so a repeated
    # call does not flip fast-forward back off
    taps: list[str] = []
    monkeypatch.setattr(dsepisode, "tap", lambda key, hold_ms=0: taps.append(key))
    monkeypatch.setattr(dsepisode, "time", _FakeTime())
    monkeypatch.setattr(dsepisode, "_FF_ON", False)
    dsepisode.ff(True)
    dsepisode.ff(True)  # already on: no second tap
    dsepisode.ff(False)
    assert taps == ["TAB", "TAB"]


def test_mcp_button_names_are_lowercase():
    # The MCP server silently ignores capitalized button names ("Up" never
    # landed a field-mode hold; "up" did, measured 2026-12-20). Pin every
    # name this driver can send to padmap's known-good lowercase set.
    import padmap

    assert set(dsepisode.VK_TO_MCP.values()) <= set(padmap.BUTTONS)
    import dsmcp

    assert set(dsmcp.BUTTONS.values()) <= set(padmap.BUTTONS)


def test_tap_hold_floors(monkeypatch):
    # Slot-screen voids measured 2026-12-20: MCP holds need >= 8 frames,
    # Qt keydowns need >= 200 ms, or the menu pad poll misses them.
    pressed = []
    monkeypatch.setattr(dsepisode, "_MCP",
                        SimpleNamespace(press=lambda b, f: pressed.append((b, f))))
    monkeypatch.setattr(dsepisode, "_ALT", iter([0, 1, 2]))
    dsepisode.tap(dsepisode.PAD_CIRCLE, 80)
    assert pressed == [("circle", 8)]
    monkeypatch.setattr(dsepisode, "_HWND", 1)
    monkeypatch.setattr(dsepisode.dsinput, "foreground", lambda h: None)
    monkeypatch.setattr(dsepisode.dsinput, "press",
                        lambda vk, ms: pressed.append((vk, ms)))
    dsepisode.tap(dsepisode.PAD_CIRCLE, 80)
    assert pressed[-1] == (dsepisode.dsinput.VK["L"], 200)
