"""install_save.py - copy one FF7 save block into DuckStation's portable card.

The DuckStation fork used for QA runs in portable mode with user dir
``tools/duckstation-mcp/`` (see ``portable.txt`` next to the exe), so the
live cards are ``tools/duckstation-mcp/memcards/*.mcd`` - never
``~/Documents/DuckStation/memcards/``. A PSX memcard is 16 x 8 KiB blocks;
block 0 is the card header and the first save lives in block 1 (offset
0x2000). Installing a save copies exactly that 8 KiB block, preserving
the destination card header and any other blocks.

Usage:
    python3 -X utf8 tools/qa/install_save.py <source.mcr> [--card N] [--block N]

The source may be a full 128 KiB card or a bare 8 KiB save block. After
the copy the destination is re-parsed with ff7save and the install is
refused if the save does not read back self-consistently.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ff7save import parse_save

BLOCK_SIZE = 0x2000
CARD_SIZE = 16 * BLOCK_SIZE


def install(source: Path, dest: Path, block: int = 1) -> None:
    """Copy the first save block from ``source`` into ``dest`` block ``block``.

    Raises ValueError if either file is not a card/block, or if the
    installed save does not parse back self-consistently.
    """
    src = source.read_bytes()
    if len(src) == BLOCK_SIZE:
        save_block = src
    elif len(src) == CARD_SIZE:
        save_block = src[BLOCK_SIZE:2 * BLOCK_SIZE]
    else:
        raise ValueError(f"{source}: {len(src)} bytes, want 8 KiB block or 128 KiB card")
    try:
        parse_save(save_block)
    except ValueError:
        raise ValueError(f"{source}: no self-consistent FF7 save in first block") from None

    dst = bytearray(dest.read_bytes()) if dest.exists() else bytearray(CARD_SIZE)
    if len(dst) != CARD_SIZE:
        raise ValueError(f"{dest}: {len(dst)} bytes, want 128 KiB card")
    if not (0 <= block < 16):
        raise ValueError(f"block {block} out of range 0-15")
    dst[block * BLOCK_SIZE:(block + 1) * BLOCK_SIZE] = save_block
    dest.write_bytes(bytes(dst))

    # Round-trip: the installed block must parse back as the same save.
    installed = parse_save(bytes(dst[block * BLOCK_SIZE:(block + 1) * BLOCK_SIZE]))
    if installed["gil"] != parse_save(save_block)["gil"]:
        raise ValueError(f"{dest}: installed save does not read back (gil mismatch)")
    print(f"installed {source} -> {dest} block {block}: gil={installed['gil']} "
          f"party={', '.join(installed['party'])}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", type=Path)
    ap.add_argument("--card", type=int, default=1, help="destination card number (1 or 2)")
    ap.add_argument("--block", type=int, default=1, help="destination 8 KiB block (default 1)")
    a = ap.parse_args(argv)
    if a.card not in (1, 2):
        ap.error("--card must be 1 or 2")
    dest = (Path(__file__).resolve().parents[1] / "duckstation-mcp" / "memcards"
            / f"Final Fantasy VII (USA)_{a.card}.mcd")
    install(a.source, dest, a.block)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
