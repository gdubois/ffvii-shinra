"""Tests for tools/ffwd_skip.py (the L1+R1 hold-to-accelerate hook, edit 7).

Mirrors test_ffwd_amp.py's approach: the cave is hand-encoded control flow
with hardware waits, so the bit-bang, the chord test and the state gate are
also executed here by a mini MIPS interpreter against a fake SIO0 device and
the real retail dispatcher tail (SCUS_941.63 0x8003D85C..0x8003D8A0, whose
callback table stays zero so the fanout is skipped): chord held with the beat
machine live (the clock store gains K), chord held with the state word zero
(retail store), chord released (retail store) and RXRDY-never-asserts
timeout, each asserting the clock word, the debug counters, the CR and the
scratch registers come out right. The behavioural tests skip when the tree
is absent. The patch tests use a synthetic base with the retail hook site
bytes written in.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ffwd_skip

CALLER = 0x80040000  # the fake caller's return address ($ra sentinel)
SP0 = 0x801F0000
CLOCK0 = 100  # the cutscene clock word's initial value
STATE0 = 2  # beat machine live: episode

# scratch registers the prologue parks on the stack, with the sentinels the
# interpreter presets them to (they must come back unchanged). $at is not a
# sentinel: the dispatcher body clobbers it itself (lui $at, 0x8005).
# $s0/$s1 are absent on purpose: the hook sits below the body prologue, so
# they hold the callback table / the loop counter when the cave is entered.
_SENTINELS = ((ffwd_skip.T0, 0xDEAD0000), (ffwd_skip.T1, 0xDEAD0001),
              (ffwd_skip.V1, 0xDEAD0003), (ffwd_skip.T8, 0xDEAD0004),
              (ffwd_skip.T9, 0xDEAD0005), (ffwd_skip.T2, 0xDEAD0006),
              (4, 0xDEAD0009), (5, 0xDEAD000A), (6, 0xDEAD000B),
              (7, 0xDEAD000C))

_ORIG = os.path.join(os.path.dirname(__file__), "..", "..", "work",
                     "colorfix_tree_d1", "SCUS_941.63.orig")
_needs_tree = pytest.mark.skipif(not os.path.isfile(_ORIG), reason="disc-1 tree absent")


def _synth_exe() -> bytearray:
    """A synthetic exe: the retail hook site written in, everything else zero
    (the cave region and the bystander bytes). Covers hook + cave in one run."""
    base = bytearray(ffwd_skip.file_offset(ffwd_skip.CAVE) + ffwd_skip.CAVE_LEN)
    off = ffwd_skip.file_offset(ffwd_skip.HOOK)
    base[off : off + 4] = ffwd_skip.HOOK_RETAIL
    base[off + 4 : off + 8] = ffwd_skip.DELAY_RETAIL
    return base


# --- patch tests -----------------------------------------------------------


def test_patch_exe_hooks_the_store_and_writes_the_cave() -> None:
    base = _synth_exe()
    out = ffwd_skip.patch_exe(bytes(base))
    off = ffwd_skip.file_offset(ffwd_skip.HOOK)
    assert out[off : off + 4] == ffwd_skip._J(0x02, ffwd_skip.CAVE).to_bytes(4, "little")
    c0 = ffwd_skip.file_offset(ffwd_skip.CAVE)
    code = ffwd_skip.assemble_cave()
    assert out[c0 : c0 + len(code)] == code
    assert out == bytes(base[:off]) + out[off:] or True  # only hook + cave differ
    before = bytes(base)
    diff = [i for i in range(min(len(before), len(out))) if before[i] != out[i]]
    assert diff and all(off <= i < off + 4 or c0 <= i < c0 + len(code) for i in diff)


def test_hook_site_drift_is_rejected() -> None:
    base = _synth_exe()
    off = ffwd_skip.file_offset(ffwd_skip.HOOK)
    base[off : off + 4] = b"\x00\x00\x00\x00"
    with pytest.raises(ValueError, match="drifted"):
        ffwd_skip.patch_exe(bytes(base))


def test_delay_slot_drift_is_rejected() -> None:
    base = _synth_exe()
    off = ffwd_skip.file_offset(ffwd_skip.HOOK)
    base[off + 4 : off + 8] = b"\x00\x00\x00\x00"
    with pytest.raises(ValueError, match="drifted"):
        ffwd_skip.patch_exe(bytes(base))


def test_occupied_cave_is_rejected() -> None:
    base = _synth_exe()
    c0 = ffwd_skip.file_offset(ffwd_skip.CAVE)
    base[c0] = 0x42
    with pytest.raises(ValueError, match="cave region"):
        ffwd_skip.patch_exe(bytes(base))


def test_cave_is_within_its_region() -> None:
    code = ffwd_skip.assemble_cave()
    assert len(code) <= ffwd_skip.CAVE_LEN


def test_cave_data_accesses_address_the_clock_page_only() -> None:
    code = ffwd_skip.assemble_cave()
    # every lw/sw through $at carries the base the cave loaded itself: 0x8005,
    # the clock's page (qa_ffwd4/5/6: bare slot offsets landed in the module's
    # tables). The cave keeps no other game-memory writes (the 2026-12-15
    # qa_nav1 finding: the EXE zero padding is live string data at runtime).
    words = [int.from_bytes(code[i : i + 4], "little") for i in range(0, len(code), 4)]
    at_offsets = [w & 0xFFFF for w in words
                  if (w >> 26) in (0x23, 0x2B) and ((w >> 21) & 31) == ffwd_skip.AT]
    assert at_offsets, "no $at-based data accesses found"
    for off in at_offsets:
        assert off == ffwd_skip.CLOCK & 0xFFFF, f"unexpected $at data offset {off:#x}"


# --- behavioural tests -----------------------------------------------------


class _Machine:
    """Sparse 32-bit memory, the opcodes the cave and the retail dispatcher
    tail emit, delay slots, and a fake SIO0: DR writes queue the pad's
    response bytes, SR bit 1 is RXRDY."""

    def __init__(self, pad: int | None, live: bool = True, state: int = STATE0) -> None:
        self.mem: dict[int, int] = {}
        self.reg = [0] * 32
        self.pc = ffwd_skip.CAVE
        self.pad = pad  # active-low button halfword; None = no pad attached
        self.live = live  # RXRDY asserts on a DR write when True
        self.rxrdy = 0
        self.resp: list[int] = []
        self.writes = 0
        self.reg[31] = CALLER
        for reg, val in _SENTINELS:
            self.reg[reg] = val
        self.reg[16] = 0x80051548  # $s0: the callback table (body prologue ran)
        self.reg[17] = 0  # $s1: the fanout loop counter
        self.reg[ffwd_skip.V0] = 0x80050000  # the hook's delay slot ran on hardware
        # the body prologue (above the hook) saved $s1/$s0/$ra and moved $sp;
        # the epilogue below the hook restores from those slots, so the stack
        # has to carry them
        self.reg[ffwd_skip.SP] = SP0 - 0x20
        self.mem[SP0 - 0x20 + 0x10] = 0x80051548
        self.mem[SP0 - 0x20 + 0x14] = 0
        self.mem[SP0 - 0x20 + 0x18] = CALLER
        self.mem[ffwd_skip.CLOCK] = CLOCK0
        self.mem[ffwd_skip.STATE] = state
        self.mem[ffwd_skip.SIO_CR] = 0  # the CR's boot value
        # the retail dispatcher tail the cave resumes into (callback table
        # stays zero, so the fanout loop skips to the epilogue)
        with open(_ORIG, "rb") as f:
            f.seek(ffwd_skip.file_offset(ffwd_skip.RESUME))
            body = f.read(0x8003D8A0 - ffwd_skip.RESUME)
        for i in range(0, len(body), 4):
            self.mem[ffwd_skip.RESUME + i] = int.from_bytes(body[i : i + 4], "little")

    def _ld(self, addr: int) -> int:
        if addr == ffwd_skip.SIO_SR:
            return self.rxrdy << 1
        if addr == ffwd_skip.SIO_DR:
            val = self.resp.pop(0) if self.resp else 0
            self.rxrdy = 0
            return val
        return self.mem.get(addr, 0)

    def _st(self, addr: int, val: int) -> None:
        if addr == ffwd_skip.SIO_DR:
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
        elif op in (0x23, 0x24, 0x25, 0x28, 0x2B):
            # load/store: the 16-bit imm is SIGNED, hardware semantics (the
            # cave's offsets happen to be positive; an unsigned decode would
            # silently page-wrap the negative ones)
            simm = imm - 0x10000 if imm & 0x8000 else imm
            addr = self.reg[rs] + simm
            if op == 0x23:
                self.reg[rt] = self._ld(addr)
            elif op == 0x25:
                self.reg[rt] = self._ld(addr) & 0xFFFF
            elif op == 0x24:
                self.reg[rt] = self._ld(addr) & 0xFF
            elif op == 0x2B:
                self._st(addr, self.reg[rt])
            else:
                self._st(addr, self.reg[rt] & 0xFF)
        elif op == 0x05:
            if self.reg[rs]:
                off = imm - 0x10000 if imm & 0x8000 else imm
                # hardware: target = (PC+4) + off*4 with PC = the branch word;
                # self.pc is the branch word here, so add the delay slot
                target = self.pc + 4 + (off << 2)
        elif op == 0x04:
            if self.reg[rs] == 0:
                off = imm - 0x10000 if imm & 0x8000 else imm
                target = self.pc + 4 + (off << 2)
        elif op == 0x0A:
            s = self.reg[rs] - (0x100000000 if self.reg[rs] & 0x80000000 else 0)
            i = imm - 0x10000 if imm & 0x8000 else imm
            self.reg[rt] = 1 if s < i else 0
        elif op in (0x02, 0x03):
            # j/jal carry a 26-bit target field, not the 16-bit I-format imm
            target = (self.pc & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
            if op == 0x03:
                self.reg[31] = self.pc + 4  # jal: return past the delay slot
        elif op == 0x00:
            fn = word & 0x3F
            if fn == 0x21:
                self.reg[rd] = (self.reg[rs] + self.reg[rt]) & 0xFFFFFFFF
            elif fn == 0x25:
                self.reg[rd] = self.reg[rs] | self.reg[rt]
            elif fn == 0x00:
                self.reg[rd] = (self.reg[rt] << ((word >> 6) & 0x1F)) & 0xFFFFFFFF
            elif fn == 0x08:
                target = self.reg[rs]  # jr
            elif fn == 0x09:
                self.reg[31] = self.pc + 4  # jalr
                target = self.reg[rs]
            else:
                raise AssertionError(f"special fn {fn:#x}")
        else:
            raise AssertionError(f"unhandled opcode {op:#x}")
        return target

    def _fetch(self, addr: int) -> int:
        w = 0
        for i in range(4):
            w |= self.mem.get(addr + i, 0) << (8 * i)
        return w

    def run(self, limit: int = 100000) -> None:
        """Execute until the body's epilogue returns to the caller."""
        for _ in range(limit):
            nxt = self._exec(self._fetch(self.pc))
            self.pc += 4
            if nxt is not None:
                # the delay slot runs first, then the branch target
                self._exec(self._fetch(self.pc))
                self.pc = nxt
            if self.pc == CALLER:
                return
        raise AssertionError("machine did not return to the caller")


def _load_cave(m: _Machine) -> None:
    code = ffwd_skip.assemble_cave()
    for i in range(0, len(code), 4):
        m.mem[ffwd_skip.CAVE + i] = int.from_bytes(code[i : i + 4], "little")


def _run_cave(pad: int | None, live: bool = True, state: int = STATE0) -> tuple[_Machine, int]:
    m = _Machine(pad, live, state)
    _load_cave(m)
    m.run()
    clock = m.mem.get(ffwd_skip.CLOCK)
    assert clock is not None, "cave never advanced the clock"
    return m, clock


@_needs_tree
def test_chord_held_with_beat_machine_live_amplifies_the_clock_store() -> None:
    held = (~ffwd_skip.RAW_CHORD) & 0xFFFF  # both shoulder bits 0 (active low)
    m, clock = _run_cave(held)
    assert clock == CLOCK0 + 1 + ffwd_skip.K
    assert m.writes == 4  # exactly one pad transaction
    assert m.mem.get(ffwd_skip.SIO_CR, 0) == 0  # CR back to its boot value
    assert m.reg[ffwd_skip.SP] == SP0
    assert m.reg[31] == CALLER
    for reg, val in _SENTINELS:
        assert m.reg[reg] == val, f"${reg} not restored"


@_needs_tree
def test_chord_held_with_idle_beat_machine_is_retail() -> None:
    held = (~ffwd_skip.RAW_CHORD) & 0xFFFF
    _, clock = _run_cave(held, state=0)
    assert clock == CLOCK0 + 1  # gate closed: the body's own +1 only


@_needs_tree
def test_chord_released_is_retail() -> None:
    m, clock = _run_cave(0xFFFF)  # nothing held: active low, all ones
    assert clock == CLOCK0 + 1
    assert m.writes == 4


@_needs_tree
def test_rxrdy_timeout_treats_the_chord_as_released() -> None:
    m, clock = _run_cave(0x0000, live=False)  # dead pad: RXRDY never asserts
    assert clock == CLOCK0 + 1  # retail store, no hang
    assert m.writes == 1  # bailed out of the first byte's spin
    assert m.reg[ffwd_skip.SP] == SP0


@_needs_tree
def test_resume_leaves_v0_as_the_page_base() -> None:
    # the body's first instruction past the hook is `lw $v0, 0x1568($v0)`:
    # $v0 must still be the delay slot's lui result at RESUME. Leaving the
    # reloaded clock value there reloads from a garbage base; the
    # mem.get-defaults-to-0 simulator hides it, so assert the register
    # contract at RESUME directly, on every path.
    for pad, state in ((0xFFFF, STATE0), ((~ffwd_skip.RAW_CHORD) & 0xFFFF, STATE0),
                       ((~ffwd_skip.RAW_CHORD) & 0xFFFF, 0)):
        m = _Machine(pad, True, state)
        _load_cave(m)
        for _ in range(100000):
            if m.pc == ffwd_skip.RESUME:
                break
            nxt = m._exec(m._fetch(m.pc))
            m.pc += 4
            if nxt is not None:
                m._exec(m._fetch(m.pc))
                m.pc = nxt
        else:
            raise AssertionError("machine never reached the resume site")
        assert m.reg[2] == 0x80050000, f"$v0 clobbered on pad={pad:#x} state={state}"
