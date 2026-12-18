"""Tests for tools/ffwd_amp.py (the episode-accelerate hook, edit 8 v29).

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
    (ffwd_amp.V1, 0x10000003),
    (ffwd_amp.A0, 0x10000004),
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


class _Machine:
    """Sparse word memory and the opcodes the cave uses."""

    def __init__(
        self,
        state: int = ffwd_amp.STATE_EPISODE,
        counters: bool = False,
        irq_clobbers: bool = False,
        force: bool = False,
        state_word: int = ffwd_amp.STATE_WORD,
        census: bool = False,
    ) -> None:
        self.mem = {
            ffwd_amp.CLOCK: CLOCK0,
            state_word: state,
        }
        code = ffwd_amp.assemble_cave(
            counters, force=force, state_word=state_word, census=census
        )
        for i in range(0, len(code), 4):
            self.mem[ffwd_amp.CAVE + i] = int.from_bytes(code[i : i + 4], "little")
        self.init_keys = set(self.mem)
        self.regs = {r: s for r, s in _SCRATCH + _PRESERVED}
        self.clock_writes: list[int] = []
        self.pc = ffwd_amp.CAVE
        self.steps = 0
        self.irq_clobbers = irq_clobbers

    def _load(self, addr: int) -> int:
        return self.mem.get(addr, 0)

    def step(self) -> None:
        word = self._load(self.pc)
        op = word >> 26
        rs = (word >> 21) & 0x1F
        rt = (word >> 16) & 0x1F
        imm = word & 0xFFFF
        nxt = self.pc + 4
        self.steps += 1
        if op == 0x0F:  # lui: the immediate is unsigned
            self.regs[rt] = imm << 16
            self.pc = nxt
        elif op == 0x23:  # lw
            addr = self.regs[rs] + _sign(imm)
            self.regs[rt] = self._load(addr)
            self.pc = nxt
        elif op == 0x25:  # lhu
            self.regs[rt] = self._load(self.regs[rs] + _sign(imm)) & 0xFFFF
            self.pc = nxt
            if self.irq_clobbers:
                # model the VBlank handler landing mid-window and leaving
                # $t8 holding a pointer-ish value (qa_ampst2 guard probe).
                # There is no mask any more: the Session-17 di/ei words were
                # invalid MIPS and were removed (Session 20), so whenever this
                # flag is set the clobber always lands.
                self.regs[rt] = 0x8008FFFE
        elif op == 0x2B:  # sw
            addr = self.regs[rs] + _sign(imm)
            self.mem[addr] = self.regs[rt]
            if addr == ffwd_amp.CLOCK:
                self.clock_writes.append(self.regs[rt])
            self.pc = nxt
        elif op == 0x09:  # addiu
            self.regs[rt] = (self.regs[rs] + _sign(imm)) & 0xFFFFFFFF
            self.pc = nxt
        elif op == 0x05:  # bne
            self.pc = nxt + (_sign(imm) << 2) if self.regs[rs] != 0 else nxt
        elif op == 0x02:  # j
            self.pc = (self.pc & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
        elif word == 0:  # nop
            self.pc = nxt
        else:
            raise AssertionError(f"unimplemented opcode {word:08x} at {self.pc:08x}")

    def run(self, limit: int = 100) -> bool:
        while self.pc != ffwd_amp.RESUME and self.steps < limit:
            self.step()
        return self.pc == ffwd_amp.RESUME


def _run_cave(
    state: int = ffwd_amp.STATE_EPISODE,
    counters: bool = False,
    force: bool = False,
    state_word: int = ffwd_amp.STATE_WORD,
    census: bool = False,
) -> tuple[_Machine, int]:
    m = _Machine(state, counters, force=force, state_word=state_word, census=census)
    assert m.run(), f"cave did not reach the resume point ({m.steps} steps)"
    return m, m._load(ffwd_amp.CLOCK)


# --- cave behaviour ----------------------------------------------------------


def test_episode_amplifies_the_clock_once() -> None:
    m, clock = _run_cave()
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.clock_writes == [CLOCK0 + ffwd_amp.AMPLIFY]
    for reg, sent in _SCRATCH + _PRESERVED:
        if reg in (ffwd_amp.T8, ffwd_amp.T9):
            continue
        assert m.regs[reg] == sent, hex(reg)
    assert m.regs[ffwd_amp.SP] == SP0
    assert set(m.mem) == m.init_keys  # no stack or scratch writes anywhere


def test_force_bypasses_the_guard() -> None:
    """The force knob jumps over the branch: the amplified path runs on every
    entry, episode or not (QA discriminator for guard-misread vs dead cave)."""
    for state in (0, 2, 4):
        m, clock = _run_cave(state, force=True)
        assert clock == CLOCK0 + ffwd_amp.AMPLIFY, state
        assert m.clock_writes == [CLOCK0 + ffwd_amp.AMPLIFY], state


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
        assert set(m.mem) == m.init_keys


@pytest.mark.xfail(
    reason="Session 20: the VBlank clobber defeats the guard in-episode. The "
    "Session-17 di/ei mask (0x4440003F/0x4440001F) was not valid MIPS and was "
    "removed (it hung every hooked build at its first dispatcher execution). "
    "A valid cop0 interrupt mask or a restructured guard is needed; qa_ampst2 "
    "observed the clobber on hardware.",
    strict=True,
)
def test_interrupt_clobber_cannot_defeat_the_guard() -> None:
    """Open problem (qa_ampst2 probe): the per-frame VBlank entry lands in the
    guard window and leaves $t8 clobbered (post-subtract word read 8008FFFE
    while st was 0002), so the in-episode guard takes the skip path. Without a
    valid interrupt mask the lhu result does NOT reach the branch intact."""
    m = _Machine(ffwd_amp.STATE_EPISODE, irq_clobbers=True)
    assert m.run()
    assert m._load(ffwd_amp.CLOCK) == CLOCK0 + ffwd_amp.AMPLIFY
    m2 = _Machine(0, irq_clobbers=True)  # outside an episode: still +1
    assert m2.run()
    assert m2._load(ffwd_amp.CLOCK) == CLOCK0 + 1


def test_census_stores_entry_and_exit_values() -> None:
    """Diagnostic build: the entry and exit snapshots hold the candidate
    registers' values, so a hardware run can tell per register whether the
    VBlank handler clobbers it while the cave body runs (Session 21)."""
    for irq in (False, True):
        # the clobber model hits $t8 only: the census words stay true either
        # way; with the clobber the guard itself loses (the open Session-21
        # defect), so the clock tells the two cases apart.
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
    """Diagnostic build: ENT counts cave entries, in and outside an episode."""
    m, clock = _run_cave(counters=True)
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.mem[ffwd_amp.CNT_ENT] == 1
    m2 = _Machine(0, counters=True)  # outside the episode: still an entry
    assert m2.run()
    assert m2._load(ffwd_amp.CLOCK) == CLOCK0 + 1
    assert m2.mem[ffwd_amp.CNT_ENT] == 1
