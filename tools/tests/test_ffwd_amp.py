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
    for i in range(0, len(ffwd_amp.assemble_cave()), 4):
        word = int.from_bytes(ffwd_amp.assemble_cave()[i : i + 4], "little")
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
    ) -> None:
        self.mem = {
            ffwd_amp.CLOCK: CLOCK0,
            state_word: state,
        }
        code = ffwd_amp.assemble_cave(counters, force=force, state_word=state_word)
        for i in range(0, len(code), 4):
            self.mem[ffwd_amp.CAVE + i] = int.from_bytes(code[i : i + 4], "little")
        self.init_keys = set(self.mem)
        self.regs = {r: s for r, s in _SCRATCH + _PRESERVED}
        self.clock_writes: list[int] = []
        self.pc = ffwd_amp.CAVE
        self.steps = 0
        self.masked = False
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
            if self.irq_clobbers and not self.masked:
                # model the VBlank handler landing mid-window and leaving
                # $t8 holding a pointer-ish value (qa_ampst2 guard probe)
                self.regs[rt] = 0x8008FFFE
        elif word == ffwd_amp.DI:
            self.masked = True
            self.pc = nxt
        elif word == ffwd_amp.EI:
            self.masked = False
            self.pc = nxt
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
) -> tuple[_Machine, int]:
    m = _Machine(state, counters, force=force, state_word=state_word)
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


def test_interrupt_clobber_cannot_defeat_the_guard() -> None:
    """The per-frame VBlank entry lands at a hardware-fixed phase inside the
    guard window and its handler leaves $t8 clobbered (qa_ampst2 probe: the
    post-subtract word read 8008FFFE while st was 0002). With interrupts
    masked across the body the lhu result reaches the branch either way."""
    m = _Machine(ffwd_amp.STATE_EPISODE, irq_clobbers=True)
    assert m.run()
    assert m._load(ffwd_amp.CLOCK) == CLOCK0 + ffwd_amp.AMPLIFY
    m2 = _Machine(0, irq_clobbers=True)  # outside an episode: still +1
    assert m2.run()
    assert m2._load(ffwd_amp.CLOCK) == CLOCK0 + 1


def test_mask_covers_the_guard_window() -> None:
    """di must precede the state lhu and both ei must follow the branch, so
    no interrupt can enter between the load and the tested value."""
    code = ffwd_amp.assemble_cave()
    words = [int.from_bytes(code[i : i + 4], "little") for i in range(0, len(code), 4)]
    lhu = (0x25 << 26) | (ffwd_amp.T8 << 21) | (ffwd_amp.T8 << 16) | (ffwd_amp.STATE_WORD & 0xFFFF)
    i_di = words.index(ffwd_amp.DI)
    i_lhu = words.index(lhu)
    i_bne = next(i for i, w in enumerate(words) if w >> 26 == 0x05)
    i_eis = [i for i, w in enumerate(words) if w == ffwd_amp.EI]
    assert i_di < i_lhu < i_bne
    assert len(i_eis) == 2 and all(i > i_bne for i in i_eis)


def test_counter_counts_cave_entries() -> None:
    """Diagnostic build: ENT counts cave entries, in and outside an episode."""
    m, clock = _run_cave(counters=True)
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.mem[ffwd_amp.CNT_ENT] == 1
    m2 = _Machine(0, counters=True)  # outside the episode: still an entry
    assert m2.run()
    assert m2._load(ffwd_amp.CLOCK) == CLOCK0 + 1
    assert m2.mem[ffwd_amp.CNT_ENT] == 1
