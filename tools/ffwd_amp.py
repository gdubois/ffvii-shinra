"""Edit 6 - the L1+R1 hold-to-accelerate hook, cutscene dispatcher amplification.

Holding L1+R1 while a cutscene episode runs accelerates it: a `j` over the
beat dispatcher's entry (boot EXE 0x8003D828, `lui $v0, 0x8005` - the clock
read) jumps to a cave in the EXE's nop padding at 0x8004B97C that, while both
shoulder buttons are held, runs the dispatcher body (0x8003D830: frame,
clock+1, fanout over the callback table 0x80051548) AMPLIFY times per tick
instead of once. The episode then consumes its N dispatcher ticks in N/AMPLIFY
frames - a 4x fast-forward with the display still rendering once per frame
(frame-skipping acceleration), damage numbers and all.

Why this mechanism and not the shelved battle-tick pump (tools/ffwd_port.py,
history 2026-12-10/12): the early-out probe (qa_earlyout, docs/ffwd-re-findings.md)
showed the episode consumes N dispatcher ticks and the wait helper is NOT the
pacer - clock trajectories were identical across arms. The battle tick
(0x800F39E4) is a separate clock (section 1) and near-idle through the
cutscene windows, so pumping it moved nothing. Everything the episode hangs
off - the clock 0x80051568, the phase machine cb[0], the script gating via
beat-wait on the clock - lives in the dispatcher's cadence domain, so scaling
that cadence scales the whole episode uniformly. The 2026-12-13 phase 6
contract map named "calling the dispatcher K times per VBlank" as the one
variant never tested; this is it.

The chord is read straight off the pad hardware, the shelved module's proven
bit-bang: one SIO0 transaction per entry (command 01 42 00 00, then four
8-bit reads - command bytes go through `sb`, the wide store times out,
qa_ffwd26; the last two bytes are the button halfword, active low, L1 = bit
10 and R1 = bit 11). The game driver configured SIO0 at boot, so the cave
only sets CR (TXEN|DTR, port 1) and restores it around the transaction. Each
byte waits for RXRDY with a bounded spin (0x800 iterations); a timeout treats
the chord as released. Three debug counters live in the cave's data blob
(D_ENT entries, D_AMP amplified entries, D_TO pad timeouts) so a QA run can
tell a dead chord read from a dead amplification.

Cave addressing lesson carried over (qa_ffwd4/5/6): every data access adds
the cave's low half to the base - the bare slot offsets landed inside the
module's own tables. Here the counters sit at CAVE+508, reached through
$at = 0x80050000 plus the signed offset (the low half 0xBB78 exceeds the
positive 16-bit range, so the base goes one page up).

Register discipline: the cave touches only $t0/$t1/$v0/$v1/$t2/$t8/$t9/$at
and $ra (the entry `j`'s predecessor `jal`... none - the `j` hook does not
clobber $ra; the cave's own `jal BODY` does, and the body saves/restores its
own $ra). $a0-$a3 pass through untouched for the callbacks. The prologue
parks the scratch set below $sp first so an IRQ handler's pushes land under
the block, not on it.
"""

TEXT = 0x80010000  # PS-X EXE text load address
HEADER = 0x800  # exe header size; text starts at file offset 0x800

HOOK = 0x8003D828  # lui $v0, 0x8005 - dispatcher entry (the clock read)
HOOK_RETAIL = bytes.fromhex("0580023C")  # 0x3C028005, little-endian
DELAY_RETAIL = bytes.fromhex("6815428C")  # 0x8C421568 lw $v0, 0x1568($v0)
BODY = 0x8003D830  # body after entry+delay slot: frame, clock+1, fanout
CLOCK = 0x80051568  # the cutscene clock word the body increments
# DEAD SITE 2026-12-17: this region is live game data, not padding - the game
# overwrites it during the New Game intro (work/hooktest2/black screen.sav),
# so any hook jumping here executes game data. tools/ffwd_skip.py moved to
# 0x8005238C; this shape's 520-byte code has no write-free site that fits,
# so edit 6 must not be built (see docs/ffwd-re-findings.md).
CAVE = 0x8004B97C  # nop padding after the jump table; asserted zero below
CAVE_LEN = 668  # the zero run's length, bytes
# The code is 125 words = 500 B; the counters go past the code end (the first
# layout put them at +0x1E0, inside the last instructions). +508 is the next
# 4-byte boundary past the code, leaving 148 B of slack. test_cave_is_within_
# its_region guards against the code growing into the blob.
DATA = CAVE + 508  # debug counters: D_ENT, D_AMP, D_TO (12 bytes)
AMPLIFY = 4  # body executions per tick while the chord is held
SIO_DR = 0x1F801040  # data register, 8-bit accesses only (psx-spx SIO0)
SIO_SR = 0x1F801044  # status: bit 1 = RXRDY
SIO_CR = 0x1F80104A  # control: bit 0 TXEN, bit 1 DTR (/CS); bit 13 = port select
RAW_CHORD = 0x0C00  # L1 (bit 10) | R1 (bit 11) in the raw button halfword
WAIT_BUDGET = 0x800  # spin iterations per byte; ~11 byte-times, one byte is ~32 us

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LBU = lambda rt, rs, imm: ((0x24 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SB = lambda rt, rs, imm: ((0x28 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ORI = lambda rt, rs, imm: ((0x0D << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDU = lambda rd, rs, rt: ((rs << 21) | (rt << 16) | (rd << 11) | 0x21)
_OR = lambda rd, rs, rt: ((rs << 21) | (rt << 16) | (rd << 11) | 0x25)
_ANDI = lambda rt, rs, imm: ((0x0C << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SLL = lambda rt, sa: ((rt << 16) | (rt << 11) | (sa << 6))  # SLL rd=rt=src, SA bits 6-10
_BNE = lambda op, rs, tgt: ((op << 26) | (rs << 21))  # I-format: rt=0, imm16 set by the resolver
_J = lambda op, tgt: ((op << 26) | ((tgt or 0) >> 2) & 0x03FFFFFF)
_JR_RA = (31 << 21) | 0x08  # jr $ra: special fn 8, no target field
_NOP = 0

V0, T0, T1, V1, SP, T8, T9, T2, AT = 2, 8, 9, 3, 29, 24, 25, 10, 1
RA = 31  # the cave's own `jal BODY` clobbers it; the caller needs it back
ZERO = 0
# stack slots of the prologue's push block, in emit order (slot 28: the CR)
_SAVED = ((T0, 0), (T1, 4), (V0, 8), (V1, 12), (T8, 16), (T9, 20), (T2, 24), (RA, 32))
CR_SLOT = 28

# $at base for the cave's data blob: the low half 0xBB5C exceeds the positive
# 16-bit range, so the base goes one page up and the offset goes negative.
_DATA_HI = (DATA + 0x8000) >> 16
_DATA_OFF = DATA - (_DATA_HI << 16)


def _data_word(offset: int) -> int:
    """Signed 16-bit offset of a counter word from the $at base."""
    off = _DATA_OFF + offset
    assert -(1 << 15) <= off < (1 << 15), f"data offset {off:#x} out of range"
    return off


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

    def bump(reg: int, offset: int) -> None:
        """counter_word += 1 through $at (the cave's data blob)."""
        off = _data_word(offset)
        emit(_LW(reg, AT, off))
        emit(_ADDIU(reg, reg, 1))
        emit(_SW(reg, AT, off))

    # prologue: park the scratch registers below $sp (moved first so an IRQ
    # handler's own pushes land under this block, not on it)
    emit(_ADDIU(SP, SP, -40))
    for reg, off in _SAVED:
        emit(_SW(reg, SP, off))
    emit(_LUI(T2, (SIO_CR >> 16) & 0xFFFF))
    emit(_LW(T8, T2, SIO_CR & 0xFFFF))  # save CR
    emit(_SW(T8, SP, CR_SLOT))  # its own slot: slot 16 holds the caller's $t8
    emit(_ORI(T9, ZERO, 0x0003))
    emit(_SW(T9, T2, SIO_CR & 0xFFFF))  # CR = TXEN | DTR, port 1
    emit(_LUI(AT, _DATA_HI))  # data-blob base for the counters

    bump(T0, 0)  # D_ENT: every cave entry

    # one SIO0 transaction: 01 42 00 00, four 8-bit reads, the last two bytes
    # are the button halfword (active low). Per byte: send, spin on RXRDY with
    # a bounded counter, then read. A timeout jumps to .closed (chord released).
    for i, cmd in enumerate((0x01, 0x42, 0x00, 0x00)):
        emit(_ORI(T9, ZERO, cmd))
        # DR is 8-bit per psx-spx: a wide store is ignored by the device model,
        # so the command byte goes through sb (qa_ffwd26: every entry timed out).
        emit(_SB(T9, T2, SIO_DR & 0xFFFF))
        emit(_ORI(V1, ZERO, WAIT_BUDGET))
        emit(_LBU(T0, T2, SIO_SR & 0xFFFF), label=f"wait{i}")
        emit(_ANDI(T0, T0, 0x02))
        emit(_BNE(0x05, T0, None), tgt=f"got{i}")  # delay slot: the decrement
        emit(_ADDIU(V1, V1, -1))
        emit(_BNE(0x05, V1, None), tgt=f"wait{i}")
        emit(_NOP)
        bump(T0, 8)  # D_TO: pad timeout
        emit(_J(0x02, None), tgt="closed")
        emit(_NOP)
        emit(_LBU(T0, T2, SIO_DR & 0xFFFF), label=f"got{i}")
        if i == 2:
            emit(_ADDU(T1, ZERO, T0))  # swlo
        elif i == 3:
            emit(_SLL(T0, 8))
            emit(_OR(T1, T1, T0))  # swhi << 8 | swlo

    # chord held = both bits 0 in the active-low halfword
    emit(_ANDI(T1, T1, RAW_CHORD))
    emit(_BNE(0x05, T1, None), tgt="closed")
    emit(_NOP)

    # amplify: run the dispatcher body AMPLIFY times. Each pass reloads the
    # clock (the previous pass just stored clock+1) and calls the body as a
    # function: it saves/restores $ra, $s0, $s1 itself and passes $a0-$a3
    # through to the callbacks untouched.
    bump(T0, 4)  # D_AMP
    emit(_ORI(T8, ZERO, AMPLIFY))
    emit(_LUI(V0, (CLOCK >> 16) & 0xFFFF), label="loop")
    emit(_LW(V0, V0, CLOCK & 0xFFFF))
    emit(_J(0x03, None), tgt=BODY)  # jal BODY
    emit(_NOP)
    emit(_ADDIU(T8, T8, -1))
    emit(_BNE(0x05, T8, None), tgt="loop")
    emit(_NOP)

    # .epi: amplified done - restore CR, pop the scratch registers, return
    emit(_LW(T9, SP, CR_SLOT), label="epi")
    emit(_LUI(T2, (SIO_CR >> 16) & 0xFFFF))
    emit(_SW(T9, T2, SIO_CR & 0xFFFF))  # restore CR
    emit(_LW(T0, SP, 0), label="pops")
    emit(_LW(T1, SP, 4))
    emit(_LW(V0, SP, 8))
    emit(_LW(V1, SP, 12))
    emit(_LW(T8, SP, 16))
    emit(_LW(T9, SP, 20))
    emit(_LW(T2, SP, 24))
    emit(_LW(RA, SP, 32))
    emit(_ADDIU(SP, SP, 40))
    emit(_JR_RA)
    emit(_NOP)

    # .closed: released or timeout - retail behaviour, one body execution.
    # The entry `j`'s delay slot already ran 0x8003D82C with the stale $v0,
    # so $v0 is reloaded with the clock before the body is entered; $ra is
    # the caller's, so the body's own epilogue returns to it.
    emit(_LW(T9, SP, CR_SLOT), label="closed")
    emit(_LUI(T2, (SIO_CR >> 16) & 0xFFFF))
    emit(_SW(T9, T2, SIO_CR & 0xFFFF))
    emit(_LW(T0, SP, 0))
    emit(_LW(T1, SP, 4))
    emit(_LW(V0, SP, 8))
    emit(_LW(V1, SP, 12))
    emit(_LW(T8, SP, 16))
    emit(_LW(T9, SP, 20))
    emit(_LW(T2, SP, 24))
    emit(_LW(RA, SP, 32))
    emit(_ADDIU(SP, SP, 40))
    emit(_LUI(V0, (CLOCK >> 16) & 0xFFFF))
    emit(_LW(V0, V0, CLOCK & 0xFFFF))
    emit(_J(0x02, None), tgt=BODY)  # j BODY
    emit(_NOP)

    out = bytearray()
    for i, (word, tgt) in enumerate(ins):
        if tgt is not None:
            addr = tgt if isinstance(tgt, int) else CAVE + labels[tgt] * 4
            op = word >> 26
            if op in (0x04, 0x05):  # bnez: I-format, 16-bit word offset
                # hardware branch target is (PC+4)+off*4, PC = the branch word
                off = (addr - (CAVE + i * 4 + 4)) >> 2
                assert -(1 << 15) <= off < (1 << 15), "bnez offset out of I-format range"
                word = word & 0xFFFF0000 | (off & 0xFFFF)
            else:  # j/jal: absolute
                imm = (addr >> 2) & 0x03FFFFFF
                word = word & 0xFC000000 | imm
        out += word.to_bytes(4, "little")
    return bytes(out)


def file_offset(ram: int) -> int:
    """Guest RAM address -> byte offset in the exe image."""
    return HEADER + (ram - TEXT)


def patch_exe(exe: bytes) -> bytes:
    """SAC exe -> the shipped exe, including the amplifier hook."""
    off = file_offset(HOOK)
    if exe[off : off + 4] != HOOK_RETAIL:
        raise ValueError(
            f"hook site drifted from the retail dispatcher entry: {exe[off : off + 4].hex()}"
        )
    if exe[off + 4 : off + 8] != DELAY_RETAIL:
        raise ValueError(
            f"delay slot drifted from the retail clock load: {exe[off + 4 : off + 8].hex()}"
        )
    c0 = file_offset(CAVE)
    if any(exe[c0 : c0 + CAVE_LEN]):
        raise ValueError("cave region is not zero padding")
    code = assemble_cave()
    if len(code) + 12 > CAVE_LEN:
        raise ValueError(f"cave code {len(code)} + counters does not fit in {CAVE_LEN}")
    out = bytearray(exe)
    out[off : off + 4] = _J(0x02, CAVE).to_bytes(4, "little")
    out[c0 : c0 + len(code)] = code
    return bytes(out)