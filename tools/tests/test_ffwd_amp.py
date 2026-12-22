"""Tests for tools/ffwd_amp.py (the episode-accelerate hook, edit 8 v30).

The hook replaces the dispatcher's cutscene clock store (`sw $v0, 0x1568($at)`
at 0x8003D854) with a jump into a cave that stores clock+AMPLIFY while the
beat machine is in an episode (state word 0x80095DD4 == 2) and replays the
retail +1 store otherwise. A small MIPS interpreter runs the assembled cave
against a fake beat-machine state word: in an episode (amplified store),
outside an episode (one retail store), each asserting the clock word and that
the cave touches nothing else - no stack, no registers beyond its $t8/$t9
scratch, no SIO0. The v29 chord gate is gone: the game never polls the pad
into a readable word mid-episode (work/qa_amp_limcin), so there is no pad
input for these tests to fake.

The patch tests use a synthetic base with the retail store and delay slot
written in. Edit 6's boot-time SIO0 bit-bang bricked the game's pad init, so
a test pins the absence of any 0x1F8010xx access.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ffwd_amp


def _sign(imm: int) -> int:
    """Sign-extend a 16-bit immediate (offsets and branches; lui/andi are unsigned)."""
    return imm - 0x10000 if imm & 0x8000 else imm


CALLER = 0x80040000  # the fake caller's return address ($ra sentinel)
SP0 = 0x801F0000
CLOCK0 = 100  # the cutscene clock word's initial value

# registers the cave may clobber (its documented scratch), with sentinels
_SCRATCH = ((ffwd_amp.T8, 0xDEAD0004), (ffwd_amp.T9, 0xDEAD0005))
# registers the cave must leave alone entirely
_PRESERVED = (
    (ffwd_amp.RA, CALLER),
    (ffwd_amp.SP, SP0),
    (0, 0xBEEF0000),  # $zero reads zero, never written
    # census candidates: the cave only reads these, so they keep sentinels
    (ffwd_amp.AT, 0x80050000),  # the dispatcher's $at at cave entry
    (ffwd_amp.V0, 0x10000002),
    (ffwd_amp.V1, 0x10000003),  # ($v1 is the menu shape's span scratch)
    (ffwd_amp.A0, 0x10000004),  # ($a0 is the menu shape's reset scratch)
    (ffwd_amp.A1, 0x10000005),
)


def _synth_exe() -> bytearray:
    """A synthetic exe: the retail store and delay slot written in, everything
    else zero (the cave region and the bystander bytes)."""
    base = bytearray(ffwd_amp.file_offset(ffwd_amp.CAVE) + ffwd_amp.CAVE_LEN)
    off = ffwd_amp.file_offset(ffwd_amp.SITE)
    base[off : off + 4] = ffwd_amp.SITE_RETAIL
    base[off + 4 : off + 8] = ffwd_amp.DELAY_RETAIL
    return base


# --- patch tests -----------------------------------------------------------


def test_patch_exe_hooks_the_dispatcher_and_writes_the_cave() -> None:
    base = _synth_exe()
    out = ffwd_amp.patch_exe(bytes(base))
    off = ffwd_amp.file_offset(ffwd_amp.SITE)
    hook = int.from_bytes(out[off : off + 4], "little")
    assert hook >> 26 == 0x02  # j
    assert (hook & 0x03FFFFFF) << 2 | 0x80000000 == ffwd_amp.CAVE
    code = ffwd_amp.assemble_cave()
    c0 = ffwd_amp.file_offset(ffwd_amp.CAVE)
    assert out[c0 : c0 + len(code)] == code
    diff = {i for i in range(len(base)) if out[i] != base[i]}
    assert diff <= set(range(off, off + 4)) | set(range(c0, c0 + len(code)))


def test_hook_site_drift_is_rejected() -> None:
    base = _synth_exe()
    base[ffwd_amp.file_offset(ffwd_amp.SITE)] ^= 0xFF
    with pytest.raises(ValueError):
        ffwd_amp.patch_exe(bytes(base))


def test_delay_slot_drift_is_rejected() -> None:
    base = _synth_exe()
    base[ffwd_amp.file_offset(ffwd_amp.SITE) + 4] ^= 0xFF
    with pytest.raises(ValueError):
        ffwd_amp.patch_exe(bytes(base))


def test_occupied_cave_is_rejected() -> None:
    base = _synth_exe()
    base[ffwd_amp.file_offset(ffwd_amp.CAVE) + 8] = 1
    with pytest.raises(ValueError):
        ffwd_amp.patch_exe(bytes(base))


def test_cave_is_within_its_region() -> None:
    code = ffwd_amp.assemble_cave()
    assert len(code) <= ffwd_amp.CAVE_LEN


def test_cave_never_touches_sio0() -> None:
    """Edit 6's boot-time bit-bang bricked the game's pad init (v25/v26):
    no word of the cave may address the 0x1F8010xx serial registers."""
    for code in (ffwd_amp.assemble_cave(), ffwd_amp.assemble_cave(census=True)):
        for i in range(0, len(code), 4):
            word = int.from_bytes(code[i : i + 4], "little")
            assert (word >> 16) & 0xFFFF != 0x1F80, hex(word)


# --- mini MIPS interpreter: runs the cave against a fake state -------------


class _Regs(dict):
    """$0 is hardwired to zero: writes to it discard, reads return 0.

    The menu shape's reset stores $0; a plain dict lets $0 hold its init
    sentinel, so the reset stores the sentinel into the span word."""

    def __setitem__(self, key: int, value: int) -> None:
        if key:
            super().__setitem__(key, value)

    def __getitem__(self, key: int) -> int:
        return 0 if key == 0 else super().__getitem__(key)


class _Machine:
    """Sparse word memory and the opcodes the cave uses.

    Models the MIPS I load delay slot (Session 24): the instruction riding
    directly after a load reads the OLD register value, and the load result
    becomes visible after that slot instruction - unless the slot instruction
    writes the same register, whose writeback is later on hardware and wins.
    PCSX-Redux and real PS1 hardware agree on this; an immediate-write model
    hides guard bugs (the cave's lhu/addiu pair tested the lui base on
    hardware while every test passed).
    """

    def __init__(
        self,
        state: int = ffwd_amp.STATE_EPISODE,
        counters: bool = False,
        irq_clobbers: bool = False,
        force: bool = False,
        state_word: int = ffwd_amp.STATE_WORD,
        census: bool = False,
        mask: bool = True,
        st_check: bool = False,
        menu_check: bool = False,
        menu: int = ffwd_amp.MENU_CLOSED,
        mode: int = 2,  # main-menu battle phase
        pad: int = ffwd_amp.L2_BIT,  # L2 held: the gate test toggles it
    ) -> None:
        self.mem = {
            ffwd_amp.CLOCK: CLOCK0,
            state_word: state,
        }
        if menu_check:
            self.mem[ffwd_amp.MENU_WORD] = menu
            self.mem[ffwd_amp.MODE_WORD] = mode
            self.mem[ffwd_amp.PAD_WORD] = pad
            mask = False  # the assembler rejects the masked menu shape by contract
        code = ffwd_amp.assemble_cave(
            counters,
            force=force,
            state_word=state_word,
            census=census,
            mask=mask,
            st_check=st_check,
            menu_check=menu_check,
        )
        for i in range(0, len(code), 4):
            self.mem[ffwd_amp.CAVE + i] = int.from_bytes(code[i : i + 4], "little")
        self.init_keys = set(self.mem)
        self.regs = _Regs({r: s for r, s in _SCRATCH + _PRESERVED})
        # $k0 is scratch outside the preserved contract (the mask sequence and
        # the menu shape both clobber it); the model still needs it resident.
        self.regs[ffwd_amp.K0] = 0xDEAD0006
        self.clock_writes: list[int] = []
        self.pc = ffwd_amp.CAVE
        self.steps = 0
        self.irq_clobbers = irq_clobbers
        self.cop0_status = 0
        self._pend: tuple[int, int] | None = None

    def _load(self, addr: int) -> int:
        return self.mem.get(addr, 0)

    def _slot(self, addr: int) -> None:
        """Run the instruction in a taken branch's delay slot: MIPS I executes
        it whether or not the branch is taken. Shapes that ride work into a
        delay slot (the menu shape's two +1 addius) depend on this."""
        old = self.pc
        self.pc = addr
        self.step()
        self.pc = old

    def step(self) -> None:
        word = self._load(self.pc)
        op = word >> 26
        rs = (word >> 21) & 0x1F
        rt = (word >> 16) & 0x1F
        imm = word & 0xFFFF
        nxt = self.pc + 4
        self.steps += 1
        pend, self._pend = self._pend, None
        wrote: int | None = None
        if op == 0x0F:  # lui: the immediate is unsigned
            self.regs[rt] = imm << 16
            wrote = rt
            self.pc = nxt
        elif op == 0x23:  # lw
            addr = self.regs[rs] + _sign(imm)
            self._pend = (rt, self._load(addr))
            self.pc = nxt
        elif op == 0x25:  # lhu
            self._pend = (rt, self._load(self.regs[rs] + _sign(imm)) & 0xFFFF)
            self.pc = nxt
            if self.irq_clobbers and not (self.cop0_status & ffwd_amp.IM0_BIT):
                # model the VBlank handler landing mid-window and leaving
                # $t8 holding a pointer-ish value. With IRQ0 masked the entry
                # defers past the tail's restore, so the clobber only lands
                # on the unmasked shape. (The value Session 21 attributed to
                # this handler was re-diagnosed in Session 24 as the load
                # delay slot; the model stays as a handler-clobber defence
                # test for the v30 mask.) The handler lands after the load's
                # writeback, so it also cancels the pending load result.
                self.regs[rt] = 0x8008FFFE
                self._pend = None
        elif op == 0x2B:  # sw
            addr = self.regs[rs] + _sign(imm)
            self.mem[addr] = self.regs[rt]
            if addr == ffwd_amp.CLOCK:
                self.clock_writes.append(self.regs[rt])
            self.pc = nxt
        elif op == 0x09:  # addiu
            self.regs[rt] = (self.regs[rs] + _sign(imm)) & 0xFFFFFFFF
            wrote = rt
            self.pc = nxt
        elif op == 0x0C:  # andi: the immediate is unsigned
            self.regs[rt] = self.regs[rs] & imm
            wrote = rt
            self.pc = nxt
        elif op == 0x0D:  # ori: the immediate is unsigned
            self.regs[rt] = self.regs[rs] | imm
            wrote = rt
            self.pc = nxt
        elif op == 0x0E:  # xori: the immediate is unsigned
            self.regs[rt] = self.regs[rs] ^ imm
            wrote = rt
            self.pc = nxt
        elif op == 0x0B:  # sltiu: I-format, dest in the rt field
            self.regs[rt] = int((self.regs[rs] & 0xFFFFFFFF) < imm)
            wrote = rt
            self.pc = nxt
        elif op == 0x10:  # cop0: the mask sequence only moves $12
            if word & 0x3F == 0:  # mfc0
                self.regs[rt] = self.cop0_status
                wrote = rt
            elif word & 0x3F == 4:  # mtc0
                self.cop0_status = self.regs[rt]
            else:
                raise AssertionError(f"unimplemented cop0 op at {self.pc:08x}")
            self.pc = nxt
        elif op == 0x05:  # bne: the delay slot runs whether taken or not
            taken = self.regs[rs] != 0
            if taken:
                self._slot(nxt)
            self.pc = nxt + (_sign(imm) << 2) if taken else nxt
        elif op == 0x04:  # beq: the delay slot runs whether taken or not
            taken = self.regs[rs] == 0
            if taken:
                self._slot(nxt)
            self.pc = nxt + (_sign(imm) << 2) if taken else nxt
        elif op == 0x02:  # j: the delay slot always runs
            self._slot(nxt)
            self.pc = (self.pc & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
        elif word == 0:  # nop
            self.pc = nxt
        else:
            raise AssertionError(f"unimplemented opcode {word:08x} at {self.pc:08x}")
        if pend is not None and wrote != pend[0]:
            # the slot instruction did not write the loaded register: the
            # load result is visible from here on. A slot instruction that
            # writes it wins (later writeback on hardware).
            self.regs[pend[0]] = pend[1]

    def run(self, limit: int = 100) -> bool:
        self.steps = 0  # one cave entry per run: the cap is per entry
        while self.pc != ffwd_amp.RESUME and self.steps < limit:
            self.step()
        return self.pc == ffwd_amp.RESUME


def _frames(m: _Machine, n: int) -> None:
    """n cave entries: the hook re-enters at the site every frame."""
    for _ in range(n):
        m.pc = ffwd_amp.CAVE
        assert m.run(), f"cave did not reach the resume point ({m.steps} steps)"


def _run_cave(
    state: int = ffwd_amp.STATE_EPISODE,
    counters: bool = False,
    force: bool = False,
    state_word: int = ffwd_amp.STATE_WORD,
    census: bool = False,
    irq_clobbers: bool = False,
    mask: bool = True,
    st_check: bool = False,
    menu_check: bool = False,
    menu: int = ffwd_amp.MENU_CLOSED,
) -> tuple[_Machine, int]:
    m = _Machine(
        state,
        counters,
        irq_clobbers=irq_clobbers,
        force=force,
        state_word=state_word,
        census=census,
        mask=mask,
        st_check=st_check,
        menu_check=menu_check,
        menu=menu,
    )
    assert m.run(), f"cave did not reach the resume point ({m.steps} steps)"
    return m, m._load(ffwd_amp.CLOCK)


# --- cave behaviour ----------------------------------------------------------


def test_episode_amplifies_the_clock_once() -> None:
    m, clock = _run_cave()
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.clock_writes == [CLOCK0 + ffwd_amp.AMPLIFY]
    for reg, sent in _SCRATCH + _PRESERVED:
        if reg in (ffwd_amp.T8, ffwd_amp.T9, ffwd_amp.ZERO):
            continue  # $0 is hardwired: the model discards writes to it
        assert m.regs[reg] == sent, hex(reg)
    assert m.regs[ffwd_amp.SP] == SP0
    # the only write outside the clock is the mask's saved $12 word
    assert set(m.mem) == m.init_keys | {ffwd_amp.MASK_SAVE}


def test_load_delay_slot_nop_keeps_the_guard_honest() -> None:
    """Session 24: the instruction after a load reads the OLD register on
    MIPS I (hardware and PCSX-Redux agree). Without the nop under the lhu,
    the guard's addiu tested the lui base, the bne skipped on every frame
    and the episode never accelerated - every test passed anyway because
    the machine now models the delay slot."""
    for kwargs in ({}, {"mask": False}, {"force": True}, {"st_check": True, "mask": False}):
        _, clock = _run_cave(**kwargs)
        assert clock == CLOCK0 + ffwd_amp.AMPLIFY, kwargs


def test_force_bypasses_the_guard() -> None:
    """The force knob jumps over the branch: the amplified path runs on every
    entry, episode or not (QA discriminator for guard-misread vs dead cave)."""
    for state in (0, 2, 4):
        m, clock = _run_cave(state, force=True)
        assert clock == CLOCK0 + ffwd_amp.AMPLIFY, state
        assert m.clock_writes == [CLOCK0 + ffwd_amp.AMPLIFY], state


def _open_menu_frame(m: _Machine) -> None:
    """One frame with the command menu visible: seeds the span countdown."""
    m.mem[ffwd_amp.MENU_WORD] = 0x0001
    _frames(m, 1)
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_CLOSED


def test_menu_predicate_arms_only_after_the_span_reaches_threshold() -> None:
    """Session 27 plan item 1, Session 30 edge-trigger: the hook owns the
    episode predicate. A visible-menu frame seeds the span countdown; the
    hook amplifies only after SPAN_THRESHOLD closed frames follow it, so a
    tap flash (~6 frames) can never arm the amplifier."""
    m = _Machine(menu_check=True)
    _open_menu_frame(m)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    # the clock word evolves: each frame stores the clock it loaded, +1
    _frames(m, ffwd_amp.SPAN_THRESHOLD - 1)
    assert m.clock_writes == [
        CLOCK0 + 1 + i for i in range(ffwd_amp.SPAN_THRESHOLD)
    ]
    _frames(m, 1)  # the threshold frame
    assert m.clock_writes[-1] == (
        CLOCK0 + ffwd_amp.SPAN_THRESHOLD + ffwd_amp.AMPLIFY
    )
    _frames(m, 1)  # still inside the episode: armed every frame
    assert m.clock_writes[-1] == (
        CLOCK0 + ffwd_amp.SPAN_THRESHOLD + 2 * ffwd_amp.AMPLIFY
    )
    assert (
        m._load(ffwd_amp.SPAN_WORD)
        == ffwd_amp.SPAN_SEED - ffwd_amp.SPAN_THRESHOLD  # floor hold
    )


def test_menu_field_mode_never_seeds() -> None:
    """MODE is 2 in the main menu, 1 in a submenu, 0 in field/movie
    and episodes (measured 2026-12-21/22). Only a MODE != 0
    visible-menu frame seeds; a field-mode visible word must not seed,
    or the span would arm on the next menu-closed window with no
    battle at all."""
    m = _Machine(menu_check=True, mode=0)  # field, menu word visible
    m.mem[ffwd_amp.MENU_WORD] = 0x0001
    _frames(m, 5)
    assert m._load(ffwd_amp.SPAN_WORD) == 0  # never seeded
    assert all(w == CLOCK0 + i + 1 for i, w in enumerate(m.clock_writes))
    m.mem[ffwd_amp.MODE_WORD] = 2  # battle, main menu
    _frames(m, 1)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_CLOSED
    _frames(m, ffwd_amp.SPAN_THRESHOLD)
    assert m.clock_writes[-1] == (
        CLOCK0 + 6 + ffwd_amp.SPAN_THRESHOLD - 1 + ffwd_amp.AMPLIFY
    )

def test_menu_submenu_mode_1_seeds() -> None:
    """Measured 2026-12-22: a submenu battle (Sum -> Ifrit) runs MODE=1
    throughout, never 2 - a MODE==2-only seed gate left its span at
    0xEF57 through the whole cast and L2 could not arm. MODE=1 with a
    visible menu must seed, and MODE=0 (episode) must not reseed."""
    m = _Machine(menu_check=True, mode=1)
    m.mem[ffwd_amp.MENU_WORD] = 0x0001
    _frames(m, 1)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_CLOSED
    _frames(m, ffwd_amp.SPAN_THRESHOLD)
    assert m._load(ffwd_amp.SPAN_WORD) == (
        ffwd_amp.SPAN_SEED - ffwd_amp.SPAN_THRESHOLD
    )
    # Episode phase: menu word reads 0x0000 with MODE=0 (measured
    # 2026-12-22 through the Ifrit cast) - the closed path, not the
    # open branch: span decrements (stays armed) and, L2 held by
    # default, the clock amplifies instead of holding at retail.
    before = m.clock_writes[-1]
    m.mem[ffwd_amp.MENU_WORD] = 0x0000
    m.mem[ffwd_amp.MODE_WORD] = 0
    _frames(m, 1)
    assert m._load(ffwd_amp.SPAN_WORD) == (
        ffwd_amp.SPAN_SEED - ffwd_amp.SPAN_THRESHOLD  # floor hold
    )
    assert m.clock_writes[-1] == before + ffwd_amp.AMPLIFY


def test_menu_never_arms_without_a_prior_visible_menu() -> None:
    """Session 30: a menu-hidden span that never follows a visible menu
    (battle intro, title) decrements from the boot-zero span into negative
    space and never arms - the patch13 pre-menu false positive."""
    m = _Machine(menu_check=True)  # menu CLOSED from boot, never opened
    _frames(m, 100)
    assert all(
        w == m.clock_writes[i - 1] + 1 for i, w in enumerate(m.clock_writes) if i
    )
    assert m._load(ffwd_amp.SPAN_WORD) == 0  # held at zero, never wraps


def test_menu_seeded_span_stays_armed_past_the_seed_count() -> None:
    """Regression (measured 2026-12-22): a seeded span that stayed closed
    counted down past 0 into 0xFFFFFFFF space (0xef4d on hardware) and the
    arm test went false for ~28k frames, so a cinematic starting from a
    long closed phase ran retail until the next menu seeded it. The
    countdown now holds at 0 and the amp fires on every closed frame."""
    m = _Machine(menu_check=True)  # L2 held by default
    _open_menu_frame(m)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    _frames(m, ffwd_amp.SPAN_SEED + 200)  # far past the countdown's end
    assert m._load(ffwd_amp.SPAN_WORD) == (
        ffwd_amp.SPAN_SEED - ffwd_amp.SPAN_THRESHOLD  # floor hold
    )
    assert all(
        w == m.clock_writes[i - 1] + ffwd_amp.AMPLIFY
        for i, w in enumerate(m.clock_writes)
        if i >= ffwd_amp.SPAN_THRESHOLD
    )


def test_menu_span_resets_when_the_menu_returns() -> None:
    """The span is consecutive closed frames only: one visible-menu frame
    reseeds the countdown and the amplifier disarms until it climbs again."""
    m = _Machine(menu_check=True)
    _open_menu_frame(m)
    _frames(m, ffwd_amp.SPAN_THRESHOLD - 1)
    m.mem[ffwd_amp.MENU_WORD] = 0x0001  # menu visible: reseed path
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + 1  # retail +1 store
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_CLOSED  # menu hides again
    _frames(m, ffwd_amp.SPAN_THRESHOLD - 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + 1
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + ffwd_amp.AMPLIFY


def test_menu_amp_needs_l2_held_but_span_counts_without_it() -> None:
    """User ruling 2026-12-20: L2 is the trigger. The span arms on the
    menu-closed window alone, but the amplification fires only while L2
    is held; releasing it stops the amp on the next frame and re-holding
    resumes it without re-climbing the span."""
    m = _Machine(menu_check=True, pad=0)  # L2 released from the start
    _open_menu_frame(m)
    _frames(m, ffwd_amp.SPAN_THRESHOLD + 5)
    assert all(
        w == m.clock_writes[i - 1] + 1
        for i, w in enumerate(m.clock_writes)
        if i
    )  # armed but never amplified
    m.mem[ffwd_amp.PAD_WORD] = ffwd_amp.L2_BIT  # hold L2: amp fires at once
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + ffwd_amp.AMPLIFY
    m.mem[ffwd_amp.PAD_WORD] = 0x0002  # R2 only: still retail
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + 1
    m.mem[ffwd_amp.PAD_WORD] = ffwd_amp.L2_BIT | 0x0002  # L2 among others
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + ffwd_amp.AMPLIFY


def test_menu_lock_state_seeds_and_holds() -> None:
    """MENU==0x0018 (enemy-acting input lock) seeds the span, holding it
    at SPAN_SEED through the attack: a seed from the brief MENU==1
    window before an attack armed the amp mid-attack and desynced it
    (run 10). The amp must still need a full closed span after the
    attack ends."""
    m = _Machine(menu_check=True)
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_LOCK
    _frames(m, 5)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    assert all(w == CLOCK0 + i + 1 for i, w in enumerate(m.clock_writes))
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_CLOSED  # attack over, menu hides
    _frames(m, ffwd_amp.SPAN_THRESHOLD - 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + 1
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + ffwd_amp.AMPLIFY


def test_menu_lock_episode_counts_closed() -> None:
    """MENU==0x0018 with EP_WORD==2 is a cast animation, not an enemy
    attack: the span counts down and L2 amplifies through it, instead of
    reseeding every frame and leaving only the 0xFFFF tail amplified.
    EP_WORD != 2 keeps seeding (test_menu_lock_state_seeds_and_holds)."""
    m = _Machine(menu_check=True)  # L2 held by default
    m.mem[ffwd_amp.MENU_WORD] = 0x0001  # seed via the command menu
    _frames(m, 1)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_LOCK
    m.mem[ffwd_amp.EP_WORD] = 2  # episode active: cast, not an attack
    _frames(m, ffwd_amp.SPAN_THRESHOLD - 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + 1  # still counting down
    _frames(m, 1)
    assert m.clock_writes[-1] == m.clock_writes[-2] + ffwd_amp.AMPLIFY


def test_menu_submenu_seeds_the_span() -> None:
    """MENU==0x001B (the Limit submenu) is a visible menu: it seeds the
    span like MENU==1, so a cast that ends in the submenu still arms."""
    m = _Machine(menu_check=True)
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_SUBMENU
    _frames(m, 1)
    assert m._load(ffwd_amp.SPAN_WORD) == ffwd_amp.SPAN_SEED
    m.mem[ffwd_amp.MENU_WORD] = ffwd_amp.MENU_CLOSED
    _frames(m, ffwd_amp.SPAN_THRESHOLD)
    assert m.clock_writes[-1] == (
        CLOCK0 + ffwd_amp.SPAN_THRESHOLD + ffwd_amp.AMPLIFY
    )


def test_menu_overlay_class_arms_on_the_low_half() -> None:
    """The Junon overlay rides 0x0036FFFF in the menu word: the predicate
    reads the low half, so the overlay-up episode class arms too."""
    m = _Machine(menu_check=True)
    _open_menu_frame(m)  # seed, then hide with the overlay word
    m.mem[ffwd_amp.MENU_WORD] = 0x0036FFFF
    _frames(m, ffwd_amp.SPAN_THRESHOLD)
    assert m.clock_writes[-1] == (
        CLOCK0 + ffwd_amp.SPAN_THRESHOLD + ffwd_amp.AMPLIFY
    )


def test_menu_force_bypasses_the_guard() -> None:
    """force still wins in the menu shape: the jump lands on a loaded clock,
    menu open or not (QA discriminator for the menu predicate itself)."""
    m = _Machine(menu_check=True, menu=0x0000, force=True)
    assert m.run()
    assert m.clock_writes == [CLOCK0 + ffwd_amp.AMPLIFY]


def test_guard_reads_the_configured_state_word() -> None:
    """The guard word is a knob (QA discriminator): with the EP word configured,
    the beat-state word is irrelevant and the EP word decides the path."""
    m, clock = _run_cave(0, state_word=ffwd_amp.EP_WORD)
    assert clock == CLOCK0 + 1  # EP word silent: skip path
    m, clock = _run_cave(ffwd_amp.STATE_EPISODE, state_word=ffwd_amp.EP_WORD)
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.clock_writes == [CLOCK0 + ffwd_amp.AMPLIFY]
    # the beat-state word is irrelevant to the guard once EP is configured
    m2 = _Machine(0, state_word=ffwd_amp.EP_WORD)
    m2.mem[ffwd_amp.STATE_WORD] = ffwd_amp.STATE_EPISODE
    assert m2.run()
    assert m2.clock_writes == [CLOCK0 + 1]
    m3 = _Machine(ffwd_amp.STATE_EPISODE, state_word=ffwd_amp.EP_WORD)
    m3.mem[ffwd_amp.EP_WORD] = 0
    assert m3.run()
    assert m3.clock_writes == [CLOCK0 + 1]


def test_outside_an_episode_the_retail_store_runs() -> None:
    """The clock must not be amplified while no episode paces it."""
    for state in (0, 1, 3, 4):
        m, clock = _run_cave(state)
        assert clock == CLOCK0 + 1, state
        assert m.clock_writes == [CLOCK0 + 1], state
        assert m.regs[ffwd_amp.SP] == SP0
        assert set(m.mem) == m.init_keys | {ffwd_amp.MASK_SAVE}


def test_interrupt_clobber_cannot_defeat_the_guard() -> None:
    """The v30 mask covers the guard window: with IRQ0 masked the VBlank
    clobber defers past the tail's exact $12 restore, so the in-episode
    guard reads the true state and amplifies (qa_ampst2 used to observe the
    clobber defeating an unmasked guard). The saved word comes back exactly,
    and the unmasked A/B shape reproduces the pre-fix defect."""
    m = _Machine(ffwd_amp.STATE_EPISODE, irq_clobbers=True)
    assert m.run()
    assert m._load(ffwd_amp.CLOCK) == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.cop0_status == 0
    m2 = _Machine(0, irq_clobbers=True)  # outside an episode: still +1
    assert m2.run()
    assert m2._load(ffwd_amp.CLOCK) == CLOCK0 + 1
    assert m2.cop0_status == 0
    _, clock = _run_cave(ffwd_amp.STATE_EPISODE, irq_clobbers=True, mask=False)
    assert clock == CLOCK0 + 1  # unmasked: the clobber lands, guard loses


def test_st_check_stores_the_tested_value_in_the_guard_slot() -> None:
    """The st_check word is the value the branch actually tested, stored in
    the guard slot (Session 21's gv word, in the claim slack past the body):
    in-episode 0, outside -2. The knob is unmasked-only."""
    m, clock = _run_cave(ffwd_amp.STATE_EPISODE, st_check=True, mask=False)
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.mem[ffwd_amp.CNT_ENT + 8] == 0
    m2, clock2 = _run_cave(0, st_check=True, mask=False)
    assert clock2 == CLOCK0 + 1
    assert m2.mem[ffwd_amp.CNT_ENT + 8] == -2 & 0xFFFFFFFF


def test_diagnostic_knob_combinations_are_rejected() -> None:
    """Masked body + counters exceeds the claim; st_check + counters share
    the same slack words; st_check + mask does not fit. Build-time rejections."""
    for kwargs in (
        {"counters": True, "mask": True},
        {"st_check": True, "counters": True},
        {"st_check": True, "mask": True},
    ):
        with pytest.raises(ValueError):
            ffwd_amp.assemble_cave(**kwargs)
    assert len(ffwd_amp.assemble_cave(st_check=True, mask=False)) <= ffwd_amp.CAVE_LEN
    assert len(ffwd_amp.assemble_cave(counters=True, mask=False)) <= ffwd_amp.CAVE_LEN


def test_menu_knob_combinations_are_rejected() -> None:
    """The menu body is exactly the 128-byte claim unmasked and owns the +128
    claim slack: the mask, the counters and both census knobs do not fit."""
    for kwargs in (
        {"counters": True},
        {"st_check": True},
        {"census": True},
    ):
        with pytest.raises(ValueError):
            ffwd_amp.assemble_cave(menu_check=True, **kwargs)
    # the menu shape forces the mask off by contract: the caller's mask knob
    # is ignored, the body still fits the claim
    assert (
        ffwd_amp.assemble_cave(menu_check=True, mask=True)
        == ffwd_amp.assemble_cave(menu_check=True)
    )
    assert len(ffwd_amp.assemble_cave(menu_check=True)) <= ffwd_amp.CAVE_LEN


def test_census_stores_entry_and_exit_values() -> None:
    """Diagnostic build: the entry and exit snapshots hold the candidate
    registers' values, so a hardware run can tell per register whether the
    VBlank handler clobbers it while the cave body runs (Session 21)."""
    for irq in (False, True):
        # the clobber model hits $t8 only: the census words stay true either
        # way; the census build deliberately drops the mask, so with the
        # clobber the guard itself loses and the clock tells the two cases
        # apart.
        m = _Machine(ffwd_amp.STATE_EPISODE, census=True, irq_clobbers=irq)
        assert m.run()
        assert m._load(ffwd_amp.CLOCK) == (
            CLOCK0 + 1 if irq else CLOCK0 + ffwd_amp.AMPLIFY
        )
        sent = {r: s for r, s in _SCRATCH + _PRESERVED}
        assert m.mem.get(ffwd_amp.CENSUS_EXIT_AT) == sent[ffwd_amp.AT], irq
        assert m.mem.get(ffwd_amp.CENSUS_EXIT_V0) == sent[ffwd_amp.V0], irq
        for addr in (ffwd_amp.CENSUS_ENT_V1, ffwd_amp.CENSUS_EXIT_V1):
            assert m.mem.get(addr) == sent[ffwd_amp.V1], (irq, addr)
        for addr in (ffwd_amp.CENSUS_ENT_A0, ffwd_amp.CENSUS_EXIT_A0):
            assert m.mem.get(addr) == sent[ffwd_amp.A0], (irq, addr)


def test_census_build_fits_the_claim_and_is_diagnostic_only() -> None:
    # the body must stop where the census words begin
    assert len(ffwd_amp.assemble_cave(census=True)) <= ffwd_amp.CENSUS - ffwd_amp.CAVE
    for kwargs in ({"counters": True}, {"st_check": True}):
        with pytest.raises(ValueError):
            ffwd_amp.assemble_cave(census=True, **kwargs)


def test_counter_counts_cave_entries() -> None:
    """Diagnostic build: ENT counts cave entries, in and outside an episode.
    Unmasked: counters+mask does not fit the claim (build-time rejection)."""
    m, clock = _run_cave(counters=True, mask=False)
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.mem[ffwd_amp.CNT_ENT] == 1
    m2 = _Machine(0, counters=True, mask=False)  # outside: still an entry
    assert m2.run()
    assert m2._load(ffwd_amp.CLOCK) == CLOCK0 + 1
    assert m2.mem[ffwd_amp.CNT_ENT] == 1
