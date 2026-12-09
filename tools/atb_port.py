"""The four engine edits the shipped images carry, over the SAC `BATTLE.X` base.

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

3. Menu-hold mode gate (0x3870). SAC gates its menu-hold pause on the battle ATB mode word
   (0x800F7DAA) being exactly 2 (Wait). The retail test `bne mode, 2` becomes `andi mode, 1` +
   `bnez`, so the pause fires for every EVEN mode while Recommended/Active (odd) still skip.
   This widens the gate but does not deliver Wait-by-default: a new game's mode is 1
   (Recommended, the boot exe's config default), odd, so it skips this gate. The Wait-by-default
   is the boot exe's - `tools/cfgwait.py` (v1.6.1) flips the config default 0x41 -> 0x81 so a
   new game's mode is 2 from the first battle. Config word and Options -> ATB mode toggle
   untouched. (docs/status.md.)

4. Limits/counters pause the clock (0x32C0). SAC's native "ATB animation pause check" queues
   a pause only for normal attacks (type 6); limits (type 5) and counters fall through and
   never stop the clock - the "limits and counters keep running for minutes" complaint. This
   ports the CTB Wait Plus module's rewrite of the function, the module's own bytes from
   work/atb_module/BATTLE.X: type 6 queues as before, type 5 (a limit) queues, and any other
   type (a counter) queues unless a pause is already active - it reads the pause-state word
   0x800F39E0 first. The module keeps the function's `beqz mode, skip` opening gate; here it
   is nopped so the queuing runs for every mode, which is what makes Wait the default end to
   end and subsumes the old standalone 0x32CC gate nop. (docs/history.md.)

The module's second pause hunk - inside the menu-hold function 0x3868, at 0x3888..0x38A4 - is
deliberately NOT ported: edits 1 and 3 already give the menu-hold pause with SAC's native
rules, and that is the behavior the user-validated build carries. The whole-module merge stays
retired (black-stalls at the first battle load on SAC's battle assets, docs/history.md
2026-12-08). The module's layout tables (0x47D50+) and the unresolved semantic candidates
(0x28CC, 0x22FA4) are likewise left out; see work/atb_triage.py for the full retail/SAC/module
hunk classification.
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


# Edit 3 - menu-hold mode gate: the menu-hold pause's mode test, at 0x3870/0x3874.
# SAC ships `ori $v0, $zero, 2` + `bne $v1, $v0, 0x800a38b0`: the pause fires only when the
# battle ATB mode word is exactly 2 (Wait). Patched to `andi $v0, $v1, 1` + `bne $v0, $zero,
# 0x800a38b0`: the pause fires for every EVEN mode while Recommended 1 / Active 3 (odd) still
# skip. This widens the gate but does not deliver Wait-by-default: a new game's mode is 1
# (Recommended, the boot exe's config default), odd, so it skips this gate; the Wait default is
# `tools/cfgwait.py` flipping the exe's config default 0x41 -> 0x81 (v1.6.1). Config/toggle
# untouched.
GATE_OFFSET = 0x3870
GATE_RETAIL = bytes.fromhex("020002340e006214")
GATE_DEFAULT = bytes.fromhex("010062300e004014")

# Edit 4 - limits/counters pause the clock: the CTB Wait Plus pause-rule hunk, a whole-function
# rewrite of the "ATB animation pause check" at 0x32C0 (148 bytes). SAC ships the retail body,
# which queues a pause only for normal attacks (type 6). The replacement is the module's own
# bytes (work/atb_module/BATTLE.X): type 6 queues as before, type 5 (limit) queues, and any
# other type (counter) queues unless a pause is already active (it reads 0x800F39E0 first).
# The module's `beqz mode, skip` opening gate at 0x32CC is nopped in PAUSE_CT so the queuing
# runs for every mode - the Wait-by-default for this function, subsuming the old standalone
# 0x32CC gate nop. The nopped gate's delay slot (`sw $ra, 0x10($sp)`) still executes.
PAUSE_OFFSET = 0x32C0
PAUSE_LEN = 0x94
PAUSE_RETAIL = bytes.fromhex(
    "0f80023caa7d4294e8ffbd271d0040101000bfaf12008010060002340f80033cba7d6394000000001600621400000000"
    "0f80033c9a6b63900f80023ca16b4290000000000200621001000734030007342120000021280000cf8c020807000634"
    "fe8d020cffff04240600401021200000212800000700063421380000959c020c000000001000bf8f1800bd270800e003"
    "00000000"
)
PAUSE_CT = bytes.fromhex(
    "0f80013caa7d2594e8ffbd27000000001000bfaf19008010ba7d23940600023408006210050002340200621402000434"
    "09008510e039228c00000000010042300a0040149a6b2390a16b22900000000002006210010007340300073421200000"
    "21280000959c020c070006341000bf8f1800bd270800e00300000000fe8d020cffff0424f9ff401000000000c78c0208"
    "21380000"
)


def patch_engine(sac: bytes) -> bytes:
    """SAC engine -> the shipped engine: the Wait fix, the timer/Haste hunk, the
    Wait-by-default gate, and the limits/counters pause hunk.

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
    if out[PAUSE_OFFSET : PAUSE_OFFSET + PAUSE_LEN] != PAUSE_RETAIL:
        raise ValueError(
            f"pause-check function at {PAUSE_OFFSET:#x} is not the retail bytes "
            f"(expected {PAUSE_RETAIL.hex()}, "
            f"found {out[PAUSE_OFFSET : PAUSE_OFFSET + PAUSE_LEN].hex()})"
        )
    out[PAUSE_OFFSET : PAUSE_OFFSET + PAUSE_LEN] = PAUSE_CT
    return bytes(out)