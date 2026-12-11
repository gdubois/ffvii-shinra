"""Tests for tools/ffwd_port.py (the L1+R1 hold-to-skip hook, engine edit 5).

The cave is hand-encoded control flow with hardware waits, so the bit-bang is
also executed here by a mini MIPS interpreter against a fake SIO0 device:
chord held, chord released and RXRDY-never-asserts timeout, each asserting the
store value, the CR and the scratch registers come out right.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ffwd_port

# scratch registers the prologue parks on the stack, with the sentinels the
# interpreter presets them to (they must come back unchanged)
_SENTINELS = ((ffwd_port.T0, 0xDEAD0000), (ffwd_port.T1, 0xDEAD0001),
              (ffwd_port.V0, 0x00001234), (ffwd_port.V1, 0xDEAD0003),
              (ffwd_port.T8, 0xDEAD0004), (ffwd_port.T9, 0xDEAD0005),
              (ffwd_port.T2, 0xDEAD0006))


def _sac_base() -> bytearray:
    """A SAC engine with the hook site at the retail clock store and the cave zeroed."""
    sac = bytearray(ffwd_port.ENGINE)
    sac[ffwd_port.HOOK_OFFSET : ffwd_port.HOOK_OFFSET + 4] = ffwd_port.HOOK_RETAIL
    return sac


def test_patch_engine_hooks_the_tick_and_writes_the_cave() -> None:
    sac = _sac_base()
    sac[0x1000] = 3  # a bystander that must survive untouched
    out = ffwd_port.patch_engine(bytes(sac))
    c0 = ffwd_port.CAVE - 0x800A0000
    code = ffwd_port.assemble_cave()
    assert out[c0 : c0 + len(code)] == code
    assert out[ffwd_port.HOOK_OFFSET : ffwd_port.HOOK_OFFSET + 4] == (
        (0x0C000000 | ((ffwd_port.CAVE >> 2) & 0x03FFFFFF)).to_bytes(4, "little")
    )
    assert out[0x1000] == 3
    # everything before the hook is untouched
    assert out[: ffwd_port.HOOK_OFFSET] == sac[: ffwd_port.HOOK_OFFSET]


def test_hook_site_drift_is_rejected() -> None:
    sac = _sac_base()
    sac[ffwd_port.HOOK_OFFSET] ^= 0xFF
    with pytest.raises(ValueError, match="hook site"):
        ffwd_port.patch_engine(bytes(sac))


def test_occupied_cave_is_rejected() -> None:
    sac = _sac_base()
    sac[ffwd_port.CAVE - 0x800A0000 + 8] = 1
    with pytest.raises(ValueError, match="cave"):
        ffwd_port.patch_engine(bytes(sac))


def test_cave_is_within_its_region() -> None:
    code = ffwd_port.assemble_cave()
    assert len(code) <= ffwd_port.CAVE_LEN


def test_branches_keep_their_register_field() -> None:
    """The target-resolution mask must not strip rs from bnez: a stripped rs
    reads $r0, which makes a gate constant (the 2026-12-10 qa_ffwd22
    phantom-pump and hang)."""
    code = ffwd_port.assemble_cave()
    words = [int.from_bytes(code[i : i + 4], "little") for i in range(0, len(code), 4)]
    branches = [w for w in words if w >> 26 == 0x05]
    assert len(branches) == 9  # 4 spin waits x2 + the chord gate
    regs = sorted((w >> 21) & 0x1F for w in branches)
    assert regs == sorted([ffwd_port.T0] * 4 + [ffwd_port.V1] * 4 + [ffwd_port.T1])


def test_cave_data_accesses_address_the_cave_not_the_module_base() -> None:
    """lw/sw through $at must not carry a bare low slot offset: the 2026-12-10
    qa_ffwd4 bug landed them inside BATTLE.X's own data tables. The cave's only
    $at-based accesses are the SIO0 page (0x1040+) and the speed word (0x7DA6)."""
    code = ffwd_port.assemble_cave()
    for i in range(0, len(code), 4):
        word = int.from_bytes(code[i : i + 4], "little")
        if (word >> 26) in (0x23, 0x2B) and ((word >> 21) & 0x1F) == ffwd_port.T2:  # lw/sw $t2
            assert (word & 0xFFFF) >= 0x1000, hex(i)


# --- mini MIPS interpreter: runs the cave against a fake SIO0 pad ------------


class _Machine:
    """Sparse 32-bit memory, the opcodes the cave emits, delay slots, and a
    fake SIO0: DR writes queue the pad's response bytes, SR bit 1 is RXRDY."""

    def __init__(self, pad: int | None, live: bool = True) -> None:
        self.mem: dict[int, int] = {}
        self.reg = [0] * 32
        self.pc = ffwd_port.CAVE
        self.pad = pad  # active-low button halfword; None = no pad attached
        self.live = live  # RXRDY asserts on a DR write when True
        self.rxrdy = 0
        self.resp: list[int] = []
        self.writes = 0
        self.reg[1] = 0x800F0000  # $r1: the store's base register
        self.reg[ffwd_port.SP] = 0x801F0000
        for reg, val in _SENTINELS:
            self.reg[reg] = val
        self.mem[ffwd_port.SPEED_WORD] = 91  # Battle Speed word, default speed

    def _ld(self, addr: int) -> int:
        if addr == ffwd_port.SIO_SR:
            return self.rxrdy << 1
        if addr == ffwd_port.SIO_DR:
            val = self.resp.pop(0) if self.resp else 0
            self.rxrdy = 0
            return val
        return self.mem.get(addr, 0)

    def _st(self, addr: int, val: int) -> None:
        if addr == ffwd_port.SIO_DR:
            self.writes += 1
            if self.pad is not None and self.writes >= 3:
                self.resp.append((self.pad >> (0 if self.writes == 3 else 8)) & 0xFF)
            if self.live:
                self.rxrdy = 1
            return
        self.mem[addr] = val

    def _exec(self, word: int) -> int | None:
        """One instruction; returns the branch/jump target or None."""
        op = word >> 26
        rs, rt, rd = (word >> 21) & 31, (word >> 16) & 31, (word >> 11) & 31
        imm = word & 0xFFFF
        target: int | None = None
        if op == 0x0F:
            self.reg[rt] = imm << 16
        elif op == 0x0D:
            self.reg[rt] = (self.reg[rs] | imm) & 0xFFFFFFFF
        elif op == 0x0C:
            self.reg[rt] = self.reg[rs] & imm
        elif op == 0x09:
            self.reg[rt] = (self.reg[rs] + imm - (0x10000 if imm & 0x8000 else 0)) & 0xFFFFFFFF
        elif op == 0x23:
            self.reg[rt] = self._ld(self.reg[rs] + imm)
        elif op == 0x25:
            self.reg[rt] = self._ld(self.reg[rs] + imm) & 0xFFFF
        elif op == 0x24:
            self.reg[rt] = self._ld(self.reg[rs] + imm) & 0xFF
        elif op == 0x2B:
            self._st(self.reg[rs] + imm, self.reg[rt])
        elif op == 0x28:
            self._st(self.reg[rs] + imm, self.reg[rt] & 0xFF)
        elif op == 0x05:
            if self.reg[rs]:
                off = word & 0xFFFF
                if off & 0x8000:
                    off -= 0x10000
                # hardware: target = (PC+4) + off*4 with PC = the branch word,
                # and self.pc is the delay slot (PC+4) here
                target = self.pc + (off << 2)
        elif op == 0x02:
            target = (self.pc & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
        elif op == 0x00:
            fn = word & 0x3F
            if fn == 0x21:
                self.reg[rd] = (self.reg[rs] + self.reg[rt]) & 0xFFFFFFFF
            elif fn == 0x25:
                self.reg[rd] = self.reg[rs] | self.reg[rt]
            elif fn == 0x00:
                self.reg[rd] = (self.reg[rt] << ((word >> 6) & 0x1F)) & 0xFFFFFFFF
            else:
                raise AssertionError(f"special fn {fn:#x}")
        else:
            raise AssertionError(f"unhandled opcode {op:#x}")
        return target

    def run(self, max_steps: int = 400000) -> None:
        steps = 0
        while self.pc != ffwd_port.RESUME:
            steps += 1
            assert steps < max_steps, "cave did not reach RESUME (loop?)"
            word = self.mem.get(self.pc, 0)
            self.pc += 4
            target = self._exec(word)
            if target is not None:
                self._exec(self.mem.get(self.pc, 0))  # delay slot
                self.pc = target


def _run_cave(pad: int | None, live: bool = True, mode: str = "pad") -> tuple[_Machine, int]:
    m = _Machine(pad, live)
    code = ffwd_port.assemble_cave(mode)
    for i in range(0, len(code), 4):
        m.mem[ffwd_port.CAVE + i] = int.from_bytes(code[i : i + 4], "little")
    m.run()
    stored = m.mem.get(0x800F0000 + 0x39E4)
    assert stored is not None, "cave never stored the clock"
    return m, stored


def test_chord_held_pumps_the_store_and_restores_everything() -> None:
    held = (~ffwd_port.RAW_CHORD) & 0xFFFF  # both shoulder bits 0 (active low)
    m, stored = _run_cave(held)
    assert stored == (0x1234 + ffwd_port.PUMP_MULTIPLIER * 91) & 0xFFFFFFFF
    assert m.writes == 4  # exactly one pad transaction
    assert m.mem.get(ffwd_port.SIO_CR, 0) == 0  # CR back to its boot value
    assert m.reg[ffwd_port.SP] == 0x801F0000
    for reg, val in _SENTINELS:
        assert m.reg[reg] == val, f"${reg} not restored"


def test_chord_released_leaves_the_store_alone() -> None:
    m, stored = _run_cave(0xFFFF)  # nothing held: active low, all ones
    assert stored == 0x1234
    assert m.writes == 4
    for reg, val in _SENTINELS:
        assert m.reg[reg] == val, f"${reg} not restored"


def test_rxrdy_timeout_falls_through_to_the_store() -> None:
    m, stored = _run_cave(0x0000, live=False)  # dead pad: RXRDY never asserts
    assert stored == 0x1234  # treated as released: no pump, no hang
    assert m.writes == 1  # bailed out of the first byte's spin
    assert m.reg[ffwd_port.SP] == 0x801F0000
    for reg, val in _SENTINELS:
        assert m.reg[reg] == val, f"${reg} not restored"


def test_uncond_cave_pumps_with_no_pad_transaction() -> None:
    # the 2026-12-11 experiment variant: every entry pumps, pad untouched
    m, stored = _run_cave(0xFFFF, live=False, mode="uncond")
    assert stored == (0x1234 + ffwd_port.PUMP_MULTIPLIER * 91) & 0xFFFFFFFF
    assert m.writes == 0  # no SIO0 transaction at all
    assert m.mem.get(ffwd_port.SIO_CR, 0) == 0  # CR never touched
    assert m.reg[ffwd_port.SP] == 0x801F0000
    for reg, val in _SENTINELS:
        assert m.reg[reg] == val, f"${reg} not restored"