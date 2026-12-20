"""Unit tests for the DuckStation MCP driver in tools/qa/dsmcp.py.

The driver is network-bound, so the tests fake the transport and the two
gates (menu hand glyph, battle word) and pin the pure pieces: the route hold
conversion, the little-endian pad/scene word parse, and the cycle-until-
battle loop that makes the route movie-safe.
"""
import os
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "qa"))

import dsmcp


class FakeTime:
    def sleep(self, _seconds):
        pass

    def monotonic(self):
        return 0.0


class FakeMCP:
    """Records presses; read_mem16 flips to 2 once reads reach flips_at."""

    def __init__(self, flips_at=None):
        self.presses: list[str] = []
        self.reads = 0
        self.flips_at = flips_at

    def press(self, button, frames=6):
        self.presses.append(button)

    def read_mem16(self, addr):
        self.reads += 1
        return 2 if self.flips_at is not None and self.reads >= self.flips_at else 0

    def shot(self, path):
        return path


def test_frames_for_matches_route_notation():
    assert dsmcp.frames_for(6) == 6
    assert dsmcp.frames_for(80) == 80
    assert dsmcp.frames_for(200) == 12
    assert dsmcp.frames_for(4000) == 240


def test_read_mem_parses_hex_response():
    mcp = mock.Mock()
    mcp.call.return_value = {"data": "0200"}
    assert dsmcp.MCP.read_mem(mcp, dsmcp.BATTLE_WORD, 2) == b"\x02\x00"
    mcp.call.assert_called_once_with(
        "read_memory", address=f"0x{dsmcp.BATTLE_WORD:08X}", size=2)


def test_read_mem16_is_little_endian_halfword():
    mcp = mock.Mock()
    mcp.read_mem.return_value = b"\x02\x00"
    assert dsmcp.MCP.read_mem16(mcp, dsmcp.BATTLE_WORD) == 2
    mcp.read_mem.assert_called_once_with(dsmcp.BATTLE_WORD, 2)


def test_write_mem_sends_lowercase_hex():
    mcp = mock.Mock()
    dsmcp.MCP.write_mem(mcp, 0x8009C747, b"\xff")
    mcp.call.assert_called_once_with(
        "write_memory", address="0x8009C747", data="ff")


def test_route_cycles_until_battle_word():
    mcp = FakeMCP(flips_at=3)
    with mock.patch.object(dsmcp, "time", FakeTime()):
        assert dsmcp.route_to_battle(mcp) is True
    assert mcp.presses, "route taps must fire before the word flips"


def test_route_gives_up_past_deadline():
    mcp = FakeMCP()
    with mock.patch.object(dsmcp, "time", FakeTime()):
        assert dsmcp.route_to_battle(mcp, deadline=-1.0) is False


def test_skip_credits_stops_on_menu_hand():
    mcp = FakeMCP()
    with mock.patch.object(dsmcp, "time", FakeTime()), \
            mock.patch.object(dsmcp.dsscreen, "hand", side_effect=[None, "continue"]), \
            mock.patch.object(dsmcp.dsscreen, "menu_sword", return_value=True):
        assert dsmcp.skip_credits(mcp, Path("work/qa_mcp")) == "continue"
    assert mcp.presses == [dsmcp.BUTTONS["start"], dsmcp.BUTTONS["start"]]


def test_confirm_moves_off_continue_then_confirms():
    mcp = FakeMCP()
    with mock.patch.object(dsmcp, "time", FakeTime()), \
            mock.patch.object(dsmcp.dsscreen, "scene", return_value="other"), \
            mock.patch.object(dsmcp.dsscreen, "hand", side_effect=["continue", None, None]):
        assert dsmcp.confirm_new_game(mcp, Path("work/qa_mcp")) is True
    assert mcp.presses == [dsmcp.BUTTONS["up"], dsmcp.BUTTONS["circle"]]


def test_confirm_bails_out_of_save_screen():
    mcp = FakeMCP()
    scenes = iter(["slot", "other", "other"])
    with mock.patch.object(dsmcp, "time", FakeTime()), \
            mock.patch.object(dsmcp.dsscreen, "scene", side_effect=lambda _: next(scenes)), \
            mock.patch.object(dsmcp.dsscreen, "hand", return_value=None):
        assert dsmcp.confirm_new_game(mcp, Path("work/qa_mcp")) is True
    assert mcp.presses == [dsmcp.BUTTONS["start"], dsmcp.BUTTONS["circle"]]