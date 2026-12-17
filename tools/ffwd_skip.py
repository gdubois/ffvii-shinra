"""Edit 7 - the L2+R2 hold-to-accelerate hook, cutscene clock amplification.

PULLED FROM THE SHIP PIPELINE 2026-12-15 (sac_atb.py no longer calls patch_exe,
verify_final no longer pins it): a 12-variant bisect on PCSX-Redux showed every
cave shape that preserves the dispatcher's clock semantics hangs the game within
a frame of a mid-episode state restore, and the amplification was never observed
end-to-end through the code path (the 2026-12-15 chord QA image carried no hook).
The clock lever itself is proven by direct poke (work/qa_clkamp_*: K=2 triples
the clock-gated fraction). Module and unit tests stay in tree as the record and
as the source of the QA probe bytes; see docs/ffwd-re-findings.md
("Hook safety closure").

Holding L2+R2 while a beat-machine episode runs accelerates it: a `j` over the
dispatcher's clock store (boot EXE 0x8003D854, `sw $v0, 0x1568($at)`) jumps to
a cave in the EXE's zero padding at 0x80062390 that, while both triggers
are held AND the beat machine is live (state word 0x80095DD4 nonzero),
adds K=2 to the clock value on top of the body's own +1 before the store. The
episode's clock-gated waits then expire in (N/(K+1)) frames instead of N.
The gate keeps amplification episode-only; the chord itself is read from the
game's own pad-state RAM word, so the cave never touches SIO0 at all (see
below): the dispatcher ticks every frame during the opening movie/credits,
and the bit-bang this replaced raced the game's own per-frame pad read
(2026-12-15 DuckStation report: no inputs register).

Why the store site and not the dispatcher entry (tools/ffwd_amp.py, shelved
2026-12-14): that hook re-ran the whole dispatcher body AMPLIFY times per
tick, scaling the callback fanout and the display rebuild along with the
clock. The 2026-12-15 QA pair (work/qa_clkamp_ctrl vs work/qa_clkamp_k2,
probe_ffwd_clockamp.lua poking the clock word instead of patching code) showed
what actually scales: the post-hit/victory sequence is fully clock-paced (3x
at K=2) while the animation playback phase has a frame-locked floor of 710
frames (K=6 added nothing over K=2: 879 vs 886 total frames). Re-entering the
body would amplify fanout work the floor makes pointless; adding to the
stored clock is the whole lever, at a tenth of the cave.

Floor and safety, from the same QA pair: the amplified episode ends on a
byte-identical victory screen (md5 of the victory frames matches the control
arm), the transient party-HUD oddity in the victory transition appears in the
control arm too (work/qa_clkamp_ctrl/ep_f4650.png), and the gate closes the
moment the state word returns to zero, so a held chord cannot bleed into the
resumed battle. K=2 is shipped: the clock-gated fraction is already saturated
there, higher K buys nothing but spin time.

Why L2+R2 and not the first candidate: on the retail pad map L1+R1 is the
native hold-to-escape chord during battle (2026-12-15 user playtest: pressed
mid-combat it makes the party leave), and Triangle is the in-battle
character-switch key. L2/R2 are unassigned in both field and battle (PS1
control table: field "L2/R2 = Nothing", no battle binding), so the chord is
inert to the game everywhere - the hook still reads it only while the beat
machine is live.

The chord is read from the game's own pad-state word, 0x80062D78: the EXE's
per-frame distributor (func_8001CB48, store at 0x8001CBF4) writes the port-1
button halfword there every frame. It is the game's DECODED word, not the raw
SIO halfword: active high, L2 = bit 0, R2 = bit 1, L1 = bit 2, R1 = bit 3
(per-button census, work/qa_ffwd_padmap, 2026-12-16; an earlier draft's "raw
active low, L2 = bit 8, R2 = bit 9" describes a different word entirely).
The EXE never bit-bangs SIO0
itself: it delegates the pad transaction to the BIOS/driver layer (SR poll
at 0x80048B04, 0xB0-trap stubs from pad init), so a cave-side bit-bang
collides with a transaction the cave does not own - exactly the DuckStation
input-killer class. Two instructions (`lui` + `lhu`) read the same bits the
game reads, with no I/O at all. The cave keeps no debug counters in game
memory: the first layout parked three in the EXE's zero padding, but
2026-12-15 QA showed
that region is live at runtime (the padding holds game string data by the
first opening frames, work/qa_nav1: counter reads came back as ASCII bytes),
so a counter there both reads garbage and corrupts game data. The cave now
touches only the clock word, the state word and the pad word - all RAM.

Register discipline: the store site needs $at = 0x8005 and the body's
$s0/$s1/$ra/$sp to survive, so the cave parks only the registers it clobbers
($t1/$t2) below $sp first - an IRQ handler's pushes then land under the
block, not on it - and restores them on both exits. The hook's delay slot
(0x8003D858) is patched to a nop: retail's `lui $v0, 0x8005` there clobbered
$v0 and forced the cave to reload the clock from memory - and the 2026-12-16
cold-boot trace (work/qa_steptrace; PCSX-Redux JIT and interpreter alike)
showed every load inside the cave region losing its write-back, so a
reload-based store path stores page base + 1 (0x80050001) and pins the clock
word to that garbage on both emulators. With the nop delay slot $v0 arrives
carrying the dispatcher's own clock+1 and both paths store it directly: the
store path touches no load at all. The body's first instruction past the hook
is still `lw $v0, 0x1568($v0)`, so both exits re-establish $v0 = lui 0x8005
before resuming at 0x8003D85C; the cave makes no calls, so $ra stays the
caller's.

Cave addressing: the clock word shares the store site's $at page
(0x80051568 = $at 0x80050000 + 0x1568), so the cave's clock access is a
single `sw $v0, 0x1568($at)` after `lui $at, 0x8005` - load-free by necessity
(see register discipline).
"""

TEXT = 0x80010000  # PS-X EXE text load address
HEADER = 0x800  # exe header size; text starts at file offset 0x800

HOOK = 0x8003D854  # sw $v0, 0x1568($at) - the dispatcher's clock store
HOOK_RETAIL = bytes.fromhex("681522ac")  # 0xAC221568, little-endian
DELAY_RETAIL = bytes.fromhex("0580023c")  # 0x8003D858 lui $v0, 0x8005
RESUME = 0x8003D85C  # lw $v0, 0x1568($v0): the hook's nop delay slot ran 0x8003D858
CLOCK = 0x80051568  # the cutscene clock word the dispatcher increments
STATE = 0x80095DD4  # beat-machine state: 0002 episode, 0004 transition, 0000 idle
# 2026-12-17 moves: the old site 0x8004B97C is live game data, not padding -
# the game overwrote its words 3 and 6 during the New Game intro (the DuckStation
# black-screen freeze, work/hooktest2/black screen.sav). The second site
# 0x8005238C stayed write-zero in every monitor run but the credits scene
# READS it (a neighbouring 16-bit table overruns into it): the hook's code
# bytes became garbage schedule entries and the game hung at f~4800
# (work/qa_hook3_cold). This site is the 128-byte zero run between the 4-byte
# and record tables: write-zero in all five monitor runs (work/qa_cavefree_*);
# the credits/battle/episode screens below re-check it. Asserted zero below.
CAVE = 0x80062390 # the 128-byte zero run between the 4-byte and record tables
CAVE_LEN = 128 # the zero run's length, bytes (code 100 + 12 slack)
K = 2  # extra clock counts per dispatcher tick while the chord is held
PAD_WORD = 0x80062D78  # port-1 button halfword, per-frame, decoded active high
RAW_CHORD = 0x0003  # L2 (bit 0) | R2 (bit 1) in the decoded button halfword

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ANDI = lambda rt, rs, imm: ((0x0C << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_BNE = lambda op, rs, tgt: ((op << 26) | (rs << 21))  # I-format: rt=0, imm16 set by the resolver
_J = lambda op, tgt: ((op << 26) | ((tgt or 0) >> 2) & 0x03FFFFFF)
_NOP = 0

T0, T1, V0, V1, SP, T8, T9, T2, AT = 8, 9, 2, 3, 29, 24, 25, 10, 1
# stack slots of the prologue's push block, in emit order.
# $v0 is absent on purpose: the restore path re-establishes it with
# `lui $v0, 0x8005`; $ra is never clobbered (the cave makes no calls).
_SAVED = ((T1, 0), (T2, 4))
SP_BLOCK = 8

def assemble_cave() -> bytes:
    """The amplifier's body, hand-encoded (no assembler in this repo).
    Two-pass: instructions are appended with symbolic targets resolved at the
    end, so branch indices can never drift the way hand-counted ones did."""
    ins: list = []  # [word, target-label-or-None]
    labels = {}

    def emit(word, label=None, tgt=None):
        if label:
            labels[label] = len(ins)
        ins.append([word, tgt])

    # prologue: park the clobbered scratch registers below $sp (moved first so
    # an IRQ handler's own pushes land under this block, not on it)
    emit(_ADDIU(SP, SP, -SP_BLOCK))
    for reg, off in _SAVED:
        emit(_SW(reg, SP, off))
    emit(_LUI(AT, 0x8005))  # clock page base, the store site's own $at

    # gate FIRST: the beat machine must be live (state 0002 episode / 0004
    # transition); a held chord in a normal battle changes nothing.
    emit(_LUI(T2, (STATE >> 16) & 0xFFFF))
    emit(_LW(T2, T2, STATE & 0xFFFF))
    emit(_BNE(0x04, T2, None), tgt="retail")  # beqz: state == 0 -> retail store
    emit(_NOP)

    # live episode: read the chord off the game's own decoded pad-state word
    # (active high). No SIO0 at all: the game's pad transaction is BIOS/
    # driver-delegated, and a cave bit-bang there is the DuckStation input-killer.
    emit(_LUI(T2, (PAD_WORD >> 16) & 0xFFFF))
    emit(_LHU(T1, T2, PAD_WORD & 0xFFFF))

    # chord held = both L2+R2 bits set in the active-high halfword. Mask the
    # two bits and subtract the chord: the result is 0 iff both are set (any
    # proper submask is numerically smaller, so it wraps nonzero -> retail).
    emit(_ANDI(T1, T1, RAW_CHORD))
    emit(_ADDIU(T1, T1, -RAW_CHORD))
    emit(_BNE(0x05, T1, None), tgt="retail")
    emit(_NOP)

    # gated: $v0 arrives carrying the dispatcher's own clock+1 (the hook's
    # delay slot is a nop now, so nothing clobbered it); bump by K on top.
    # $at is already 0x8005 from the prologue's lui and stays untouched here.
    # The store path is load-free on purpose: cave-region loads lose their
    # write-back on PCSX-Redux (work/qa_steptrace, 2026-12-16).
    emit(_ADDIU(V0, V0, K))
    emit(_SW(V0, AT, CLOCK & 0xFFFF))
    emit(_J(0x02, None), tgt="restore")
    emit(_NOP)

    # released or gated off: the retail store the hook displaced. $v0 still
    # carries the dispatcher's clock+1 (nop delay slot), so this is the
    # displaced `sw $v0, 0x1568($at)` verbatim - no reload, no bump.
    emit(_SW(V0, AT, CLOCK & 0xFFFF), label="retail")

    # both exits: pop the scratch registers, resume the body past the hook's
    # nop delay slot. No calls were made, so $ra is still the caller's.
    # $v0 must leave as 0x80050000: the body's first instruction past the hook
    # is `lw $v0, 0x1568($v0)`, so a clock value left there reloads from a
    # garbage base. Retail's delay slot used to leave that base in $v0; the
    # nop takes its place, so the restore re-establishes it.
    emit(_LUI(V0, 0x8005), label="restore")
    for reg, off in _SAVED:
        emit(_LW(reg, SP, off))
    emit(_ADDIU(SP, SP, SP_BLOCK))
    emit(_J(0x02, None), tgt=RESUME)
    emit(_NOP)

    out = bytearray()
    for i, (word, tgt) in enumerate(ins):
        if tgt is not None:
            addr = tgt if isinstance(tgt, int) else CAVE + labels[tgt] * 4
            op = word >> 26
            if op in (0x04, 0x05):  # bnez/beqz: I-format, 16-bit word offset
                # hardware branch target is (PC+4)+off*4, PC = the branch word
                off = (addr - (CAVE + i * 4 + 4)) >> 2
                assert -(1 << 15) <= off < (1 << 15), "bnez offset out of I-format range"
                word = word & 0xFFFF0000 | (off & 0xFFFF)
            else:  # j: absolute
                imm = (addr >> 2) & 0x03FFFFFF
                word = word & 0xFC000000 | imm
        out += word.to_bytes(4, "little")
    return bytes(out)


def file_offset(ram: int) -> int:
    """Guest RAM address -> byte offset in the exe image."""
    return HEADER + (ram - TEXT)


def patch_exe(exe: bytes) -> bytes:
    """SAC exe -> the shipped exe, including the hold-to-accelerate hook."""
    off = file_offset(HOOK)
    if exe[off : off + 4] != HOOK_RETAIL:
        raise ValueError(
            f"hook site drifted from the retail clock store: {exe[off : off + 4].hex()}"
        )
    if exe[off + 4 : off + 8] != DELAY_RETAIL:
        raise ValueError(
            f"delay slot drifted from the retail clock reload: {exe[off + 4 : off + 8].hex()}"
        )
    c0 = file_offset(CAVE)
    if any(exe[c0 : c0 + CAVE_LEN]):
        raise ValueError("cave region is not zero padding")
    code = assemble_cave()
    if len(code) + 12 > CAVE_LEN:
        raise ValueError(f"cave code {len(code)} + counters does not fit in {CAVE_LEN}")
    out = bytearray(exe)
    out[off : off + 4] = _J(0x02, CAVE).to_bytes(4, "little")
    out[off + 4 : off + 8] = bytes(4)  # nop delay slot: carry $v0 across the jump
    out[c0 : c0 + len(code)] = code
    return bytes(out)
