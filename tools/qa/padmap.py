"""Map a PS1 build's live pad word by pressing each button and diffing RAM.

The emulator-side controller state is observable, but the word the GAME
decodes lives at an address that differs between builds; a stale
constant silently voids every input assertion. This tool samples a RAM
window idle, then holds each button and reports which halfwords change
and which bits toggle, so the pad word (and its bit layout) can be
re-derived for any build.

Usage (DS MCP server running, game in a controllable scene):
    python3 -X utf8 tools/qa/padmap.py --start 0x80062C00 --end 0x80062D00
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dsmcp import MCP

BUTTONS: tuple[str, ...] = (
    "up",
    "down",
    "left",
    "right",
    "circle",
    "cross",
    "square",
    "triangle",
    "start",
    "select",
    "l1",
    "r1",
    "l2",
    "r2",
)


def diff_window(
    idle: bytes, held: bytes, start: int
) -> list[tuple[int, int, int]]:
    """Return halfwords that differ between two window samples.

    Args:
        idle: Window bytes while no button is held.
        held: Window bytes while one button is held.
        start: RAM address of the first window byte.

    Returns:
        List of (address, idle halfword, held halfword) for every
        halfword whose value changed, in window order.
    """
    changed: list[tuple[int, int, int]] = []
    for offset in range(0, len(idle) - 1, 2):
        idle_word = int.from_bytes(idle[offset : offset + 2], "little")
        held_word = int.from_bytes(held[offset : offset + 2], "little")
        if idle_word != held_word:
            changed.append((start + offset, idle_word, held_word))
    return changed


def sample_window(mcp: MCP, start: int, end: int) -> bytes:
    """Read one RAM window from the emulator in a single call."""
    data = mcp.call("read_memory", address=f"0x{start:08X}", size=end - start)
    return bytes.fromhex(str(data["data"]))


def main(argv: list[str] | None = None) -> int:
    """Press every button against a live session and report pad-word bits.

    Args:
        argv: CLI arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code: 0 on success, 2 when no button toggled any bit.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=lambda v: int(v, 0), default=0x80062C00)
    parser.add_argument("--end", type=lambda v: int(v, 0), default=0x80062D00)
    parser.add_argument(
        "--buttons", nargs="*", default=list(BUTTONS), help="button names"
    )
    args = parser.parse_args(argv)

    mcp = MCP()
    mcp.initialize()
    idle = sample_window(mcp, args.start, args.end)
    toggled_any = False
    for button in args.buttons:
        mcp.call("press_button", button=button, duration_frames=120)
        time.sleep(1.0)
        held = sample_window(mcp, args.start, args.end)
        mcp.call("release_button", button=button)
        time.sleep(0.3)
        for address, idle_word, held_word in diff_window(idle, held, args.start):
            toggled_any = True
            bits = idle_word ^ held_word
            print(
                f"{button:>8}: {address:#010x} {idle_word:#06x} -> "
                f"{held_word:#06x} bits {bits:#06x}"
            )
    if not toggled_any:
        print("no button toggled any bit in the window", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())