"""Unit tests for tools/ff7save.py against a synthetic PS1 FF7 save."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ff7save


def _build_save(prefix: bytes = b"") -> bytes:
    """Build a minimal self-consistent slot table, optionally prefixed."""
    size = 0x0B80
    data = bytearray(size)
    data[0x04] = 22  # lead level
    data[0x05] = 0  # lead portrait: Cloud
    data[0x20:0x24] = (0x1234).to_bytes(4, "little")  # preview gil
    data[0x4F8:0x4FB] = bytes([0, 1, 2])  # party: Cloud, Barret, Tifa
    data[0xB7C:0xB80] = (0x1234).to_bytes(4, "little")  # party gil
    for i in range(9):
        data[0x54 + i * 132 + 1] = 22
    cloud = 0x54
    data[cloud + 0x0E] = 4  # limit level
    data[cloud + 0x0F] = 0xFF  # limit bar full
    data[cloud + 0x40 : cloud + 0x44] = bytes([0x51, 100, 0, 0])  # Bahamut
    tifa = 0x54 + 2 * 132
    data[tifa + 0x40 : tifa + 0x44] = bytes([0x4B, 0, 0, 0])  # Shiva
    data[0x77C : 0x780] = bytes([0x4C, 7, 0, 0])  # stock: Ifrit
    for offset in range(0x780, 0x77C + 200 * 4, 4):
        data[offset : offset + 4] = bytes([0xFF, 0, 0, 0])
    return prefix + bytes(data)


def test_fix_checksum_roundtrip_and_detects_edit() -> None:
    slot = bytearray(ff7save._SLOT_DATA_SIZE)
    slot[0x54 + 1] = 22  # Cloud level (find_slot_base level check)
    slot[0x20:0x24] = (0x1234).to_bytes(4, "little")
    slot[0xB7C:0xB80] = (0x1234).to_bytes(4, "little")
    for i in range(9):
        slot[0x54 + i * 132 + 1] = 22
    fixed = ff7save.fix_checksum(bytes(slot), base=0)
    assert ff7save._u16(fixed, 0) == ff7save.slot_checksum(fixed)
    assert fixed[2:4] == b"\x00\x00"
    edited = bytearray(fixed)
    edited[0x54 + 0x40] = 0x4D  # equip Ramuh
    assert ff7save._u16(bytes(edited), 0) != ff7save.slot_checksum(bytes(edited))
    assert ff7save.fix_checksum(bytes(edited), base=0) != bytes(edited)
    # Base auto-location on a header-prefixed export.
    assert ff7save.fix_checksum(b"\x00" * 0x200 + fixed) == b"\x00" * 0x200 + fixed


def test_parse_finds_prefix_base_and_materia() -> None:
    prefix = bytes([0x7E]) * 128  # rejects base 0 via level/portrait checks
    save = ff7save.parse_save(_build_save(prefix))
    assert save["base"] == 128
    assert save["gil"] == 0x1234
    assert save["party"] == ["Cloud", "Barret", "Tifa"]
    cloud = save["characters"][0]
    assert cloud["level"] == 22
    assert cloud["limit_level"] == 4
    assert cloud["limit_bar"] == 0xFF
    assert cloud["equipped"][0] == (0x51, 100)
    lines = ff7save.find_materia(save, "bahamut")
    assert any("Cloud slot 0" in line and "100 AP" in line for line in lines)
    assert any("Tifa" in line for line in ff7save.find_materia(save, "0x4b"))
    assert any("stock x1" in line for line in ff7save.find_materia(save, "ifrit"))
    assert ff7save.find_materia(save, "nope") == []


def test_parse_without_prefix() -> None:
    save = ff7save.parse_save(_build_save())
    assert save["base"] == 0
    assert save["characters"][0]["equipped"][0] == (0x51, 100)


def test_slot_base_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        ff7save.find_slot_base(bytes(4096))