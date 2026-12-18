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


def test_pad_alive_gate_fails_fast(monkeypatch):
    # a dead-pad session must burn exactly `tries` probes, not the whole run
    sends: list[tuple[int, bool]] = []
    monkeypatch.setattr(
        dsepisode.dsinput, "_send", lambda vk, down: sends.append((vk, down))
    )
    monkeypatch.setattr(dsepisode.time, "sleep", lambda s: None)
    monkeypatch.setattr(
        dsepisode.dsgdb, "read_mem", lambda rsp, addr, n: b"\x00\x00"
    )
    log = _Log()
    assert dsepisode.pad_alive(None, log, tries=3) is False
    assert len(sends) == 6  # one press + release per probe
    assert any("pad probe 3" in ln for ln in log.lines)


def test_pad_alive_gate_passes_on_second_probe(monkeypatch):
    monkeypatch.setattr(dsepisode.dsinput, "_send", lambda vk, down: None)
    monkeypatch.setattr(dsepisode.time, "sleep", lambda s: None)
    words = iter([b"\x00\x00", b"\x00\x40"])
    monkeypatch.setattr(
        dsepisode.dsgdb, "read_mem", lambda rsp, addr, n: next(words)
    )
    assert dsepisode.pad_alive(None, _Log()) is True
