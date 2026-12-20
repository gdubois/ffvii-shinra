"""Edit 7 v2 - the L2 hold-to-accelerate hook, on the BATTLE.X episode gate.

The amplifier adds K extra counts to the cutscene clock word 0x80051568 per
frame while L2 is held during an episode (emode 0002 at the gate; the
beat-machine state reads 0 there - handler 0x800140F4 clears it pre-call). The
mechanism was validated externally by the CLOCKAMP data-poke test
(work/qa_clkamp_ctrl/_k2/_k6, 2026-12-17 measured): racing the clock word
shortens the limit episode from f~4800 to f~4424 (K=2), saturating at K=6.

Site (v1, 2026-12-15, PULLED): the boot-exe dispatcher store 0x8003D854.
Session 10 proved the dispatcher store never executes during an episode
(chord-hold, no-chord and control arms share an identical episode clk rate,
work/qa_hook4_chord/_injfix/_injfixctrl), so a hook there paces nothing: the
shipped shape was inert. Session 11 (2026-12-17) re-verified residency from
the existing mid-episode RAM dump instead of burning an emulator session:
the words at 0x800A1158 in work/qa_hook4_epdump/ram_dump.bin are byte-identical
to the engine file over the whole gate range, prologue included (0x27BDFFC8 /
0xAFBF0034 at 0x1158/0x1164 - session 3's record), and the episode-mode
halfword 0x8009C560 reads 2 mid-episode, the arm under which the EXE dispatch
loop calls the gate 0x800A1158 every frame (session 3 leg 1, session 10 item 6).
The gate is therefore a resident, per-frame, in-episode hook site; the clock
race it hosts is the validated CLOCKAMP lever.

Shape: the site is the gate prologue's first two instructions
(0x800A1158 addiu $sp,-0x38 / 0x800A115C sw $s0,0x10($sp)). The first is
replaced by `j CAVE` and the second by a nop (the jump's delay slot must not
run the store against the unadjusted frame); the cave replays both in order,
amplifies, and resumes at 0x800A1160. At function entry the caller's
argument registers ($v0/$v1/$a0-$a3) are live - the gate body consumes them
after the prologue - so the cave's scratch is $at/$t8/$t9 (caller-saved,
not argument registers) and it never writes the stack past the replayed
pair: the caller's frame and the saved registers survive.

Cave: engine offset 0x51E78 (guest 0x800F1E78), a 115-byte gap (offset
0x51E75) between live table rows around 0x52000. File-zero screening is not
enough: the hook-free episode dumps (work/qa_reldump, frames 2000/3000/5000)
show the game writing its own data into the old span 0x800D1D2C (48 of 64
bytes nonzero at frame 2000) - a cave built there is clobbered before the
episode and every hooked shape froze on the corrupted code (2026-12-17
qa_gate_v12-v16 bisect: cave-only with the site untouched also froze, the
leftover bytes poison the game's table). The new span is zero in the engine
image AND in all three hook-free dumps (pre/mid/post episode) and census-
clean (psxkit.cave.validate, little-endian, the word order these file
images use). Per-build screening (probe_cavewatch / the GV span sum over
the claimed span) is required before this shape ships.
"""
import struct

BASE = 0x800A0000  # BATTLE.X load address in RAM
ENGINE = 342188  # BATTLE.X member size, all discs

SITE = 0x800A1158  # gate prologue: addiu $sp, $sp, -0x38
SITE_RETAIL = bytes.fromhex("c8ffbd27")  # 0x27BDFFC8, little-endian
DELAY_RETAIL = bytes.fromhex("1000b0af")  # 0xAFB00010, little-endian: sw $s0, 0x10($sp)
RESUME = 0x800A1160  # move $s0, $zero: the first prologue word past the replayed pair
CLOCK = 0x80051568  # the cutscene clock word the episode advances per frame
STATE = 0x80095DD4  # beat-machine state: 0002 episode, 0004 transition, 0000 idle
EMODE = 0x8009C560  # episode-mode halfword: the EXE dispatch arm's own condition
# 2026-12-17: offset 0x51E78 inside the 115-byte gap (head 0x51E75) between
# live table rows near 0x52000. Zero in the engine image and in the three
# hook-free episode dumps (work/qa_reldump ram_f2000/f3000/f5000); census-
# clean. The former span 0x800D1D2C was file-zero but runtime-live (the
# game writes 48 bytes there before the episode) - see the module docstring.
CAVE = 0x800F1E78
CAVE_LEN = 104  # the span claimed in the cave map, bytes: code (88 with the
# counter diagnostic) plus the ENT/AMP counter words at CAVE+96/+100
K = 2  # extra clock counts per gate tick while the chord is held
PAD_WORD = 0x80062D78  # port-1 button halfword, per-frame, decoded active high
RAW_CHORD = 0x0001  # L2 (bit 0) in the decoded button halfword: L2 is N/A in
# battle and menu (official manual), so a single-button hold is inert to the
# game everywhere the episode gate can fire; R2 toggles the target cursor.
PURE_CHECK = False  # QA knob (v8 diagnostic): True builds the pure-replay cave
MIN_CHECK = False  # QA knob (v9 diagnostic): True builds the nop+return cave
PAD_CHECK = True  # QA knob (v5 diagnostic): False drops the chord gate from
# the cave - sac_atb --ffwd-skip-nopad. Isolates gate-fire from the pad word's
# value at gate time (work/qa_gate_v4: the chord reads 0003 at the frame
# boundary in-episode, yet clk stayed +1/frame).

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ANDI = lambda rt, rs, imm: ((0x0C << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_BEQ = lambda rs, rt: ((0x04 << 26) | (rs << 21) | (rt << 16))
_BNE = lambda rs, rt: ((0x05 << 26) | (rs << 21) | (rt << 16))
_J = lambda tgt: ((0x02 << 26) | ((tgt & 0x0FFFFFFF) >> 2))
_NOP = 0

SP, AT = 29, 1
S0 = 16  # the prologue's saved register: the delay slot stores it into the frame
T8, T9 = 24, 25  # amplifier scratch: caller-saved, NOT argument registers

# the replayed prologue pair and the amplifier, in emit order. Branch targets
# are resolved in a second pass (the SKIP label is only known at the end).
# v4 (2026-12-17): the episode guard reads the emode halfword 0x8009C560 -
# the dispatch arm's own condition - instead of the beat-machine state: the
# EXE per-frame handler 0x800140F4 stores 0x80095DD4 = 0 right before the
# gate call (session 10 item 6), so the state word reads 0 at gate time and
# a state==2 check can never pass (the v2/v3 shape was inert for this reason;
# the v3 diagnostic that counted gate entries froze at the first post-reload
# call - work/qa_gate_diag - implicating its data-word writes, not the guard).
# The dispatch loop only calls the gate in the emode==2 arm, so inside the
# cave emode reads 2: the check is a cheap double-guard, and the amplifier
# runs whenever the gate is called with the chord held (the CLOCKAMP lever,
# validated by direct poke: K=2 triples the clock-driven fraction).
# v5 fix (2026-12-17): _PLAN_EMODE's lui pairs with 0x800A, not 0x8009 -
# the 16-bit load offset is signed, so 0xC560 sign-extends to -0x3AA0 and
# the v4 pairing (lui 0x8009 + 0xC560) read 0x8008C560 instead of
# 0x8009C560: the guard saw garbage, always SKIPped, and the chord never
# fired (qa_gate_v4: pad 0003 in-episode with the hooked site loaded, yet
# clk +1.000/frame end to end and no EPEND). 0x800A0000 - 0x3AA0 =
# 0x8009C560, the emode word the dispatch arm tests.
# v5 diagnostic (2026-12-17): PAD_CHECK=False drops _PLAN_PAD - the gate-fire
# isolation build (sac_atb --ffwd-skip-nopad). If the nopad run amplifies, the
# gate is per-frame in-episode and the pad word's gate-time value was the
# blocker; if clk stays +1/frame, the gate site is not the per-frame pacer and
# the episode clk writer (session 10 item 4, still open) is the next door.
# v7 fix (2026-12-17): scratch moves off $v0/$v1 onto $t8/$t9. $v0/$v1 are
# the gate function's incoming argument registers: the prologue replay does
# not consume them and the body reads them after RESUME. Every v4-v6 shape
# clobbered $v1 on all paths (the guard's lhu ran before the branch), so the
# menu-close/limit-activation call ran the body on garbage arguments: the
# episode never ended (qa_gate_v4/v5/v6: state pinned at 0002 from the first
# in-episode frame, no EPEND, while the control completes at 4796) and clk
# never diverged. $t8/$t9 are caller-saved and not argument registers -
# ABI-safe callee scratch; the body initialises its temps before reading.
# v8 fix (2026-12-17): the freeze was never the scratch registers - the clean
# rerun of v6/v7 on their own builds (qa_gate_v8/v10) froze identically with
# pre-episode frames byte-identical to control. The v7 register move was
# necessary but not sufficient.
# v9 fix (2026-12-17): v8's "faithful replay" replayed the wrong word. The
# retail delay slot is `sw $s0, 0x10($sp)` (DELAY_RETAIL, 0xAFB00010, asserted
# by patch_engine); v8's plan put a clock read `lw $v0, 0x1568($v0)` in its
# place, so every gate call (a) skipped the prologue's s0 save - the body's
# epilogue then restores the CALLER's s0 from a stale frame slot, desyncing
# the dispatch loop - and (b) overwrote the incoming $v0 argument with the
# clock word. qa_gate_v8/v10/v11/v12 all froze identically: menu stuck open
# from f3576, phase word pinned at 2, EPEND nil against control's 4796, and
# the freeze survived even a pure-replay cave (qa_gate_v12) because the
# defect is in the replayed pair itself, not the guards. v9 replays the true
# delay slot: $v0 leaves the cave as the incoming argument, s0 lands in the
# frame exactly once, and the amplifier reads the clock on its own $at/$t8.
_PLAN_REPLAY = (
    (_ADDIU(SP, SP, -0x38), None),  # replay site word 1
    (_SW(S0, SP, 0x10), None),  # replay site word 2: the retail delay slot
)
_PLAN_EMODE = (
    (_LUI(AT, 0x800A), None),  # 0x800A0000 + signed 0xC560 = 0x8009C560
    (_LHU(T9, AT, 0xC560), None),  # episode-mode halfword (dispatch condition)
    (_ADDIU(T9, T9, -2), None),
    (_BNE(T9, 0), "SKIP"),  # not an episode: retail
)
_PLAN_PAD = (
    (_LUI(AT, 0x8006), None),
    (_LHU(T8, AT, 0x2D78), None),  # pad decoded halfword
    (_ANDI(T8, T8, RAW_CHORD), None),
    (_ADDIU(T8, T8, -RAW_CHORD), None),
    (_BNE(T8, 0), "SKIP"),  # L2 not held: retail
)
_PLAN_AMP = (
    (_LUI(AT, 0x8005), None),
    (_LW(T8, AT, 0x1568), None),
    (_ADDIU(T8, T8, K), None),
    (_SW(T8, AT, 0x1568), None),  # the amplified clock store
    (_J(RESUME), None),  # resume past the replayed pair; SKIP lands here
)
_CAVE_PLAN = _PLAN_REPLAY + _PLAN_EMODE + _PLAN_PAD + _PLAN_AMP
# v8 diagnostic (qa_gate_v12): pure replay - site pair + j RESUME, nothing else.
_CAVE_PLAN_PURE = _PLAN_REPLAY + ((_J(RESUME), None),)
# v9 diagnostic (qa_gate_v14): no replay at all - nops + j RESUME. If this
# completes, the gate never executes in-episode and the site word is being
# consumed as data/identity somewhere; if it freezes, the replay pair is toxic.
_CAVE_PLAN_MIN = ((_NOP, None),) * 15 + ((_J(RESUME), None),)
_CAVE_PLAN_NOPAD = _PLAN_REPLAY + _PLAN_EMODE + _PLAN_AMP
# v17/v20 diagnostic (2026-12-17): count gate entries (ENT = CAVE+96) and
# guard-passing calls (AMP = CAVE+100) into spare words past the plan, inside
# the claimed dead span: separates "gate never runs in-episode" (ENT stays 0)
# from "guards fail at gate time" (ENT climbs, AMP stays 0) from "amp runs
# but is invisible" (both climb). v19 measured ENT ~100 per 600 frames: the
# gate is beat-driven, not per-frame.
_CAVE_PLAN_COUNT = (
    (_LUI(AT, 0x800F), None),
    (_LW(T8, AT, 0x1EB8), None),  # ENT word: CAVE + 96 = 0x800F1EB8
    (_ADDIU(T8, T8, 1), None),
    (_SW(T8, AT, 0x1EB8), None),
) + _PLAN_REPLAY + _PLAN_EMODE + _PLAN_PAD + (
    (_LUI(AT, 0x800F), None),  # the pad guard clobbered AT: reload the span page
    (_LW(T9, AT, 0x1EBC), None),  # AMP word: CAVE + 100 = 0x800F1EBC
    (_ADDIU(T9, T9, 1), None),
    (_SW(T9, AT, 0x1EBC), None),
) + _PLAN_AMP
COUNT_CHECK = False  # QA knob (v17/v20 diagnostic): True builds the counters


def _le(word: int) -> bytes:
    return struct.pack("<I", word & 0xFFFFFFFF)


def assemble_cave() -> bytes:
    """The amplifier's body, hand-encoded (no assembler in this repo)."""
    plan = (
        _CAVE_PLAN_COUNT
        if COUNT_CHECK
        else _CAVE_PLAN_MIN
        if MIN_CHECK
        else _CAVE_PLAN_PURE
        if PURE_CHECK
        else _CAVE_PLAN
        if PAD_CHECK
        else _CAVE_PLAN_NOPAD
    )
    skip = len(plan) - 1  # SKIP lands on the trailing j
    out = []
    for idx, (word, target) in enumerate(plan):
        if target == "SKIP":
            pc = CAVE + idx * 4
            word = (word & 0xFFFF0000) | (((CAVE + skip * 4 - (pc + 4)) // 4) & 0xFFFF)
        out.append(word)
    return b"".join(_le(w) for w in out)


def patch_engine(engine: bytes, site: bool = True) -> bytes:
    """SAC+atb_port engine bytes -> the gate-hooked engine.

    Asserts the retail prologue pair at the site and a zero cave span before
    writing: drift at either site, or an occupied cave, is a build error.
    site=False writes the cave only (the site stays retail): the QA control
    shape that separates a cave-clobber stall from a cave-execution stall.
    """
    if len(engine) != ENGINE:
        raise ValueError(f"BATTLE.X is {len(engine)} bytes, expected {ENGINE}")
    site_off = SITE - BASE
    if engine[site_off : site_off + 4] != SITE_RETAIL:
        raise ValueError(f"site {SITE:#x} is not the retail prologue word")
    if engine[site_off + 4 : site_off + 8] != DELAY_RETAIL:
        raise ValueError(f"delay slot {SITE + 4:#x} is not the retail sw $s0 word")
    cave_off = CAVE - BASE
    if any(engine[cave_off : cave_off + CAVE_LEN]):
        raise ValueError(f"cave {CAVE:#x} is not a zero run")
    code = assemble_cave()
    if len(code) > CAVE_LEN:
        raise ValueError(f"cave code is {len(code)} bytes, span is {CAVE_LEN}")
    out = bytearray(engine)
    if site:
        out[site_off : site_off + 4] = _le(_J(CAVE))
        out[site_off + 4 : site_off + 8] = _le(_NOP)
    out[cave_off : cave_off + len(code)] = code
    return bytes(out)
