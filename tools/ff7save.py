"""Parser for Final Fantasy VII (PS1) memory-card save files.

The save is one 8 KB block: a 512-byte PSX header followed by the slot
table. Exports taken through DuckStation's MCP server may carry a
leading pad and/or a PSX header, so the slot base is located by
scanning every offset and validating the slot's own consistency
(all character levels in range, preview gil equals party gil).

Layout reference: wiki.ffrtt.ru "FF7/Savemap" (PS1 header 512 bytes,
checksum at 0x200; character records 132 bytes each; materia instances
are a 1-byte id plus 24-bit AP).

Usage:
    python3 -X utf8 tools/ff7save.py <save.bin> [--json] [--find NAME]
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import TypedDict

CHARACTER_NAMES: tuple[str, ...] = (
    "Cloud",
    "Barret",
    "Tifa",
    "Aeris",
    "Red XIII",
    "Yuffie",
    "Cait Sith",
    "Vincent",
    "Cid",
)

MATERIA_NAMES: dict[int, str] = {
    0x00: "MP Plus",
    0x01: "HP Plus",
    0x02: "Speed Plus",
    0x03: "Magic Plus",
    0x04: "Luck Plus",
    0x05: "EXP Plus",
    0x06: "Gil Plus",
    0x07: "Enemy Away",
    0x08: "Enemy Lure",
    0x09: "Chocobo Lure",
    0x0A: "Pre-emptive",
    0x0B: "Long Range",
    0x0C: "Mega All",
    0x0D: "Counter Attack",
    0x0E: "Slash-All",
    0x0F: "Double Cut",
    0x10: "Cover",
    0x11: "Underwater",
    0x12: "HP<->MP",
    0x13: "W-Magic",
    0x14: "W-Summon",
    0x15: "W-Item",
    0x17: "All",
    0x18: "Counter",
    0x19: "Magic Counter",
    0x1A: "MP Turbo",
    0x1B: "MP Absorb",
    0x1C: "HP Absorb",
    0x1D: "Elemental",
    0x1E: "Added Effect",
    0x1F: "Sneak Attack",
    0x20: "Final Attack",
    0x21: "Added Cut",
    0x22: "Steal As Well",
    0x23: "Quadra Magic",
    0x24: "Steal",
    0x25: "Sense",
    0x27: "Throw",
    0x28: "Morph",
    0x29: "Deathblow",
    0x2A: "Manipulate",
    0x2B: "Mime",
    0x2C: "Enemy Skill",
    0x30: "Master Command",
    0x31: "Fire",
    0x32: "Ice",
    0x33: "Earth",
    0x34: "Lightning",
    0x35: "Restore",
    0x36: "Heal",
    0x37: "Revive",
    0x38: "Seal",
    0x39: "Mystify",
    0x3A: "Transform",
    0x3B: "Exit",
    0x3C: "Poison",
    0x3D: "Demi",
    0x3E: "Barrier",
    0x40: "Comet",
    0x41: "Time",
    0x44: "Destruct",
    0x45: "Contain",
    0x46: "FullCure",
    0x47: "Shield",
    0x48: "Ultima",
    0x49: "Master Magic",
    0x4A: "Choco/Mog",
    0x4B: "Shiva",
    0x4C: "Ifrit",
    0x4D: "Ramuh",
    0x4E: "Titan",
    0x4F: "Odin",
    0x50: "Leviathan",
    0x51: "Bahamut",
    0x52: "Kujata",
    0x53: "Alexander",
    0x54: "Phoenix",
    0x55: "Neo Bahamut",
    0x56: "Hades",
    0x57: "Typhoon",
    0x58: "Bahamut ZERO",
    0x59: "Knights of Round",
    0x5A: "Master Summon",
    0xFF: "Empty",
}

SUMMON_IDS: frozenset[int] = frozenset(range(0x4A, 0x5B))

class Character(TypedDict):
    """One character record's fields used by QA summaries."""

    name: str
    level: int
    limit_level: int
    limit_bar: int
    learned_limits: int
    equipped: list[tuple[int, int]]


class Save(TypedDict):
    """Parsed slot table of one FF7 save file."""

    base: int
    gil: int
    party: list[str]
    characters: list[Character]
    stock: list[tuple[int, int]]


_RECORD_BASE = 0x0054
_RECORD_SIZE = 132
_PARTY_OFF = 0x04F8
_STOCK_OFF = 0x077C
_STOCK_COUNT = 200
_GIL_PREVIEW_OFF = 0x0020
_GIL_PARTY_OFF = 0x0B7C
_SLOT_DATA_SIZE = 4340  # save-slot data after the 512-byte PSX header


def _u16(data: bytes, offset: int) -> int:
    """Read a little-endian unsigned 16-bit integer."""
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    """Read a little-endian unsigned 32-bit integer."""
    return struct.unpack_from("<I", data, offset)[0]


def _materia_slot(data: bytes, offset: int) -> tuple[int, int]:
    """Read one materia instance: id byte then 24-bit little-endian AP."""
    materia_id = data[offset]
    ap = int.from_bytes(data[offset + 1 : offset + 4], "little")
    return materia_id, ap


def find_slot_base(data: bytes) -> int:
    """Locate the start of the slot table inside a save export.

    Args:
        data: Raw bytes of an exported memory-card file (slot table may be
            preceded by export padding or a PSX header).

    Returns:
        Byte offset where the slot table begins.

    Raises:
        ValueError: If no offset yields a self-consistent slot.
    """
    for base in range(len(data) - (_STOCK_OFF + _STOCK_COUNT * 4) + 1):
        levels_ok = all(
            1 <= data[base + _RECORD_BASE + i * _RECORD_SIZE + 1] <= 99
            for i in range(len(CHARACTER_NAMES))
        )
        if levels_ok and _u32(data, base + _GIL_PREVIEW_OFF) == _u32(
            data, base + _GIL_PARTY_OFF
        ):
            return base
    raise ValueError("no self-consistent FF7 save slot in file")


def slot_checksum(slot_data: bytes) -> int:
    """CRC-16/CCITT (poly 0x1021, init/xorout 0xFFFF) over slot_data[4:].

    The first 4 bytes of the slot data hold the checksum itself (u16 LE
    at +0, zero at +2); the game rejects the save as corrupted when it
    does not match. Algorithm per PyFF7 Save Format wiki (dziugo).
    """
    r = 0xFFFF
    for t in slot_data[4:_SLOT_DATA_SIZE]:
        r ^= t << 8
        for _ in range(8):
            r = ((r << 1) ^ 0x1021) if r & 0x8000 else r << 1
            r &= 0xFFFF
    return (r ^ 0xFFFF) & 0xFFFF


def fix_checksum(data: bytes, base: int | None = None) -> bytes:
    """Return `data` with the slot at `base` carrying a valid checksum.

    Args:
        data: Raw memory-card bytes (located by find_slot_base if `base`
            is not given).
    """
    if base is None:
        base = find_slot_base(data)
    out = bytearray(data)
    struct.pack_into("<H", out, base, slot_checksum(bytes(out[base:])))
    out[base + 2 : base + 4] = b"\x00\x00"
    return bytes(out)


def parse_save(data: bytes) -> Save:
    """Parse a PS1 FF7 save file into plain dicts.

    Args:
        data: Raw bytes of an exported memory-card file.

    Returns:
        Dict with keys: base, gil, party (character names), characters
        (per-record level, limit level, limit bar, learned limits, and
        equipped materia as id/ap pairs) and stock (id/ap pairs).

    Raises:
        ValueError: If the slot base cannot be located.
    """
    base = find_slot_base(data)
    characters: list[Character] = []
    for index in range(len(CHARACTER_NAMES)):
        record = base + _RECORD_BASE + index * _RECORD_SIZE
        equipped = [
            _materia_slot(data, record + slot_off)
            for slot_off in range(0x40, 0x7C + 1, 4)
        ]
        characters.append(
            Character(
                name=CHARACTER_NAMES[index],
                level=data[record + 0x01],
                limit_level=data[record + 0x0E],
                limit_bar=data[record + 0x0F],
                learned_limits=_u16(data, record + 0x22),
                equipped=equipped,
            )
        )
    stock = [
        _materia_slot(data, base + _STOCK_OFF + i * 4) for i in range(_STOCK_COUNT)
    ]
    party = [
        CHARACTER_NAMES[data[base + _PARTY_OFF + i]]
        if data[base + _PARTY_OFF + i] < len(CHARACTER_NAMES)
        else f"#{data[base + _PARTY_OFF + i]:02X}"
        for i in range(3)
    ]
    return Save(
        base=base,
        gil=_u32(data, base + _GIL_PARTY_OFF),
        party=party,
        characters=characters,
        stock=stock,
    )


def find_materia(save: Save, query: str) -> list[str]:
    """Describe every place a materia id or name appears in a save.

    Args:
        save: Output of :func:`parse_save`.
        query: Materia id as hex ("0x51"), decimal, or name fragment
            (case-insensitive, e.g. "bahamut").

    Returns:
        Human-readable lines; empty when the query matches nothing.
    """
    needle = query.strip().lower()
    lines: list[str] = []
    for character in save["characters"]:
        for slot_index, (materia_id, ap) in enumerate(character["equipped"]):
            if _matches(materia_id, needle):
                lines.append(
                    f"{character['name']} slot {slot_index}: "
                    f"{MATERIA_NAMES.get(materia_id, hex(materia_id))} "
                    f"(id {materia_id:#04x}, {ap} AP)"
                )
    counts: dict[int, int] = {}
    for materia_id, _ in save["stock"]:
        if materia_id != 0xFF and _matches(materia_id, needle):
            counts[materia_id] = counts.get(materia_id, 0) + 1
    for materia_id, count in sorted(counts.items()):
        lines.append(
            f"stock x{count}: {MATERIA_NAMES.get(materia_id, hex(materia_id))} "
            f"(id {materia_id:#04x})"
        )
    return lines


def _matches(materia_id: int, needle: str) -> bool:
    """True when the query names this materia id by hex, decimal or name."""
    if not needle:
        return False
    name = MATERIA_NAMES.get(materia_id, "").lower()
    try:
        if needle.startswith("0x"):
            return materia_id == int(needle, 16)
        return materia_id == int(needle)
    except ValueError:
        return needle in name


def main(argv: list[str] | None = None) -> int:
    """Parse save files named on the command line and print a summary.

    Args:
        argv: CLI arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code: 0 on success, 1 on a parse or usage error.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--find", metavar="QUERY", help="materia id or name")
    args = parser.parse_args(argv)

    reports: list[dict[str, object]] = []
    for path in args.paths:
        try:
            save = parse_save(path.read_bytes())
        except (OSError, ValueError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            return 1
        reports.append({**save, "path": str(path)})
        if args.find:
            for line in find_materia(save, args.find):
                print(line)
        if not args.json:
            print(
                f"{path}: gil={save['gil']} party={', '.join(save['party'])}"
            )
            for character in save["characters"]:
                equipped = [
                    MATERIA_NAMES.get(materia_id, hex(materia_id))
                    for materia_id, _ in character["equipped"]
                    if materia_id != 0xFF
                ]
                print(
                    f"  {character['name']:>9} lv{character['level']:<2} "
                    f"limit {character['limit_level']}/bar {character['limit_bar']:#04x} "
                    f"equipped: {', '.join(equipped) or '-'}"
                )
    if args.json:
        print(json.dumps(reports, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())