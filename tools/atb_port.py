r"""The two engine edits the shipped images carry, over the SAC `BATTLE.X` base.

`patch_engine` is the single source of truth shared by the build (`tools/sac_atb.py`) and
the image gate (`tools/verify_final.py`), so the two can never drift. Both edits assert the
SAC engine is at the expected retail bytes before writing, so a drifted base fails the build
instead of silently mis-patching.

1. CTB Wait menu-hold fix (0x1B4). SAC's native Wait-mode jump table (0x1B0) routes the main
   command menu (id 1) to the no-pause stub 0x800a38b0 while every submenu routes to the pause
   stub; entry 1 is retargeted to the pause stub 0x800a38ac so Wait freezes the battle clock on
   ANY open menu. One word, gated by SAC's own mode==2 check. (docs/history.md, v1.5.0.)

2. Timer/Haste hunk (0xEA04). The one part of RoSoDude's "Comprehensive ATB Enhancement"
   that ports cleanly onto SAC: self-contained register arithmetic that reads only the status
   word and the global Battle Speed modifier ($0x800F7DA6, loaded by the unchanged `lhu` at
   0xE9F8) - no layout tables, no pointers. It gives Haste a 1.5x (not 2x) timer speedup and
   scales the Death Sentence / Slow-numb timers with Battle Speed (4x / 1.34x / 0.79x on the
   three settings). Source: the mod's ATB_enhanced.asm, "Scale Death Sentence/Slow-numb with
   Battle Speed, nerf Haste"; module work/atb_module/BATTLE.X (CTBplus, sha1 85fdff594041).

The module's pause-rule hunks (0x32C0 / 0x3868) are deliberately NOT ported: they are the
stall-adjacent mod block whose wait wiring is inert on SAC's layout, and edit 1 already gives
the menu-hold pause this release wants. The whole-module merge stays retired (black-stalls at
the first battle load on SAC's battle assets, docs/history.md 2026-12-08). The module's layout
tables (0x47D50+) and the unresolved semantic candidates (0x28CC, 0x22FA4) are likewise left
out; see work/atb_triage.py for the full retail/SAC/module hunk classification.
"""

ENGINE = 342188  # BATTLE.X member size, all discs

# Edit 1 - CTB Wait menu-hold fix: Wait-mode jump-table entry 1 (the main command menu).
WAIT_ENTRY = 0x1B4
WAIT_NO_PAUSE = (0x800A38B0).to_bytes(4, "little")  # what SAC ships
WAIT_PAUSE = (0x800A38AC).to_bytes(4, "little")  # what it must become

# Edit 2 - timer/Haste hunk: (offset, retail bytes SAC must hold, replacement bytes).
# The rewritten words sit in the 0xE9F8..0xEA20 block, at 0xEA04/14/18/1C.
TIMER_OFFSET = 0xEA04
TIMER_RETAIL = bytes.fromhex("22001334409012000001223203004010440013344090120088001334")
TIMER_CT = bytes.fromhex("43981200409012000001223203004010439812002190530243981200")


def patch_engine(sac: bytes) -> bytes:
    """SAC engine -> the shipped engine: the Wait fix plus the timer/Haste hunk.

    Raises:
        ValueError: if either edit site is not at the expected retail bytes.
    """
    out = bytearray(sac)
    if out[WAIT_ENTRY : WAIT_ENTRY + 4] != WAIT_NO_PAUSE:
        raise ValueError(
            f"Wait-mode table entry 1 at {WAIT_ENTRY:#x} is not the no-pause stub "
            f"0x800a38b0 (found {out[WAIT_ENTRY : WAIT_ENTRY + 4].hex()})"
        )
    out[WAIT_ENTRY : WAIT_ENTRY + 4] = WAIT_PAUSE
    if out[TIMER_OFFSET : TIMER_OFFSET + len(TIMER_RETAIL)] != TIMER_RETAIL:
        raise ValueError(
            f"timer region at {TIMER_OFFSET:#x} is not the retail bytes "
            f"(expected {TIMER_RETAIL.hex()}, "
            f"found {out[TIMER_OFFSET : TIMER_OFFSET + len(TIMER_RETAIL)].hex()})"
        )
    out[TIMER_OFFSET : TIMER_OFFSET + len(TIMER_CT)] = TIMER_CT
    return bytes(out)