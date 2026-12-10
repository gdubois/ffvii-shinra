"""Edit 5 - the L1+R1 hold-to-skip hook (open item #2, docs/status.md).

Holding L1+R1 in battle fast-forwards the battle clock: a hook in the per-tick
increment (0x800A3934) jumps to a cave that, while both shoulder buttons are
held, calls the tick function (0x800A38FC) PUMP_EXTRA extra times. Limits,
summons and any other animation therefore run through at (1+PUMP_EXTRA) x
speed while the chord is held - the "skip limits/summons with a key" ask, with
the damage numbers still shown because the animation still plays, just faster.
Start was rejected as the key: it opens the pause menu, so a Start skip would
fight the menu for the same press. L1+R1 together is a chord no menu uses.

The pad word is the engine's own per-entity copy: BATTLE.X tests R1 at
0x800F83E0+104*idx (andi 0x800, active low) and L1 at 0x800F83E4+104*idx
(andi 0x400) - see 0x800A18FC and 0x800ACBCC. The copy is refreshed every tick
for entity 0 by the input function the tick calls at 0x800A3928, so the words
are live even while input is locked (during animations). idx 0 = the first
party member = player 1's controller.

The cave lives in the module's zero padding at 0x800D152C (asserted zero at
patch time) and re-enters the tick by calling its entry 0x800A38FC. A depth
word stops the hook recursing into itself. The loop counter lives in memory,
not a register, because the nested tick clobbers the whole t register set.

Shortcut: the chord pumps even while a menu is open (time flows behind the
menu). Release the chord to stop; no menu is held open by accident with both
shoulders down, and gating on the menu-open word was not worth the discovery
cost. Upgrade path: gate on the menu-hold pause word if that ever bites.
"""

ENGINE = 342188  # BATTLE.X member size, all discs

HOOK_OFFSET = 0x3934  # lhu $v0, 0x7de8($v0) - the per-tick increment's read
TICK_ENTRY = 0x800A38FC
RESUME = 0x800A393C  # ori $v0, $v0, 1 - what the hook's delay slot falls into
CAVE = 0x800D152C  # zero padding; asserted zero below
CAVE_LEN = 0x200
PAD_R1 = 0x800F83E0  # engine tests R1 here (andi 0x800, active low)
PAD_L1 = 0x800F83E4  # engine tests L1 here (andi 0x400, active low)
MASK_R1 = 0x0800
MASK_L1 = 0x0400
HOOK_RETAIL = bytes.fromhex("e87d4294")  # lhu $v0, 0x7de8($v0)
PUMP_EXTRA = 8  # extra tick calls per frame while the chord is held

D_DEPTH = 0x100  # offsets from CAVE; runtime addressing adds CAVE & 0xFFFF below
D_DEPTH = 0x100
D_CNT = 0x104
D_ENT = 0x108  # debug: cave entries that passed the chord gate (QA probes read it)
D_PUMP = 0x10C  # debug: nested tick calls executed (QA probes read it)

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ANDI = lambda rt, rs, imm: ((0x0C << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_BNE = lambda op, rs, tgt: ((op << 26) | (rs << 21) | ((tgt or 0) >> 2) & 0x03FFFFFF)
_J = lambda op, tgt: ((op << 26) | ((tgt or 0) >> 2) & 0x03FFFFFF)
_NOP = 0

AT, T0, T1, V0 = 1, 8, 9, 2



def assemble_cave():
    """The skip hook's body, hand-encoded (no assembler in this repo).
    Two-pass: instructions are appended with symbolic targets resolved at the
    end, so branch indices can never drift the way hand-counted ones did.
    """
    ins = []  # [word, target-label-or-None]
    labels = {}

    def emit(word, label=None, tgt=None):
        if label:
            labels[label] = len(ins)
        ins.append([word, tgt])

    # depth gate: a pumped tick must not pump again
    emit(_LUI(AT, (CAVE >> 16) & 0xFFFF), label="depth")
    emit(_LW(T0, AT, (CAVE & 0xFFFF) + D_DEPTH))
    emit(_BNE(0x05, T0, None), tgt="exec")  # bnez $t0, .exec
    emit(_NOP)

    # chord gate: both shoulders held (active low: pressed == bit cleared)
    emit(_LUI(AT, (PAD_R1 >> 16) & 0xFFFF))
    emit(_LHU(T0, AT, PAD_R1 & 0xFFFF))
    emit(_LHU(T1, AT, PAD_L1 & 0xFFFF))
    emit(_ANDI(T0, T0, MASK_R1))
    emit(_ANDI(T1, T1, MASK_L1))
    emit(_BNE(0x05, T0, None), tgt="exec")  # R1 up -> normal tick
    emit(_NOP)
    emit(_BNE(0x05, T1, None), tgt="exec")  # L1 up -> normal tick
    emit(_NOP)
    # debug counters: armed entries and nested tick calls (read by tools/qa probes)
    emit(_LUI(AT, (CAVE >> 16) & 0xFFFF))
    emit(_LW(T0, AT, (CAVE & 0xFFFF) + D_ENT))
    emit(_ADDIU(T0, T0, 1))
    emit(_SW(T0, AT, (CAVE & 0xFFFF) + D_ENT))
    # arm: depth = 1, count = PUMP_EXTRA
    emit(_LUI(AT, (CAVE >> 16) & 0xFFFF))
    emit(_ADDIU(T0, 0, 1))
    emit(_SW(T0, AT, (CAVE & 0xFFFF) + D_DEPTH))
    emit(_ADDIU(T0, 0, PUMP_EXTRA + 1))
    emit(_SW(T0, AT, (CAVE & 0xFFFF) + D_CNT))

    # pump loop: PUMP_EXTRA nested ticks, counter in memory (jal clobbers t)
    emit(_LW(T0, AT, (CAVE & 0xFFFF) + D_CNT), label="ploop")
    emit(_ADDIU(T0, T0, -1))
    emit(_SW(T0, AT, (CAVE & 0xFFFF) + D_CNT))
    emit(_BNE(0x04, T0, None), tgt="end")  # beqz $t0, .end
    emit(_NOP)
    emit(_J(0x03, None), tgt=TICK_ENTRY)  # jal TICK_ENTRY
    emit(_NOP)
    emit(_LUI(AT, (CAVE >> 16) & 0xFFFF))
    emit(_LW(T1, AT, (CAVE & 0xFFFF) + D_PUMP))
    emit(_ADDIU(T1, T1, 1))
    emit(_SW(T1, AT, (CAVE & 0xFFFF) + D_PUMP))
    emit(_J(0x02, None), tgt="ploop")  # b .ploop
    emit(_NOP)

    emit(_LUI(AT, (CAVE >> 16) & 0xFFFF), label="end")
    emit(_SW(0, AT, (CAVE & 0xFFFF) + D_DEPTH))

    # .exec: redo the hooked instruction with the post-pump counter, then
    # fall into RESUME exactly as the retail instruction would have.
    emit(_LUI(V0, 0x800F), label="exec")
    emit(_LHU(V0, V0, 0x7DE8))
    emit(_J(0x02, None), tgt=RESUME)  # j RESUME
    emit(_NOP)

    out = bytearray()
    for i, (word, tgt) in enumerate(ins):
        if tgt is not None:
            addr = tgt if isinstance(tgt, int) else CAVE + labels[tgt] * 4
            op = word >> 26
            if op in (0x04, 0x05):  # beqz/bnez: PC-relative
                imm = ((addr - (CAVE + i * 4 + 4)) >> 2) & 0x03FFFFFF
            else:  # j/jal: absolute
                imm = (addr >> 2) & 0x03FFFFFF
            word = word & 0xFC000000 | imm
        out += word.to_bytes(4, "little")
    return bytes(out), bytes(16)


def patch_engine(sac: bytes) -> bytes:
    """SAC engine -> the shipped engine, including the skip hook."""
    out = bytearray(sac)
    if len(out) != ENGINE:
        raise ValueError(f"BATTLE.X is {len(out)} bytes, expected {ENGINE}")
    if bytes(out[HOOK_OFFSET:HOOK_OFFSET + 4]) != HOOK_RETAIL:
        raise ValueError("hook site drifted from the retail lhu")
    c0 = CAVE - 0x800A0000
    if any(out[c0:c0 + CAVE_LEN]):
        raise ValueError("cave region is not zero padding")
    code, data = assemble_cave()
    out[c0:c0 + len(code)] = code
    out[c0 + D_DEPTH:c0 + D_DEPTH + len(data)] = data
    out[HOOK_OFFSET:HOOK_OFFSET + 4] = _J(0x03, CAVE).to_bytes(4, "little")
    return bytes(out)
