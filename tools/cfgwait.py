r"""Wait-by-default for a new game: the boot exe's config-default writer.

The config word 0x8009D7BE (guest) carries the ATB mode in bits 6-7; the battle
ATB mode word 0x800F7DAA is derived from it at battle init, and SAC gates its
Wait behaviour on the mode being exactly 2. A new game initializes the config
word in the boot exe (SCUS_941.NN, PS-X EXE loaded at 0x80010000): the function
at 0x80026258 runs `ori $v0, $zero, 0x41` (bits 6-7 = 01 = Recommended) and
stores it with `sh $v0, -0x2842($at)` at 0x800262B4. Caught by a RAM write
watchpoint on a headless new game (frame 4502, value 0x0041; docs/history.md).

So no image-level gate can deliver Wait by default: a new game's mode never
reaches an even value for tools/atb_port.py's widened gates to see. Patch the
immediate to 0x81 - bits 6-7 = 10 = Wait, bit 0 (the only other bit set) kept -
and a new game starts on Wait. Existing saves and the Options -> ATB mode
toggle (which writes the word itself) are untouched.
"""

import glob
import os

TEXT = 0x80010000  # PS-X EXE text load address
HEADER = 0x800  # exe header size; text starts at file offset 0x800
ORIG = 0x8002629C  # ori $v0, $zero, 0x41 - the default's value source
RETAIL = bytes.fromhex("41000234")
DEFAULT = bytes.fromhex("81000234")  # ori $v0, $zero, 0x81 = Wait
STORE = 0x800262B4  # sh $v0, -0x2842($at) - the store the watch caught
STORE_RETAIL = bytes.fromhex("bed722a4")


def find(tree: str) -> str:
    """The disc's boot exe in an unpacked tree: SCUS_941.NN, one per disc."""
    hits = sorted(glob.glob(os.path.join(tree, "SCUS_941.*")))
    assert len(hits) == 1, f"{tree}: expected one boot exe, got {hits}"
    return hits[0]


def file_offset(ram: int) -> int:
    """Guest RAM address -> byte offset in the exe image."""
    return HEADER + (ram - TEXT)


def patch(exe: bytes) -> bytes:
    """SAC exe -> the shipped exe: a new game's config default is Wait."""
    off = file_offset(ORIG)
    assert exe[off : off + 4] == RETAIL, (
        f"{ORIG:#x} is not the retail ori: {exe[off : off + 4].hex()}"
    )
    off = file_offset(STORE)
    assert exe[off : off + 4] == STORE_RETAIL, (
        f"{STORE:#x} is not the retail sh: {exe[off : off + 4].hex()}"
    )
    out = bytearray(exe)
    out[file_offset(ORIG) : file_offset(ORIG) + 4] = DEFAULT
    return bytes(out)