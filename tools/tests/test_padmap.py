"""Unit tests for tools/qa/padmap.py's window diff."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))

import padmap


def test_diff_window_reports_changed_halfwords_with_bits() -> None:
    idle = bytes([0x78, 0x2D, 0x00, 0x00, 0x08, 0x00])
    held = bytes([0x78, 0x2D, 0x10, 0x00, 0x08, 0x00])
    assert padmap.diff_window(idle, held, 0x80062C00) == [
        (0x80062C02, 0x0000, 0x0010)
    ]


def test_diff_window_ignores_odd_tail() -> None:
    assert padmap.diff_window(b"\x01\x00\x02", b"\x01\x00\x03", 0x0) == []