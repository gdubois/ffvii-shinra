"""Edit 8 v27 - the L2+R2 hold-to-accelerate hook, cutscene clock-store amplification.

The dispatcher at 0x8003D828 advances the cutscene clock word 0x80051568 by one
per frame (the store at 0x8003D854, `sw $v0, 0x1568($at)`, is the single
per-frame writer outside the boot-time zeroing site at 0x8003D2FF4). Every
cutscene class - limit breaks, summons, episodes - is paced by that clock, so
one hook covers all of them. While the decoded pad chord (L2+R2) is held and
the beat machine is in an episode (state word 0x80095DD4 == 2), the hooked
store lands clock+AMPLIFY instead of clock+1; every other call replays the
retail +1 store verbatim. The lever was validated by direct RAM poke before
the code hook existed: K=2 triples the clock-driven fraction and the victory
frames stay byte-identical (qa_clkamp_ctrl vs qa_clkamp_k2).

v27 (2026-12-17) moves the cave off 0x8004B9A0 and fixes the cave contract:

* The old span is runtime-LIVE. A poison A/B (0xDEADBEEF over the claim, site
  hook off) hangs the episode; the shipped cave bytes stall it with the clock
  pinned at -1 and the cave's own entry counter at zero, while zeros are clean.
  That triple is a null-terminated callback chain walked at episode entry:
  zero terminates, any other word is called as a function. File-zero padding
  is not runtime-dead space in this game; both former claims (0x8004B9A0 and
  the BATTLE.X gap 0x800F1E78) died this way or to beat-driven gate timing.
* The new span 0x80062390..0x800623F0 (128 bytes) is an EXE file zero run that
  is also zero in the three hook-free episode dumps (work/qa_reldump
  ram_f2000/f3000/f5000) and survived the poison A/B over the whole Junon
  episode window (work/qa_ffwd_p_80062390: episode completes, clock slope
  identical to control). 0x8005238B (261 bytes) is the spare.
* The store's delay slot (0x8003D858, `lui $v0, 0x8005`) executes before the
  cave and clobbers $v0, so the cave reloads the clock from memory instead of
  trusting $v0 - the defect behind the mid-episode restore hangs. The cave
  clobbers only $t8/$t9, dead across the site (the dispatcher prologue 0x8003
  D830-0x8003D84C touches only $s0/$s1/$ra/$sp/$v0/$at) and caller-saved by
  the ABI; it never touches the stack.
"""
TEXT = 0x80010000  # PS-X EXE text load address
HEADER = 0x800  # exe header size; text starts at file offset 0x800

SITE = 0x8003D854  # sw $v0, 0x1568($at) - the per-frame cutscene clock store
SITE_RETAIL = bytes.fromhex("681522ac")  # 0xAC221568, little-endian
DELAY_RETAIL = bytes.fromhex("681502 3c".replace(" ", ""))  # 0x3C028005 lui $v0
RESUME = 0x8003D858  # the store's delay slot: retail resumes here after the cave
CLOCK = 0x80051568  # the cutscene clock word the store increments
STATE_WORD = 0x80095DD4  # beat-machine state halfword: 2 = in an episode
STATE_EPISODE = 2
# Cave span: EXE file zero run, zero in the three episode dumps, poison-clean
# over the Junon episode window (see the module docstring). The 21-word cave
# is 84 bytes; the claim keeps 44 bytes of slack for a future second hook.
CAVE = 0x80062390
CAVE_LEN = 128
AMPLIFY = 4  # clock counts per frame while the chord is held (lever-validated)
PAD_WORD = 0x80062D78  # the game's decoded pad halfword, active high
DECODED_CHORD = 0x0003  # L2 (bit 0) | R2 (bit 1)

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ANDI = lambda rt, rs, imm: ((0x0C << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_BNE = lambda rs: ((0x05 << 26) | (rs << 21))  # imm16 set by the resolver
_J = lambda op: (op << 26)  # target set by the resolver
_NOP = 0

T8, T9 = 24, 25  # amplifier scratch: caller-saved, dead across the site
RA = 31
SP = 29
ZERO = 0


def assemble_cave() -> bytes:
    """The amplifier's body, hand-encoded (no assembler in this repo).

    Two-pass: instructions are appended with symbolic targets resolved at the
    end, so branch indices can never drift the way hand-counted ones did.
    Layout: guard (episode state, then chord) -> amplified store -> resume;
    the SKIP path stores the retail +1 and resumes. Both resumes are the
    store's own delay slot, whose $v0 clobber the cave never depends on.
    """
    ins: list = []  # [word, target-label-or-None]
    labels = {}

    def emit(word, label=None, tgt=None):
        if label:
            labels[label] = len(ins)
        ins.append([word, tgt])

    # reload the clock: $v0 is dead by cave entry (the delay slot clobbered it)
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_LW(T9, T8, CLOCK & 0xFFFF))
    # guard 1: in an episode (the beat machine's own state word)
    emit(_LUI(T8, (STATE_WORD >> 16) & 0xFFFF))
    emit(_LHU(T8, T8, STATE_WORD & 0xFFFF))
    emit(_ADDIU(T8, T8, -STATE_EPISODE))
    emit(_BNE(T8), tgt="skip")
    emit(_NOP)
    # guard 2: chord fully held (both bits set in the decoded active-high half)
    emit(_LUI(T8, (PAD_WORD >> 16) & 0xFFFF))
    emit(_LHU(T8, T8, PAD_WORD & 0xFFFF))
    emit(_ANDI(T8, T8, DECODED_CHORD))
    emit(_ADDIU(T8, T8, -DECODED_CHORD))
    emit(_BNE(T8), tgt="skip")
    emit(_NOP)
    # amplify: one store of clock+AMPLIFY
    emit(_ADDIU(T9, T9, AMPLIFY))
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_SW(T9, T8, CLOCK & 0xFFFF))
    emit(_NOP)  # delay slot of the resume jump
    emit(_J(0x02), tgt=RESUME)
    # skip: the retail store, verbatim
    emit(_ADDIU(T9, T9, 1), label="skip")
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_SW(T9, T8, CLOCK & 0xFFFF))
    emit(_NOP)  # delay slot of the resume jump
    emit(_J(0x02), tgt=RESUME)

    out = bytearray()
    for i, (word, tgt) in enumerate(ins):
        if tgt is not None:
            addr = tgt if isinstance(tgt, int) else CAVE + labels[tgt] * 4
            if word >> 26 == 0x05:  # bne: I-format, 16-bit word offset
                off = (addr - (CAVE + i * 4 + 4)) >> 2
                assert -(1 << 15) <= off < (1 << 15), "bne offset out of range"
                word = word & 0xFFFF0000 | (off & 0xFFFF)
            else:  # j: absolute
                word = word | ((addr >> 2) & 0x03FFFFFF)
        out += word.to_bytes(4, "little")
    return bytes(out)


def file_offset(ram: int) -> int:
    """Guest RAM address -> byte offset in the exe image."""
    return HEADER + (ram - TEXT)


def patch_exe(exe: bytes) -> bytes:
    """SAC exe -> the shipped exe, including the amplifier hook."""
    off = file_offset(SITE)
    if exe[off : off + 4] != SITE_RETAIL:
        raise ValueError(
            f"hook site drifted from the retail clock store: {exe[off : off + 4].hex()}"
        )
    if exe[off + 4 : off + 8] != DELAY_RETAIL:
        raise ValueError(
            f"delay slot drifted from the retail lui: {exe[off + 4 : off + 8].hex()}"
        )
    c0 = file_offset(CAVE)
    if any(exe[c0 : c0 + CAVE_LEN]):
        raise ValueError("cave region is not zero padding")
    code = assemble_cave()
    if len(code) > CAVE_LEN:
        raise ValueError(f"cave code {len(code)} does not fit in {CAVE_LEN}")
    out = bytearray(exe)
    out[off : off + 4] = (_J(0x02) | ((CAVE >> 2) & 0x03FFFFFF)).to_bytes(4, "little")
    out[c0 : c0 + len(code)] = code
    return bytes(out)
