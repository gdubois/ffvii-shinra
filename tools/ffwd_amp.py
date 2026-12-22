"""Edit 8 v27 - the hold-to-accelerate hook (chordless since v29), cutscene clock-store amplification.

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

v30 (2026-12-18) masks IRQ0 around the cave body: the Session-21 census shows
a phase-locked VBlank entry lands in the guard window (lhu..bne) on every
frame and leaves $t8 holding 0x8008FFFE, so the in-episode guard read a
clobbered word and took the skip path (the inert slope on the ship-shape
build). The entry now saves $12 to one claim-slack word (CAVE+136), masks
IRQ0, and the common tail restores the saved word exactly before resuming at
the store's delay slot. Entry is the main-loop dispatcher, so no handler is
in flight when the mask lands. The census build deliberately drops the mask
(its point is to observe mid-window clobbers); counters+mask does not fit the
128-byte claim and is rejected at build time.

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
* The cave body is 31 words (124 bytes) with the v30 mask; the claim keeps
  4 bytes of slack. The diagnostic words past the body live in the gap:
  st_check at +128, the mask's saved $12 at +136, census at +136..+156
  (census and mask are mutually exclusive shapes).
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
# menu shape is 50 words (200 bytes, force shape 212); the claim keeps
# the span word at +220.
CAVE = 0x8004A700
CAVE_LEN = 220  # menu body (200 bytes ship, 212 force) plus the span word at +220;
# the zero run past the cave is 1013 bytes, census-clean at this claim size
AMPLIFY = 4  # clock counts per frame inside an episode. Session 35
# (2026-12-22) measured the felt gain: 8x clock is only 18% faster
# wall time vs ~16% at 4x - the script steps <=1/VBlank, so the
# factor saturates. 4x keeps the same felt speed with half the
# clock-jump size for unit-step/equality clock consumers.
# Session 27 plan item 1: the episode predicate moves into the hook. The cave
# keeps its own span counter of consecutive command-menu-closed frames (the
# menu word's low half reads FFFF while the menu is hidden; the overlay-up
# class rides 0x0036FFFF and still reads FFFF low). Edge-triggered
# (Session 30): a menu-visible frame seeds the span at SPAN_SEED and each
# closed frame decrements it; amplification arms once it falls below
# SPAN_SEED - SPAN_THRESHOLD + 1. A menu-hidden span that never follows a
# visible menu (battle intro, title) decrements from the boot-zero span
# into negative space and never arms; a 6-frame tap flash never arms either.
MENU_WORD = 0x800F3896 # command-menu word: low half FFFF == menu hidden
MENU_CLOSED = 0xFFFF
# Visible for seeding: 1 (interactive) or 0x001B (Limit submenu).
# 0x0018 locks input during a cast confirm or an enemy attack: it seeds
# only when EP_WORD != 2 (enemy attack); an episode's 0x0018 counts closed
# so the amp runs through the whole cast, not just the 0xFFFF tail.
MENU_LOCK = 0x0018
MENU_SUBMENU = 0x001B
# Seeding range: MENU < 0x001C covers 1, 0x18 and 0x1B; 0xFFFF (hidden)
# and every value >= 0x1C count closed. See the predicate comment.
MENU_SEED_LIMIT = 0x001C
SPAN_THRESHOLD = 30 # consecutive closed frames after a visible menu to arm
SPAN_SEED = 0x7FFF # span value a visible-menu frame loads (countdown start)
# Battle mode word: 2 in the main menu, 1 in a submenu/confirm
# (measured 2026-12-22: the Ifrit state runs MODE=1 throughout its
# live battle and 0 through the episode; 2026-12-21 main-menu
# polling read 2 every frame), 0 in field/movie and episodes.
# The seed fires on any live phase (MODE != 0): a MODE==2-only
# gate never seeded submenu battles, so their span decremented
# from boot-zero into negative space and never armed. A load-phase
# seed is decremented away by the long FFFF intro before any cast
# can follow, and episodes read 0, so they never reseed mid-cast.
MODE_WORD = 0x800F7DAA
# Span word lives in the claim slack past the body: the same
# boot-dead gap the masked ship shape's MASK_SAVE (+136) proof covers.
SPAN_WORD = CAVE + CAVE_LEN
# Port-1 decoded pad halfword (active high, ffwd_skip): L2 is bit 0 and
# is unused by the game in battle/menu, so the hold is inert input.
PAD_WORD = 0x80062D78
L2_BIT = 0x0001

# MIPS encodings used below (op, rs, rt, imm16)
_LUI = lambda rt, imm: ((0x0F << 26) | (rt << 16) | (imm & 0xFFFF))
_LW = lambda rt, rs, imm: ((0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_LHU = lambda rt, rs, imm: ((0x25 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SW = lambda rt, rs, imm: ((0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ADDIU = lambda rt, rs, imm: ((0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ORI = lambda rt, rs, imm: ((0x0D << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_XORI = lambda rt, rs, imm: ((0x0E << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_ANDI = lambda rt, rs, imm: ((0x0C << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF))
_SLTIU = lambda rt, rs, imm: (  # sltiu is opcode 0x0B (ori is 0x0D)
    (0x0B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
)
_MFC0 = lambda rt, rd: ((0x10 << 26) | (rt << 16) | (rd << 11))
_MTC0 = lambda rt, rd: ((0x10 << 26) | (rt << 16) | (rd << 11) | 0x04)
_BNE = lambda rs: ((0x05 << 26) | (rs << 21))  # imm16 set by the resolver
_BEQ = lambda rs: ((0x04 << 26) | (rs << 21))  # imm16 set by the resolver
_J = lambda op: (op << 26)  # target set by the resolver
_NOP = 0

T8, T9 = 24, 25 # amplifier scratch: caller-saved, dead across the site
K0 = 26 # $k0: the mask sequence's scratch, caller-saved, dead across the site.
# Register 28 is $gp, callee-saved: the old value clobbered it on every
# dispatcher call and stalled the opening battle's menu (Session 31).
CP0_STATUS = 12  # $12: interrupt-enable bitmask; PSX VBlank = IRQ0 = bit 8
IM0_BIT = 0x0100
MASK_SAVE = CAVE + 136  # one word of claim slack holding the pre-cave $12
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
    mask: bool = True,
    menu_check: bool = False,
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
    if counters and mask:
        # the masked body is 140 bytes: the count word at +120 would land
        # inside it. Diagnostic shapes only, so the pair is rejected instead
        # of growing the claim.
        raise ValueError("counters+mask does not fit the 128-byte claim")
    if st_check and counters:
        # both diagnostic words live in the same claim slack past the body
        raise ValueError("st_check and counters share the claim slack words")
    if st_check and mask:
        # the masked body plus the guard-slot store is 34 words: over the
        # claim. The knob's diagnostic value is on the unmasked shape, where
        # the clobber window is open anyway.
        raise ValueError("st_check needs mask=False: the store does not fit")
    if census:
        # the census window is deliberately unmasked: its whole point is to
        # observe what the VBlank handler does to registers mid-window.
        mask = False
    if menu_check:
        # the 39-word menu body (156 bytes) does not fit beside the mask's
        # seven words plus its tail restore in the 160-byte claim. The clobber
        # root cause was the load delay slot (Session 23), not the handler, so
        # the menu shape ships unmasked and the DS census watches the clock.
        mask = False
    if menu_check and (counters or st_check or census):
        # the span word occupies the +160 claim slack the diagnostics reuse.
        raise ValueError("menu_check needs the claim slack: no counters/st_check/census")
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
        emit(_NOP)  # load delay slot: the addiu must not ride the lw
        emit(_ADDIU(T8, T8, 1))
        emit(_SW(T8, T9, _cnt_imm(CNT_ENT)))

    if census:
        # entry snapshot: the unknown-entry candidates as the cave finds
        # them, so the exit stores below tell clobber from stability.
        emit(_SW(V1, AT, _cnt_imm(CENSUS_ENT_V1)))
        emit(_SW(A0, AT, _cnt_imm(CENSUS_ENT_A0)))

    # Interrupt mask at cave entry (v30, Session 23): kept from the shipped
    # shape after Session 24 re-diagnosed its rationale - the "$t8 lost to a
    # phase-locked VBlank entry" clobber theory (Session 21) was the MIPS I
    # load delay slot, fixed by the nop below the lhu, not by the mask. The
    # mask still defers a VBlank landing mid-window (lui..lhu base clobber),
    # so it stays: $12 is saved to one claim-slack word, IRQ0 masked, and the
    # saved word restored at the common tail. Entry is at the main-loop
    # dispatcher, so no handler can be in flight when the mask lands - the
    # deferral is deterministic. The Session-17 di/ei pair
    # (0x4440003F/0x4440001F) was NOT valid MIPS and hung every hooked build
    # at its first dispatcher execution (Session 20); this is the real CP0
    # sequence that replaced it.
    if mask:
        emit(_MFC0(K0, CP0_STATUS))
        emit(_NOP)
        emit(_SW(K0, AT, _cnt_imm(MASK_SAVE)))
        emit(_NOP)
        emit(_ORI(K0, K0, IM0_BIT))
        emit(_NOP)
        emit(_MTC0(K0, CP0_STATUS))
        emit(_NOP)
    if menu_check:
        # Session 27 plan item 1: the episode predicate lives in the hook;
        # Session 30 makes it edge-triggered and MODE-gated. Per frame: a
        # menu-visible frame at MODE != 0 (battle: 2 main menu, 1 submenu)
        # seeds the span
        # word at SPAN_SEED; each menu-closed frame decrements it and
        # amplifies once it falls below SPAN_SEED - SPAN_THRESHOLD + 1. A
        # hidden span that never follows an interactive visible menu
        # (battle intro, title, load-phase menu build) decrements from the
        # boot-zero span into negative space and never arms. 50 words =
        # 200 bytes (force shape 212), inside the 220-byte claim; the
        # span word sits at +220. All exits (amp, open, skip) converge
        # on one shared clock store. Delay-slot exact: the
        # entry load needs no nop (nothing reads $t9 until the +1),
        # the first dispatch BEQ's delay slot carries the MENU==0
        # SLTIU and the second BEQ's delay slot the span load, the
        # +1 addiu rides the armed test's branch delay slot (every
        # path that reaches it wants +1: skip stores +1, amp falls
        # through to +(AMPLIFY - 1) more), and the final j RESUME's
        # delay slot is a claim slack word: zero, i.e. nop. The L2 gate
        # sits between the armed test and the +(AMPLIFY - 1), so the
        # span counts with or without the hold.
        # Seeding means MENU < MENU_SEED_LIMIT and nonzero: 1
        # (interactive), 0x0018 (confirm-pending transition,
        # probe_lock18) and 0x001B (Limit submenu). MENU==0 is the
        # episode (measured 2026-12-22) and takes the closed path.
        # 0x0018 seeds too, on purpose: holding the span at SPAN_SEED
        # through an enemy attack keeps the amp disarmed until the
        # menu truly hides (0xFFFF, the cinematic window). A seed from
        # the brief MENU==1 window before an attack armed the amp
        # mid-attack and desynced it (Session 30, run 10). The
        # 0x0019/0x001A gap values are unobserved in any battle state.
        emit(_LUI(T8, 0x8005))
        emit(_LW(T9, T8, CLOCK & 0xFFFF))
        if force:
            # QA discriminator: bypass the menu guard from a known clock.
            # The delay slot must stay a nop: the clock load above is
            # still pending, and an addiu there would read the old $t9
            # and swallow the load. The landing word adds the +1.
            emit(_J(0x02), tgt="ampf")
            emit(_NOP)
        emit(_LUI(K0, (MENU_WORD >> 16) & 0xFFFF))
        emit(_LHU(K0, K0, MENU_WORD & 0xFFFF))
        emit(_NOP)
        # Dispatch: MENU >= 0x1C (hidden) and MENU == 0 (episode - the
        # cinematic reads 0x0000, measured 2026-12-22) both take the
        # closed branch; only nonzero values below 0x1C (1, 0x7, 0x18,
        # 0x1B) are menu-up. The second SLTIU rides the first branch's
        # delay slot, so the zero test costs one word. (The state word
        # cannot discriminate here: 0x80095DD4 is cleared before this
        # store phase - Session 17.)
        emit(_SLTIU(A0, K0, MENU_SEED_LIMIT))
        if force:
            # Diagnostic shape: entry J skips dispatch entirely.
            emit(_BEQ(A0), tgt="closed")
            emit(_LW(V1, T8, _cnt_imm(SPAN_WORD)), label="closed")  # delay slot
        else:
            emit(_BEQ(A0), tgt="closed")
            emit(_SLTIU(A0, K0, 1))  # delay slot: 1 iff MENU == 0
            emit(_BEQ(A0), tgt="openchk")  # delay slot: span load below
            emit(_LW(V1, T8, _cnt_imm(SPAN_WORD)), label="closed")  # $v1 span value
        emit(_NOP)
        # Floor hold at the arm level: a seeded span counts down to
        # SPAN_SEED - SPAN_THRESHOLD and stays there (armed); a
        # never-seeded span sits at 0 and never arms (the pre-menu false
        # positive). Without the floor the countdown ran away past 0 into
        # 0xFFFFFFFF space (measured 0xef4d, 2026-12-22) and the arm test
        # went false for ~28k frames, so a summon cinematic starting from
        # a long closed phase ran retail until the next menu seeded it.
        # $a0, not $t8: the store below still needs $t8's 0x8005 page.
        emit(_SLTIU(A0, V1, SPAN_SEED - SPAN_THRESHOLD + 1))
        emit(_BNE(A0), tgt="store")  # V1 <= floor: store unchanged
        emit(_NOP)  # delay slot
        emit(_ADDIU(V1, V1, -1))
        emit(_SW(V1, T8, _cnt_imm(SPAN_WORD)), label="store")  # T8 keeps the 0x8005 page
        # Armed iff the span sits exactly at the floor: the countdown
        # decrements by 1 from SPAN_SEED, so it lands there exactly, and
        # the floor hold keeps it there. (0x7FE1 is a positive signed
        # 16-bit value, so the xori is exact.)
        emit(_XORI(T8, V1, SPAN_SEED - SPAN_THRESHOLD))
        emit(_BNE(T8), tgt="skip")  # not armed: retail +1 below
        emit(_ADDIU(T9, T9, 1))  # delay slot: +1 on every path
        # L2 gate: the span arms on the menu-closed window alone, but the
        # amplification itself only fires while L2 is held (user ruling
        # 2026-12-20). The span keeps counting either way, so releasing
        # L2 stops the amp immediately and re-holding resumes it.
        emit(_LUI(T8, (PAD_WORD >> 16) & 0xFFFF))
        emit(_LHU(T8, T8, PAD_WORD & 0xFFFF))
        emit(_NOP)  # load delay slot: the andi must not ride the lhu
        emit(_ANDI(T8, T8, L2_BIT))
        emit(_BEQ(T8), tgt="skip")  # L2 not held: retail +1 below
        emit(_NOP)  # delay slot
        if force:
            emit(_J(0x02), tgt="amp")  # normal armed path skips the force +1
            emit(_NOP)  # delay slot
            emit(_ADDIU(T9, T9, 1), label="ampf")  # force landing only: its +1
        emit(_ADDIU(T9, T9, AMPLIFY - 1), label="amp")  # +AMPLIFY total
        emit(_J(0x02), tgt="skip")  # straight to the shared clock store
        emit(_NOP)
        # Confirm-pending (0x0018) with an episode active (EP_WORD == 2)
        # is a cast animation, not an enemy attack: count it closed so
        # the span arms and L2 amplifies through the whole cast instead
        # of reseeding every frame and leaving only the 0xFFFF tail
        # amplified (measured 2026-12-22: the cast runs MENU==0x0018 /
        # ep==0x0002 for ~11 s). An enemy attack reads EP_WORD != 2 and
        # keeps the seed that holds the amp disarmed mid-attack
        # (Session 30, run 10). $k0 still holds MENU here.
        emit(_XORI(A0, K0, MENU_LOCK), label="openchk")  # 0 iff MENU == 0x0018
        emit(_BNE(A0), tgt="open")  # not confirm-pending: normal seed path
        emit(_NOP)  # delay slot
        ep_hi = (EP_WORD >> 16) + ((EP_WORD & 0xFFFF) >> 15)
        emit(_LUI(A0, ep_hi & 0xFFFF))
        emit(_LHU(A0, A0, EP_WORD & 0xFFFF))
        emit(_NOP)  # load delay slot
        emit(_ADDIU(A0, A0, -STATE_EPISODE))  # 0 iff EP_WORD == 2
        emit(_BNE(A0), tgt="open")  # not an episode: seed (enemy attack)
        emit(_NOP)  # delay slot
        emit(_J(0x02), tgt="closed")  # episode confirm-pending: count closed
        emit(_NOP)  # delay slot
        emit(_ADDIU(T9, T9, 1), label="open")  # retail +1, every open frame
        emit(_LUI(A0, (MODE_WORD >> 16) & 0xFFFF))
        emit(_LHU(A0, A0, MODE_WORD & 0xFFFF))  # MODE: 2 main menu, 1 submenu, 0 else
        emit(_NOP)
        # Seed on any live battle phase (MODE != 0); 0 is field/movie/
        # episode, where a visible menu word must not reseed the span.
        emit(_SLTIU(A0, A0, 1))  # 1 iff MODE == 0
        emit(_BNE(A0), tgt="skip")  # field/episode: no seed, retail below
        emit(_ADDIU(V1, ZERO, SPAN_SEED))  # delay slot runs either way
        emit(_SW(V1, T8, _cnt_imm(SPAN_WORD)))  # $t8 still holds 0x8005 here
        emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF), label="skip")
        emit(_SW(T9, T8, CLOCK & 0xFFFF))
        emit(_J(0x02), tgt=RESUME)  # falls through: delay slot is the +120 slack zero
        return _resolve(ins, labels)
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
    # MIPS I load delay slot: the instruction after a load reads the OLD
    # register value (Session 24, hardware + PCSX-Redux agree): an addiu
    # riding the lhu here tested the lui's base and the guard failed on
    # every frame. The nop makes the load result visible to the addiu.
    emit(_NOP)
    emit(_ADDIU(T8, T8, -STATE_EPISODE))
    if force:
        # QA knob: the guard is bypassed with a jump, so the amplified path runs
        # on every entry: a per-frame slope still at +1 then means the cave's
        # store never lands (or is overwritten), not a guard misread.
        emit(_J(0x02), tgt="amp")
        emit(_NOP)  # the jump's delay slot: the branch below may not ride it
    if st_check:
        # QA knob: store the value the bne is about to test, in the claim
        # slack past the body (+128). The masked shape rejects this knob:
        # the mask closes the clobber window by construction, and the store
        # would not fit (34 words). On the unmasked shape the probe
        # compares this word against the state halfword per frame.
        emit(_SW(T8, AT, _cnt_imm(CNT_ENT + 8 - 0x80050000)))
        emit(_NOP)
    emit(_BNE(T8), tgt="skip")
    emit(_NOP)
    # amplify: one store of clock+AMPLIFY
    emit(_ADDIU(T9, T9, AMPLIFY), label="amp")
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_SW(T9, T8, CLOCK & 0xFFFF))
    emit(_NOP)  # the clock store's delay slot: a branch may not ride it
    emit(_J(0x02), tgt="tail")
    # skip: the retail store, verbatim
    emit(_ADDIU(T9, T9, 1), label="skip")
    emit(_LUI(T8, (CLOCK >> 16) & 0xFFFF))
    emit(_SW(T9, T8, CLOCK & 0xFFFF))
    emit(_NOP)  # the clock store's delay slot: a branch may not ride it
    emit(_J(0x02), tgt="tail")
    # common tail, entered by both paths: the census snapshot, then the exact
    # $12 restore, then resume at the store's delay slot. The resume jump's
    # delay slot is the nop below.
    anchor: str | None = "tail"
    if census:
        # a register whose exit word differs from its entry word (or from
        # its known entry value, $at/$v0) was clobbered while the cave body
        # ran. No store rides a jump delay slot: the interpreter and hardware
        # would disagree on it.
        emit(_SW(AT, AT, _cnt_imm(CENSUS_EXIT_AT)), label=anchor)
        emit(_SW(V0, AT, _cnt_imm(CENSUS_EXIT_V0)))
        emit(_SW(V1, AT, _cnt_imm(CENSUS_EXIT_V1)))
        emit(_SW(A0, AT, _cnt_imm(CENSUS_EXIT_A0)))
        anchor = None
    if mask:
        emit(_LW(K0, AT, _cnt_imm(MASK_SAVE)), label=anchor)
        emit(_NOP)
        emit(_MTC0(K0, CP0_STATUS))
        emit(_NOP)
        anchor = None
    if anchor:
        emit(_NOP, label=anchor)
        anchor = None
    emit(_NOP)
    emit(_J(0x02), tgt=RESUME)
    return _resolve(ins, labels)


def _resolve(ins: list, labels: dict) -> bytes:
    """Second pass: patch symbolic branch/jump targets into the encodings."""
    out = bytearray()
    for i, (word, tgt) in enumerate(ins):
        if tgt is not None:
            addr = tgt if isinstance(tgt, int) else CAVE + labels[tgt] * 4
            if word >> 26 in (0x04, 0x05):  # beq/bne: I-format, 16-bit offset
                off = (addr - (CAVE + i * 4 + 4)) >> 2
                assert -(1 << 15) <= off < (1 << 15), "branch offset out of range"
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
    mask: bool = True,
    menu_check: bool = False,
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
    code = assemble_cave(
        counters, st_check, force, state_word, census, mask, menu_check
    )
    if len(code) > CAVE_LEN:
        raise ValueError(f"cave code {len(code)} does not fit in {CAVE_LEN}")
    out = bytearray(exe)
    out[off : off + 4] = (_J(0x02) | ((CAVE >> 2) & 0x03FFFFFF)).to_bytes(4, "little")
    out[c0 : c0 + len(code)] = code
    return bytes(out)
