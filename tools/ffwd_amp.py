"""Edit 8 v27 - the L2+R2 hold-to-accelerate hook, cutscene clock-store amplification.

The dispatcher at 0x8003D828 advances the cutscene clock word 0x80051568 by one
per frame (the store at 0x8003D854, `sw $v0, 0x1568($at)`, is the single
per-frame writer outside the boot-time zeroing site at 0x8003D2FF4). Every
cutscene class - limit breaks, summons, episodes - is paced by that clock, so
one hook covers all of them. While the beat machine is in an episode (state
word 0x80095DD4 == 2), the hooked store lands clock+AMPLIFY instead of
clock+1; every other call replays the retail +1 store verbatim. The lever was
validated by direct RAM poke before the code hook existed: K=2 triples the
clock-driven fraction and the victory frames stay byte-identical
(qa_clkamp_ctrl vs qa_clkamp_k2).

v29 (2026-12-18) drops the L2+R2 chord gate: during an episode the game does
not poll the pad into any readable word. The probe (work/qa_amp_limcin,
probe_limcin) reads 0x80062D78 constant at 0x1000 per halfword through the
whole episode - with the chord held and with it released - so `& 0x0003` is
always zero, the gate never opened, and the hook ran the retail +1 path on
every frame (the inert slope). An opt-in gate needs a word that reacts to
input mid-episode; none exists, so acceleration is unconditional inside the
episode, which is what the feature ask is: limits and summons run fast.

v27 (2026-12-17) moves the cave off 0x8004B9A0 and fixes the cave contract:

* The old span is runtime-LIVE. A poison A/B (0xDEADBEEF over the claim, site
  hook off) hangs the episode; the shipped cave bytes stall it with the clock
  pinned at -1 and the cave's own entry counter at zero, while zeros are clean.
  That triple is a null-terminated callback chain walked at episode entry:
  zero terminates, any other word is called as a function. File-zero padding
  is not runtime-dead space in this game; both former claims (0x8004B9A0 and
  the BATTLE.X gap 0x800F1E78) died this way or to beat-driven gate timing.
* The store's delay slot (0x8003D858, `lui $v0, 0x8005`) executes before the
  cave and clobbers $v0, so the cave reloads the clock from memory instead of
  trusting $v0 - the defect behind the mid-episode restore hangs. The cave
  clobbers only $t8/$t9, dead across the site (the dispatcher prologue 0x8003
  D830-0x8003D84C touches only $s0/$s1/$ra/$sp/$v0/$at) and caller-saved by
  the ABI; it never touches the stack.

v28 (2026-12-18) moves the cave off 0x80062390, which the build-time cave gate
now rejects: its LE census finds a register-consistent pointer formation at
0x80042634-0x80042640 (`lui $a2/$a3, 0x8005/0x8006` + `addiu 0x2390`), i.e.
live code forms both former claims as addresses even though the v27 poison A/B
over the Junon window passed. File-zero plus one poison window is not enough
against a gate whose whole purpose is that file-zero padding is not
runtime-dead space.

* The new span 0x8004A700..0x8004A780 (128 bytes) sits in the 1020-byte
  census-clean gap [0x8004A6F0, 0x8004AAEC) of the EXE zero run at
  0x8004A6EC: `cave.validate` (little-endian) reports zero references, the
  span is file-zero and zero in the hook-free dumps (work/qa_reldump
  ram_f2000). The run's head pointer 0x8004A6EC is passed as $a1 to the
  helper at 0x80036A18 from 0x80038A00, but every case arm overwrites $a1
  from a global before use - the argument is dead, so no base+offset walk can
  reach the gap. The run's only live words, 0x8004AAEC/0x8004AAF0 (a
  `sw $zero`/`lw` pair), sit outside the gap. The 55808-byte tail run at
  0x80062E00 is rejected instead: its census-clean gaps are runtime-filled
  (non-zero in ram_f2000 where the file is zero), the same live-buffer class
  that killed 0x80062390's neighbours.
* Poison A/B over the claim in the limit-cinematic scene (0xDEADBEEF by data
  poke on a hook-free build, probe_limcin recipe) is the runtime arbiter; the
  result is recorded in docs/ffwd-re-findings.md before this hook ships.
* The 22-word cave body is 88 bytes; the claim keeps 40 bytes of slack.
"""
TEXT = 0x80010000  # PS-X EXE text load address
HEADER = 0x800  # exe header size; text starts at file offset 0x800

SITE = 0x8003D854  # sw $v0, 0x1568($at) - the per-frame cutscene clock store
SITE_RETAIL = bytes.fromhex("681522ac")  # 0xAC221568, little-endian
DELAY_RETAIL = bytes.fromhex("0580023c")  # 0x3C028005 lui $v0, 0x8005, little-endian
RESUME = 0x8003D858  # the store's delay slot: retail resumes here after the cave
CLOCK = 0x80051568  # the cutscene clock word the store increments
STATE_WORD = 0x80095DD4
EP_WORD = 0x8009C560  # episode flag halfword: 2 = in an episode (guard target)
STATE_EPISODE = 2
# Cave span: census-clean gap in the EXE zero run, file-zero and dump-zero,
# no live reference or base+offset walk (see the module docstring). The
# 17-word cave body is 68 bytes; the claim keeps 60 slack.
CAVE = 0x8004A700
CAVE_LEN = 128
AMPLIFY = 4  # clock counts per frame inside an episode (lever-validated)

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_BNE = lambda rs: ((0x05 << 26) | (rs << 21))  # imm16 set by the resolver
_J = lambda op: (op << 26)  # target set by the resolver
_NOP = 0

T8, T9 = 24, 25 # amplifier scratch: caller-saved, dead across the site
AT = 1 # $at holds 0x80050000 at cave entry (set by the dispatcher, dead after)
V0, V1, A0, A1 = 2, 3, 4, 5 # census candidates: the cave only reads these
# census words (diagnostic knob, Session 21): entry/exit snapshots of the
# candidate registers, in the claim slack past the census body. The claim
# span is boot-dead by proof: the ship build writes its code bytes there
# from the first dispatcher entry and survives, so the slack is too. The
# wider gap (0x8004A800) hung every first-25-frame run and is not used.
# $t8/$t9 are the cave's own scratch (the clock value lives in $t9 by exit),
# so the census covers the caller-saved candidates only; $t8's clobber is
# already proven by the gv word (Session 21). $at and $v0 enter the cave
# known (0x80050000, the delay-slot lui), so they need exit stores only.
CENSUS = CAVE + 136  # shortcut: diagnostic; past st_check's proven word at +132
CENSUS_EXIT_AT = CENSUS + 0
CENSUS_EXIT_V0 = CENSUS + 4
CENSUS_ENT_V1 = CENSUS + 8
CENSUS_EXIT_V1 = CENSUS + 12
CENSUS_ENT_A0 = CENSUS + 16
CENSUS_EXIT_A0 = CENSUS + 20
RA = 31
SP = 29
ZERO = 0
# diagnostic count word, inside the claim past the instrumented body
# (ffwd_skip's COUNT_CHECK pattern): ENT = cave entries. The amplified path
# needs no counter: the clock's per-frame slope is the evidence for it.
CNT_ENT = CAVE + 120


def _cnt_imm(ram: int) -> int:
    """Signed 16-bit offset from the 0x8005 page base for a count word:
    the count lives at 0x8004A7xx, one page below, so the offset is negative
    and fits the signed 16-bit field (the 0x8004 page would need +0xA778)."""
    return ram - 0x80050000


def assemble_cave(
    counters: bool = False,
    st_check: bool = False,
    force: bool = False,
    state_word: int = STATE_WORD,
    census: bool = False,
) -> bytes:
    """The amplifier's body, hand-encoded (no assembler in this repo).

    Two-pass: instructions are appended with symbolic targets resolved at the
    end, so branch indices can never drift the way hand-counted ones did.
    Layout: guard (episode state) -> amplified store -> resume; the SKIP path
    stores the retail +1 and resumes. Both resumes are the store's own delay
    slot, whose $v0 clobber the cave never depends on.

    counters=True prepends an entry counter (the ffwd_skip COUNT_CHECK
    pattern, diagnostic builds only): the body grows past the plain 68 bytes
    and the count word lives past it in the claim. $t9 is the counter base
    ($t8 holds the loaded value, and $t9 is free until the clock reload).
    """
    if census and (counters or st_check):
        raise ValueError("census is a diagnostic-only knob: no counters/st_check with it")
    ins: list = []  # [word, target-label-or-None]
    labels = {}

    def emit(word, label=None, tgt=None):
        if label:
            labels[label] = len(ins)
        ins.append([word, tgt])

    if counters:
        # entry counter: $t9 free as base, $t8 as value (the clock reload
        # below reuses both, so the counter must finish before it)
        emit(_LUI(T9, 0x8005))
        emit(_LW(T8, T9, _cnt_imm(CNT_ENT)))
        emit(_ADDIU(T8, T8, 1))
        emit(_SW(T8, T9, _cnt_imm(CNT_ENT)))

    if census:
        # entry snapshot: the unknown-entry candidates as the cave finds
        # them, so the exit stores below tell clobber from stability.
        emit(_SW(V1, AT, _cnt_imm(CENSUS_ENT_V1)))
        emit(_SW(A0, AT, _cnt_imm(CENSUS_ENT_A0)))

    # No interrupt mask here. Session 17 wrapped the guard in a di/ei pair
    # (0x4440003F/0x4440001F) to stop a VBlank clobbering $t8 in the
    # lhu..bne window, but those words are NOT valid MIPS - capstone decodes
    # both as UNDECODABLE (the R3000A has no di/ei opcode; interrupt masking
    # is a CP0 status-register sequence). Executing di as the cave's first
    # instruction raised a CPU exception and hung every hooked build at its
    # first dispatcher execution (the f400-500 stall, Session 20). The mask is
    # removed; the clobber window it targeted is re-opened and needs a valid
    # cop0 mask or a restructured guard, not a fake di/ei.
    # reload the clock: $v0 is dead by cave entry (the delay slot clobbered it)
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_LW(T9, T8, CLOCK & 0xFFFF))
    # guard 1: in an episode (the configured state word). Offsets >= 0x8000
    # sign-extend in the load, so the lui carries the extra page (0x8009C560
    # is lui 0x800A + lhu -0x3AA0, not lui 0x8009 + lhu 0xC560).
    st_hi = (state_word >> 16) + ((state_word & 0xFFFF) >> 15)
    st_lo = state_word & 0xFFFF
    emit(_LUI(T8, st_hi & 0xFFFF))
    emit(_LHU(T8, T8, st_lo & 0xFFFF))
    emit(_ADDIU(T8, T8, -STATE_EPISODE))
    if force:
        # QA knob: the guard is bypassed with a jump, so the amplified path runs
        # on every entry: a per-frame slope still at +1 then means the cave's
        # store never lands (or is overwritten), not a guard misread.
        emit(_J(0x02), tgt="amp")
    if st_check:
        # QA knob: the value the bne actually tests, per entry (the lhu
        # result after the -2). The frame-boundary probes read 0002
        # in-episode while the guard took the skip path; a nonzero word here
        # means the tested value was clobbered between lhu and branch
        # (interrupt entry into the window).
        emit(_SW(T8, AT, CNT_ENT + 4 - 0x80050000))
        emit(_NOP)
    emit(_BNE(T8), tgt="skip")
    emit(_NOP)
    # amplify: one store of clock+AMPLIFY
    emit(_ADDIU(T9, T9, AMPLIFY), label="amp")
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_SW(T9, T8, CLOCK & 0xFFFF))
    if st_check:
        # which path ran, per entry: the amplified store's own value
        emit(_SW(T9, AT, _cnt_imm(CNT_ENT + 8)))
    if not census:
        emit(_NOP)  # delay slot of the resume jump
        emit(_J(0x02), tgt=RESUME)
    if census:
        # exit snapshot, common to both paths (the amplified path falls
        # through here): a register whose exit word differs from its entry
        # word (or from its known entry value, $at/$v0) was clobbered while
        # the cave body ran. No store rides a jump delay slot: the
        # interpreter and hardware would disagree on it.
        emit(_SW(AT, AT, _cnt_imm(CENSUS_EXIT_AT)), label="tail")
        emit(_SW(V0, AT, _cnt_imm(CENSUS_EXIT_V0)))
        emit(_SW(V1, AT, _cnt_imm(CENSUS_EXIT_V1)))
        emit(_SW(A0, AT, _cnt_imm(CENSUS_EXIT_A0)))
        emit(_J(0x02), tgt=RESUME)
    # skip: the retail store, verbatim
    emit(_ADDIU(T9, T9, 1), label="skip")
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_SW(T9, T8, CLOCK & 0xFFFF))
    if st_check:
        # the skip path's own value: always clock+1 when it runs
        emit(_SW(T9, AT, _cnt_imm(CNT_ENT + 12)))
    if not census:
        emit(_NOP)  # delay slot of the resume jump
    # census: this jump's delay slot is the file-zero claim slack (a nop on
    # hardware), so the nop is omitted to keep the body at 22 words.
    emit(_J(0x02), tgt="tail" if census else RESUME)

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


def patch_exe(
    exe: bytes,
    counters: bool = False,
    st_check: bool = False,
    force: bool = False,
    state_word: int = STATE_WORD,
    census: bool = False,
) -> bytes:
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
    code = assemble_cave(counters, st_check, force, state_word, census)
    if len(code) > CAVE_LEN:
        raise ValueError(f"cave code {len(code)} does not fit in {CAVE_LEN}")
    out = bytearray(exe)
    out[off : off + 4] = (_J(0x02) | ((CAVE >> 2) & 0x03FFFFFF)).to_bytes(4, "little")
    out[c0 : c0 + len(code)] = code
    return bytes(out)
