r"""Raise the per-entity damage limit in `BATTLE/BATINI.X`.

The ARMs Damage Limit Break BATINI half that the CTBplus archive omits (ffvii
docs/re/atb.md). Reference: SymphoniC's PAL Damage Break patch diffed against a clean
PAL BATINI.X changes exactly two instructions - `ori $v0,$zero,9999` -> 32000, the
value stored at `0x16($a1)` (the per-entity damage limit) by the routine setting up
each battle entity.

USA/SAC BATINI.X has the same instructions at the same offsets on all three discs
(byte-identical, sha1 7e0d62ce3b02). Only 0x1998 is functional (0x1994 sits in a jump
delay slot), but the reference patches both, so we do too - and nothing else.

usage: python3 -X utf8 tools/dmgcap.py [limit]  # writes work/dmg/batini_<limit>.X
"""

import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "psxkit"))
from psxkit import codecs

SRC = "work/sac_tree_d1/BATTLE/BATINI.X"
SITES = (0x1994, 0x1998)
OLD = 9999
DECOMP = 10164  # BATINI.X member size; its container is level-6 gzip (XFL=00/OS=00)


def patch(raw_module: bytes, limit: int) -> bytes:
    """On-disc BATINI container with the damage-limit immediates set to `limit`.

    Raises:
        ValueError: if the file is not a gzip container of the expected member size,
            or if either limit instruction is not the retail `ori $v0,$zero,9999`.
    """
    data, _scratch = codecs.read_container(raw_module)
    if len(data) != DECOMP:
        raise ValueError(f"member inflates to {len(data)}, expected {DECOMP}")
    patched = bytearray(data)
    for off in SITES:
        want = struct.pack("<HH", OLD, 0x3402)  # imm, ori $v0,$zero
        if patched[off : off + 4] != want:
            raise ValueError(
                f"{off:#x}: expected {want.hex()}, found {patched[off : off + 4].hex()}"
            )
        patched[off : off + 4] = struct.pack("<HH", limit, 0x3402)
    out = codecs.write_container(bytes(patched), 0, level=6)
    if codecs.read_container(out)[0] != bytes(patched):  # fidelity, both directions
        raise ValueError("recompressed member does not inflate back")
    return out


if __name__ == "__main__":
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 32000
    with open(SRC, "rb") as f:
        raw = f.read()
    if codecs.gzip_member(codecs.gunzip_member(raw[8:]), 6) != raw[8:]:
        raise SystemExit("recompression does NOT reproduce the retail member")
    print("recompression reproduces the retail member byte-for-byte")
    out = patch(raw, limit)
    path = f"work/dmg/batini_{limit}.X"
    with open(path, "wb") as fh:
        fh.write(out)
    decomp = codecs.gunzip_member(out[8:])
    for off in SITES:
        print(f"  {off:#06x}: {decomp[off : off + 4].hex()}")
    print(
        f"{path}: raw {len(out)} B (was {len(raw)}), decomp sha1 "
        f"{hashlib.sha1(decomp).hexdigest()[:12]}"
    )
