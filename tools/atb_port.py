"""The three engine edits the shipped images carry, over the SAC `BATTLE.X` base.

`patch_engine` is the single source of truth shared by the build (`tools/sac_atb.py`) and
the image gate (`tools/verify_final.py`), so the two can never drift. Each edit asserts the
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

3. Wait-by-default: both mode gates (0x32CC, 0x3870). SAC gates its Wait behavior on the
   battle ATB mode word (0x800F7DAA) being exactly 2 (Wait); a new game leaves it unset (0),
   so the player has to pick Wait by hand. Two retail tests change:
   - 0x3870, the menu-hold pause's gate: `bne mode, 2` becomes `andi mode, 1` + `bnez`, so
     the pause fires for every EVEN mode - unset AND Wait - while Recommended/Active (odd)
     still skip.
   - 0x32CC, the animation-pause check's gate: SAC's native "ATB animation pause check"
     (the module asm's name for the function) opens with `beqz mode, skip`; nopped, unset
     mode runs SAC's own native rule exactly like every other mode does.
   A new game then behaves as Wait end to end; the config word and the Options -> ATB mode
   toggle are untouched (Recommended still skips both gates). (docs/history.md, v1.6.1.)

The module's pause-rule hunks (the rewrites inside 0x32C0 / 0x3868) are deliberately NOT
ported: they are the stall-adjacent mod block whose wait wiring is inert on SAC's layout.
Edits 1 and 3 give the menu-hold pause and the Wait default with SAC's own native rules
instead - edit 3 flips the mode gates inside those two functions but keeps their bodies.
The whole-module merge stays retired (black-stalls at the first battle load on SAC's battle
assets, docs/history.md 2026-12-08). The module's layout tables (0x47D50+) and the
unresolved semantic candidates (0x28CC, 0x22FA4) are likewise left out; see
work/atb_triage.py for the full retail/SAC/module hunk classification.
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


# Edit 3 - Wait-by-default gate: the menu-hold pause's mode test, at 0x3870/0x3874.
# SAC ships `ori $v0, $zero, 2` + `bne $v1, $v0, 0x800a38b0`: the pause fires only when the
# battle ATB mode word is exactly 2 (Wait). A new game has the word unset (0), so the player
# must pick Wait by hand. Patched to `andi $v0, $v1, 1` + `bne $v0, $zero, 0x800a38b0`: the
# pause fires for every EVEN mode - unset 0 and Wait 2 - while Recommended 1 / Active 3 (odd)
# still skip. A new game then defaults to Wait; the config and the Options toggle are untouched.
GATE_OFFSET = 0x3870
GATE_RETAIL = bytes.fromhex("020002340e006214")
GATE_DEFAULT = bytes.fromhex("010062300e004014")

# Edit 3, second site - the animation-pause check's mode gate at 0x32CC. SAC's native
# "ATB animation pause check" opens `lhu mode` + `beqz $v0, 0x800a3344` (skip the check
# when the mode word is unset); nopped, unset mode runs the check exactly like
# Recommended/Wait/Active do. Same-size rewrite; the nopped branch's delay slot
# (`sw $ra, 0x10($sp)`) still executes, so the frame save is intact.
ANIM_OFFSET = 0x32CC
ANIM_RETAIL = bytes.fromhex("1d004010")  # beqz $v0, +0x74 -> function epilogue
ANIM_NOP = bytes.fromhex("00000000")


def patch_engine(sac: bytes) -> bytes:
    """SAC engine -> the shipped engine: the Wait fix, the timer/Haste hunk, the Wait gates.

    Raises:
        ValueError: if any edit site is not at the expected retail bytes.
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
    if out[GATE_OFFSET : GATE_OFFSET + len(GATE_RETAIL)] != GATE_RETAIL:
        raise ValueError(
            f"Wait-by-default gate at {GATE_OFFSET:#x} is not the retail mode==2 test "
            f"(expected {GATE_RETAIL.hex()}, "
            f"found {out[GATE_OFFSET : GATE_OFFSET + len(GATE_RETAIL)].hex()})"
        )
    out[GATE_OFFSET : GATE_OFFSET + len(GATE_DEFAULT)] = GATE_DEFAULT
    if out[ANIM_OFFSET : ANIM_OFFSET + len(ANIM_RETAIL)] != ANIM_RETAIL:
        raise ValueError(
            f"animation-pause mode gate at {ANIM_OFFSET:#x} is not the retail beqz skip "
            f"(expected {ANIM_RETAIL.hex()}, "
            f"found {out[ANIM_OFFSET : ANIM_OFFSET + len(ANIM_RETAIL)].hex()})"
        )
    out[ANIM_OFFSET : ANIM_OFFSET + len(ANIM_NOP)] = ANIM_NOP
    return bytes(out)