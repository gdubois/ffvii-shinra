"""Tests for tools/ffwd_skip.py (edit 7 v2: the L2 hold-to-accelerate
amplifier on the BATTLE.X episode gate).

The cave is hand-encoded MIPS with a register contract: at the gate entry
(function prologue, 0x800A1158) it may scratch only $at/$t8/$t9 - the
caller's argument registers $v0/$v1/$a0-$a3 are live for the gate body and
must survive the cave; the replayed prologue pair (addiu $sp / sw $s0) must
run exactly once at the adjusted stack pointer, and control must leave
through 0x800A1160.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import ffwd_skip

SP0 = 0x801F0000  # arbitrary aligned stack pointer for the machine runs
CLOCK0 = 0x12345678
CALLEE = 0xA5A50000  # s0-s7, fp, ra sentinels: the contract registers
VOLATILE = 0xDEAD0000  # at, v0, v1, a0-a3, t0-t9 sentinels: at/t are free
# scratch; v0/v1/a0-a3 are argument registers the cave must never write

_SITE_OFF = ffwd_skip.SITE - ffwd_skip.BASE
_CAVE_OFF = ffwd_skip.CAVE - ffwd_skip.BASE


class _Machine:
    """Minimal little-endian MIPS interpreter for the cave body.

    Memory is word-aligned only (every address the cave touches is); $zero
    is hardwired, branches are word-relative, and the run ends at RESUME.
    """

    def __init__(self, pad: int, state: int, emode: int = 2) -> None:
        self.mem = {
            ffwd_skip.PAD_WORD: pad & 0xFFFF,
            ffwd_skip.STATE: state & 0xFFFF,
            ffwd_skip.EMODE: emode & 0xFFFF,
            ffwd_skip.CLOCK: CLOCK0,
        }
        code = ffwd_skip.assemble_cave()
        for i in range(0, len(code), 4):
            self.mem[ffwd_skip.CAVE + i] = int.from_bytes(code[i : i + 4], "little")
        self.regs = [0] * 32
        for r in list(range(16, 24)) + [30, 31]:  # s0-s7, fp, ra
            self.regs[r] = CALLEE | r
        for r in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 24, 25):  # at, v0-v1, a0-a3, t0-t9
            self.regs[r] = VOLATILE | r
        self.regs[ffwd_skip.SP] = SP0
        self.pc = ffwd_skip.CAVE

    def step(self) -> None:
        word = self.mem.get(self.pc, 0)
        op = word >> 26
        rs = (word >> 21) & 0x1F
        rt = (word >> 16) & 0x1F
        imm = word & 0xFFFF
        imm_s = imm - 0x10000 if imm & 0x8000 else imm
        self.pc += 4
        if op == 0:  # nop
            return
        if op == 0x02:  # j
            self.pc = (self.pc & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
        elif op == 0x04:  # beq
            if self.regs[rs] == self.regs[rt]:
                self.pc += imm_s * 4
        elif op == 0x05:  # bne
            if self.regs[rs] != self.regs[rt]:
                self.pc += imm_s * 4
        elif op == 0x09:  # addiu
            self.regs[rt] = (self.regs[rs] + imm_s) & 0xFFFFFFFF
        elif op == 0x0C:  # andi
            self.regs[rt] = self.regs[rs] & imm
        elif op == 0x0F:  # lui
            self.regs[rt] = imm << 16
        elif op == 0x23:  # lw
            self.regs[rt] = self.mem.get((self.regs[rs] + imm_s) & 0xFFFFFFFF, 0)
        elif op == 0x25:  # lhu
            addr = (self.regs[rs] + imm_s) & 0xFFFFFFFF
            self.regs[rt] = self.mem.get(addr, 0) & 0xFFFF
        elif op == 0x2B:  # sw
            addr = (self.regs[rs] + imm_s) & 0xFFFFFFFF
            self.mem[addr] = self.regs[rt] & 0xFFFFFFFF
        else:
            raise AssertionError(f"unhandled opcode {op:#x} at {self.pc - 4:#010x}")

    def run(self, max_steps: int = 64) -> None:
        for _ in range(max_steps):
            if self.pc == ffwd_skip.RESUME:
                return
            self.step()
        raise AssertionError("cave did not reach RESUME")


def _run_cave(pad: int, state: int, emode: int = 2) -> tuple[_Machine, int]:
    m = _Machine(pad, state, emode)
    m.run()
    return m, m.mem[ffwd_skip.CLOCK]


@pytest.mark.parametrize("pad", [ffwd_skip.RAW_CHORD, 0x0003])
def test_cave_amplifies_the_clock_on_l2_during_an_episode(pad):
    # L2 alone fires; L2+R2 also fires (the L2 bit is what the gate reads)
    _, clk = _run_cave(pad, 2)
    assert clk == CLOCK0 + ffwd_skip.K


def test_cave_emode_read_hits_the_emode_word():
    # Regression (v5 fix): the emode load's lui must pair with a signed
    # offset that lands on EMODE. The v4 pairing (lui 0x8009 + 0xC560)
    # sign-extends the offset to -0x3AA0 and reads 0x8008C560 - the guard
    # saw garbage, always SKIPped, and the chord never fired on hardware
    # (qa_gate_v4). Poison the mispaired target so a wrong-address read
    # fails to amplify.
    m = _Machine(ffwd_skip.RAW_CHORD, 0)
    m.mem[0x8008C560] = 99
    m.run()
    assert m.mem[ffwd_skip.CLOCK] == CLOCK0 + ffwd_skip.K


@pytest.mark.parametrize("pad", [0, 2, 0x0300])
def test_cave_is_retail_when_l2_is_not_held(pad):
    # 0: nothing; 2: R2 alone (toggles the target cursor, never accelerates);
    # 0x0300: the discarded draft's raw L8/R9 bits, which must never amplify
    # (qa_ffwd_padmap per-button census).
    _, clk = _run_cave(pad, 2)
    assert clk == CLOCK0


@pytest.mark.parametrize("emode", [0, 1, 3, 4])
def test_cave_is_retail_outside_the_episode(emode):
    # v4 guards on the emode halfword (the dispatch arm's own condition), not
    # the beat-machine state: the EXE handler zeroes state right before the call.
    _, clk = _run_cave(ffwd_skip.RAW_CHORD, 0, emode=emode)
    assert clk == CLOCK0


def test_cave_keeps_the_register_contract():
    m, _ = _run_cave(ffwd_skip.RAW_CHORD, 2)
    for r in list(range(16, 24)) + [30, 31]:
        assert m.regs[r] == CALLEE | r
    assert m.regs[ffwd_skip.SP] == SP0 - 0x38


def test_cave_never_clobbers_argument_registers():
    # Regression (v7 fix): the v4-v6 shapes used $v0/$v1 as scratch, so every
    # path handed the body garbage arguments. v9 completes the contract: $v0
    # leaves the cave holding exactly the argument it arrived with - the
    # clock read v8 replayed in its place both clobbered the argument and
    # skipped the s0 save (qa_gate_v8..v12 froze: EPEND nil vs control 4796).
    # Scratch stays on $at/$t8/$t9; $v0/$v1/$a0-$a3 stay untouched on
    # every path.
    m = _Machine(ffwd_skip.RAW_CHORD, 2)
    m.run()
    assert m.regs[2] == VOLATILE | 2
    for r in (3, 4, 5, 6, 7):  # v1, a0-a3
        assert m.regs[r] == VOLATILE | r


def test_nopad_variant_keeps_argument_registers_too(monkeypatch):
    monkeypatch.setattr(ffwd_skip, "PAD_CHECK", False)
    m, _ = _run_cave(ffwd_skip.RAW_CHORD, 2)
    for r in (3, 4, 5, 6, 7):  # v1, a0-a3
        assert m.regs[r] == VOLATILE | r


def test_cave_replays_the_prologue_pair_exactly_once():
    # Regression (v9 fix): the cave's first two words are the retail prologue
    # pair byte-for-byte (addiu $sp,-0x38 / sw $s0,0x10($sp)), nopped at the
    # site. The s0 save must run exactly once into the adjusted frame: the
    # body's epilogue reloads the caller's s0 from that slot, and v8's clock
    # read in its place skipped it - desyncing the dispatch loop (qa_gate_v8
    # ..v12: menu stuck open, phase pinned at 2, EPEND nil).
    code = ffwd_skip.assemble_cave()
    assert code[:8] == ffwd_skip.SITE_RETAIL + ffwd_skip.DELAY_RETAIL
    m = _Machine(ffwd_skip.RAW_CHORD, 2)
    m.run()
    assert m.mem[SP0 - 0x38 + 0x10] == CALLEE | ffwd_skip.S0


def test_cave_data_accesses_stay_inside_the_claimed_words():
    code = ffwd_skip.assemble_cave()
    words = [int.from_bytes(code[i : i + 4], "little") for i in range(0, len(code), 4)]
    loads = {(w >> 26, (w >> 21) & 0x1F, w & 0xFFFF) for w in words if (w >> 26) in (0x23, 0x25)}
    assert {imm for _, _, imm in loads} == {0x2D78, 0xC560, 0x1568}
    stores = {
        ((w >> 21) & 0x1F, w & 0xFFFF) for w in words if (w >> 26) == 0x2B
    }
    assert stores == {(1, 0x1568), (ffwd_skip.SP, 0x10)}  # clock + s0 save only


def test_cave_fits_its_claimed_span():
    assert len(ffwd_skip.assemble_cave()) <= ffwd_skip.CAVE_LEN
    assert _CAVE_OFF + ffwd_skip.CAVE_LEN <= ffwd_skip.ENGINE


def test_nopad_variant_amplifies_without_l2(monkeypatch):
    # v5 isolation diagnostic: with PAD_CHECK off the gate fires on every
    # in-episode call regardless of the pad word (the qa_gate_v5 question).
    monkeypatch.setattr(ffwd_skip, "PAD_CHECK", False)
    _, clk = _run_cave(0, 0)
    assert clk == CLOCK0 + ffwd_skip.K
    assert len(ffwd_skip.assemble_cave()) <= ffwd_skip.CAVE_LEN


def test_nopad_variant_still_guards_on_emode(monkeypatch):
    monkeypatch.setattr(ffwd_skip, "PAD_CHECK", False)
    _, clk = _run_cave(ffwd_skip.RAW_CHORD, 0, emode=0)
    assert clk == CLOCK0


def _synth_engine() -> bytearray:
    e = bytearray(ffwd_skip.ENGINE)
    e[_SITE_OFF : _SITE_OFF + 4] = ffwd_skip.SITE_RETAIL
    e[_SITE_OFF + 4 : _SITE_OFF + 8] = ffwd_skip.DELAY_RETAIL
    return e


def test_patch_engine_writes_only_the_site_and_the_cave():
    out = ffwd_skip.patch_engine(bytes(_synth_engine()))
    code = ffwd_skip.assemble_cave()
    jmp = ((2 << 26) | ((ffwd_skip.CAVE & 0x0FFFFFFF) >> 2)).to_bytes(4, "little")
    assert out[_SITE_OFF : _SITE_OFF + 8] == jmp + bytes(4)
    assert out[_CAVE_OFF : _CAVE_OFF + len(code)] == code
    ref = _synth_engine()
    ref[_SITE_OFF : _SITE_OFF + 8] = jmp + bytes(4)
    ref[_CAVE_OFF : _CAVE_OFF + len(code)] = code
    assert out == bytes(ref)


def test_patch_engine_site_false_writes_only_the_cave():
    out = ffwd_skip.patch_engine(bytes(_synth_engine()), site=False)
    code = ffwd_skip.assemble_cave()
    ref = _synth_engine()
    ref[_CAVE_OFF : _CAVE_OFF + len(code)] = code
    assert out[_SITE_OFF : _SITE_OFF + 8] == ffwd_skip.SITE_RETAIL + ffwd_skip.DELAY_RETAIL
    assert out == bytes(ref)


@pytest.mark.parametrize("offset", [_SITE_OFF, _SITE_OFF + 4])
def test_patch_engine_rejects_site_drift(offset):
    e = _synth_engine()
    e[offset : offset + 4] = (0).to_bytes(4, "little")
    with pytest.raises(ValueError):
        ffwd_skip.patch_engine(bytes(e))


def test_patch_engine_rejects_an_occupied_cave():
    e = _synth_engine()
    e[_CAVE_OFF] = 1
    with pytest.raises(ValueError):
        ffwd_skip.patch_engine(bytes(e))


def test_patch_engine_rejects_a_wrong_sized_image():
    with pytest.raises(ValueError):
        ffwd_skip.patch_engine(bytes(ffwd_skip.ENGINE - 1))