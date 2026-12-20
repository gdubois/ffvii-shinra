"""Unit tests for the DuckStation episode driver in tools/qa/dsepisode.py.

The driver's recipe constants are copied from tools/qa/probe_limcin.lua (the
PCSX-Redux probe that validated the episode class). If the probe moves, the
driver must move with it, so the test pins the two together by parsing the
Lua source instead of duplicating literals.
"""
import os
import re
import sys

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
    # run() then waits on the menu word before the up/confirm pair, which
    # moves the hand off Continue onto New Game and circle confirms it
    skips_f, conf_f = dsepisode.prologue(False)
    skips_m, conf_m = dsepisode.prologue(True)
    assert [k for _, k in skips_f] == [dsepisode.PAD_START] * 2
    assert skips_m == []  # from the title menu there is no credits to skip
    assert conf_f == conf_m  # same hand move + confirm either way
    full = [k for _, k in skips_f + conf_f]
    assert full.count(dsepisode.PAD_CIRCLE) == 1  # New Game confirm
    assert full.count(dsepisode.PAD_UP) == 1
    assert dsepisode.PAD_DOWN not in full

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
