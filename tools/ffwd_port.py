"""Edit 5 - the L1+R1 hold-to-skip hook. SHELVED 2026-12-10: not applied by
the build nor pinned by verify_final; the pump was never cleanly observed on
hardware (history qa_ffwd27-42, status Open). The module, tests and probes
stay for the resumption recipe. Original design notes follow.

Holding L1+R1 in battle fast-forwards the battle clock: a hook over the clock
store (0x800A3864, `sw r2, 0x39e4($r1)` - the only immediate-form store of the
battle accumulator 0x800F39E4 in RAM) jumps to a cave that, while both shoulder
buttons are held, bumps the value the store writes by 8x the battle-speed word
(0x800F7DA6). The clock then advances 9x per rendered frame, so limits, summons
and every other animation run through at 9x with the damage numbers still shown
because the animation still plays, just faster.

The store sits behind the tick's `0x800F39E0 == 0` gate (0x800A3840), i.e. it
runs every frame while the menu is closed - exactly the animation windows worth
skipping. The bump goes on $r2, the register the redone store carries, not on
the accumulator word in RAM: a RAM add would be clobbered by the redone store.
No tick re-entry either: a nested call re-runs the input dispatch at
0x800A4A80 and would duplicate button edges 8 extra times per frame.

Start was rejected as the key: it opens the pause menu, so a Start skip would
fight the menu for the same press. L1+R1 together is a chord no menu uses.

The chord is read straight off the pad hardware: the cave bit-bangs one SIO0
transaction per entry (command 01 42 00 00, then four 8-bit DR reads; the last
two bytes are the button halfword, active low, L1 = bit 10 and R1 = bit 11 -
psx-spx "Controllers - Communication Sequence"). A cached pad word cannot gate
this: the EXE's held-mask word 0x8009AC5C is refreshed by the kernel's pad read
in the field but NOT during battle's closed-menu animation windows (qa_ffwd23-25
read it frozen through a held chord; the discovery log's RAM scan likewise found
no cached pad word there), and BATTLE.X's per-entity words are event masks.
The game driver has already configured SIO0 (mode/baud) at boot, so the cave
only sets CR (TXEN|DTR, port 1), saves and restores it around the transaction.
Each byte waits for RXRDY with a bounded spin (0x800 iterations); on timeout the
cave treats the chord as released. The store runs ~2x per frame in the window,
so the transaction costs ~8 transfers (~10k cycles) per frame - well inside
budget. Every scratch register the cave touches is pushed on the stack and
popped before the store is redone, and $sp is moved past the block first so an
IRQ handler cannot clobber the saved set.
The hook's own jal clobbers $ra, so the cave pushes it below $sp and pops it in
the epilogue: without that the caller's return address becomes the cave's own
continuation and the battle loop dies on the first entry (qa_ffwd29-31 froze
with the clock word stuck at 0).

The cave lives in the module's zero padding at 0x800D152C (asserted zero at
patch time). The design never writes game memory: the cave's padding may be
game scratch at runtime (qa_ffwd22 hang), and the pump only ever touches $r2,
the register the redone store carries.

Shortcut: the chord pumps even while a menu is open behind a closed-menu
animation window; release the chord to stop. Gating on the menu-open word was
not worth the discovery cost. Upgrade path: gate on the menu-hold pause word if
that ever bites.
"""

ENGINE = 342188  # BATTLE.X member size, all discs

HOOK_OFFSET = 0x3864  # sw $r2, 0x39e4($r1) - the battle clock store
TICK_GATE = 0x800A3840  # bnez over the store: store runs while 0x800F39E0 == 0
RESUME = 0x800A386C  # continuation after the store's delay slot (0x3868 runs in it)
CAVE = 0x800D152C  # zero padding; asserted zero below
CAVE_LEN = 0x200
SIO_DR = 0x1F801040  # data register, 8-bit accesses only (psx-spx SIO0)
SIO_SR = 0x1F801044  # status: bit 1 = RXRDY
SIO_CR = 0x1F80104A  # control: bit 0 TXEN, bit 1 DTR (/CS); bit 13 = port select
SPEED_WORD = 0x800F7DA6  # per-Battle-Speed clock increment (91 at default speed)
RAW_CHORD = 0x0C00  # L1 (bit 10) | R1 (bit 11) in the raw button halfword
HOOK_RETAIL = bytes.fromhex("e43922ac")  # sw $r2, 0x39e4($r1)
PUMP_MULTIPLIER = 8  # extra xN per frame on top of the store's own +1x while held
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
_NOP = 0

V0, T0, T1, V1, SP, T8, T9, T2 = 2, 8, 9, 3, 29, 24, 25, 10
RA = 31  # the jal that enters the cave clobbers it; the caller needs it back
ZERO = 0
# stack slots of the prologue's push block, in emit order
_SAVED = ((T0, 0), (T1, 4), (V0, 8), (V1, 12), (T8, 16), (T9, 20), (T2, 24), (RA, 32))


def assemble_cave(mode: str = "pad"):
    """The skip hook's body, hand-encoded (no assembler in this repo).
    Two-pass: instructions are appended with symbolic targets resolved at the
    end, so branch indices can never drift the way hand-counted ones did.

    mode "pad" is the shipping body: the L1+R1 chord gates the pump.
    mode "uncond" is the 2026-12-11 experiment: no gate, every entry pumps,
    so the tick rate and animation behaviour can be measured with no pad
    transaction anywhere in the path.
    """
    ins: list = []  # [word, target-label-or-None]
    labels = {}

    def emit(word, label=None, tgt=None):
        if label:
            labels[label] = len(ins)
        ins.append([word, tgt])

    # prologue: park the scratch registers below $sp (moved first so an IRQ
    # handler's own pushes land under this block, not on it)
    emit(_ADDIU(SP, SP, -36))
    for reg, off in _SAVED:
        emit(_SW(reg, SP, off))
    if mode != "uncond":
        emit(_LUI(T2, (SIO_CR >> 16) & 0xFFFF))
        emit(_LW(T8, T2, SIO_CR & 0xFFFF))  # save CR
        emit(_SW(T8, SP, 28))  # CR goes to its own slot: slot 16 holds the caller's $t8
        emit(_ORI(T9, ZERO, 0x0003))
        emit(_SW(T9, T2, SIO_CR & 0xFFFF))  # CR = TXEN | DTR, port 1

    def pump():
        emit(_LUI(T2, (SPEED_WORD >> 16) & 0xFFFF))
        emit(_LHU(T1, T2, SPEED_WORD & 0xFFFF))
        emit(_SLL(T1, 3))  # speed * 8 == PUMP_MULTIPLIER * speed
        emit(_ADDU(T0, 2, T1))  # $t0 = $v0 + 8*speed

    if mode == "uncond":
        pump()  # every entry pumps: the measurement variant
    else:
        # one SIO0 transaction: 01 42 00 00, four 8-bit reads, the last two bytes
        # are the button halfword (active low). Per byte: send, spin on RXRDY with
        # a bounded counter, then read. A timeout jumps to .closed (chord = released).
        for i, cmd in enumerate((0x01, 0x42, 0x00, 0x00)):
            emit(_ORI(T9, ZERO, cmd))
            # DR is 8-bit per psx-spx: a wide store is ignored by the device model,
            # so the command byte goes through sb (qa_ffwd26: every entry timed out).
            emit(_SW(T9, T2, SIO_DR & 0xFFFF))
            emit(_ORI(V1, ZERO, WAIT_BUDGET))
            emit(_LBU(T0, T2, SIO_SR & 0xFFFF), label=f"wait{i}")
            emit(_ANDI(T0, T0, 0x02))
            emit(_BNE(0x05, T0, None), tgt=f"got{i}")  # delay slot: the decrement
            emit(_ADDIU(V1, V1, -1))
            emit(_BNE(0x05, V1, None), tgt=f"wait{i}")
            emit(_NOP)
            emit(_J(0x02, None), tgt="closed")
            emit(_NOP)
            emit(_LBU(T0, T2, SIO_DR & 0xFFFF), label=f"got{i}")
            if i == 2:
                emit(_ADDU(T1, ZERO, T0))  # swlo
            elif i == 3:
                emit(_SLL(T0, 8))
                emit(_OR(T1, T1, T0))  # swhi << 8 | swlo

        # chord held = both bits 0 in the active-low halfword. The pumped value goes
        # on $t0 and the store is redone from $t0: $v0/$r2 must survive untouched
        # for the tick, and the prologue's pop would overwrite a pump on $v0.
        emit(_ANDI(T1, T1, RAW_CHORD))
        emit(_BNE(0x05, T1, None), tgt="closed")
        emit(_NOP)

        # the pump: $t0 = $v0 + 8*speed. Adding to the accumulator word in RAM
        # instead would be clobbered by the redone store, which carries the pre-pump
        # value. The pump is proven by the acc rate; the padding past the code may be
        # game scratch at runtime (qa_ffwd37's run counters came back corrupted), so
        # nothing is stored there.
        pump()
        emit(_J(0x02, None), tgt="exec")
        emit(_NOP)

        emit(_ADDU(T0, 2, ZERO), label="closed")  # released/timeout: store $v0 as-is
        emit(_J(0x02, None), tgt="exec")
        emit(_NOP)

    # .exec: redo the hooked store from $t0 first (the pops would restore $t0
    # to its scratch value), restore CR, pop the scratch registers, then
    # continue exactly as retail would: the jal's delay slot already ran
    # 0x3868, so execution resumes at 0x386C.
    emit(_SW(T0, 1, 0x39E4), label="exec")  # sw $t0, 0x39e4($r1) - the redone clock store
    emit(_NOP)
    if mode != "uncond":
        emit(_LW(T9, SP, 28))  # the CR the prologue saved, not the live register
        emit(_LUI(T2, (SIO_CR >> 16) & 0xFFFF))
        emit(_SW(T9, T2, SIO_CR & 0xFFFF))  # restore CR
    for _i, (reg, off) in enumerate(_SAVED):
        emit(_LW(reg, SP, off), label="pops" if _i == 0 else None)
    emit(_ADDIU(SP, SP, 36))
    emit(_J(0x02, None), tgt=RESUME)  # j RESUME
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
            else:  # j: absolute
                imm = (addr >> 2) & 0x03FFFFFF
                word = word & 0xFC000000 | imm
        out += word.to_bytes(4, "little")
    return bytes(out)


def patch_engine(sac: bytes, mode: str = "pad") -> bytes:
    """SAC engine -> the shipped engine, including the skip hook."""
    out = bytearray(sac)
    if len(out) != ENGINE:
        raise ValueError(f"BATTLE.X is {len(out)} bytes, expected {ENGINE}")
    if bytes(out[HOOK_OFFSET:HOOK_OFFSET + 4]) != HOOK_RETAIL:
        raise ValueError("hook site drifted from the retail clock store")
    c0 = CAVE - 0x800A0000
    if any(out[c0:c0 + CAVE_LEN]):
        raise ValueError("cave region is not zero padding")
    code = assemble_cave(mode)
    out[c0:c0 + len(code)] = code
    out[HOOK_OFFSET:HOOK_OFFSET + 4] = _J(0x03, CAVE).to_bytes(4, "little")
    return bytes(out)
