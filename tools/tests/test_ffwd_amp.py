"""Tests for tools/ffwd_amp.py (the L1+R1 hold-to-accelerate hook, engine edit 6).

Mirrors test_ffwd_port.py's approach: the cave is hand-encoded control flow
with hardware waits, so the bit-bang and the amplification loop are also
executed here by a mini MIPS interpreter against a fake SIO0 device and a
fake callback-table entry: chord held (the dispatcher body runs AMPLIFY times
per tick), chord released (one retail execution) and RXRDY-never-asserts
timeout, each asserting the clock word, the callback count, the debug
counters, the CR and the scratch registers come out right.

The dispatcher body the cave calls is the real retail bytes from the disc-1
tree (SCUS_941.63 0x8003D830..0x8003D8A0); the behavioural tests skip when
the tree is absent. The patch tests use a synthetic base with the retail hook
site bytes written in, like the shelved module's tests.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ffwd_amp

CALLER = 0x80040000  # the fake caller's return address ($ra sentinel)
SP0 = 0x801F0000
CB_TABLE = 0x80051548  # the dispatcher's callback table
HANDLER = 0x801E0100  # fake cb[0]: bumps CNT then returns
CNT = 0x801E0000  # the fake handler's counter word
CLOCK0 = 100  # the cutscene clock word's initial value

# scratch registers the prologue parks on the stack, with the sentinels the
# interpreter presets them to (they must come back unchanged). $at is not a
# sentinel: the dispatcher body clobbers it itself (lui $at, 0x8005).
_SENTINELS = ((ffwd_amp.T0, 0xDEAD0000), (ffwd_amp.T1, 0xDEAD0001),
              (ffwd_amp.V0, 0x00001234), (ffwd_amp.V1, 0xDEAD0003),
              (ffwd_amp.T8, 0xDEAD0004), (ffwd_amp.T9, 0xDEAD0005),
              (ffwd_amp.T2, 0xDEAD0006), (16, 0xDEAD0007), (17, 0xDEAD0008),
              (4, 0xDEAD0009), (5, 0xDEAD000A), (6, 0xDEAD000B), (7, 0xDEAD000C))

_ORIG = os.path.join(os.path.dirname(__file__), "..", "..", "work",
                     "colorfix_tree_d1", "SCUS_941.63.orig")
_needs_tree = pytest.mark.skipif(not os.path.isfile(_ORIG), reason="disc-1 tree absent")


def _synth_exe() -> bytearray:
    """A synthetic exe: the retail hook site written in, everything else zero
    (the cave region and the bystander bytes). Covers hook + cave in one run."""
    base = bytearray(ffwd_amp.file_offset(ffwd_amp.CAVE) + ffwd_amp.CAVE_LEN)
    off = ffwd_amp.file_offset(ffwd_amp.HOOK)
    base[off : off + 4] = ffwd_amp.HOOK_RETAIL
    base[off + 4 : off + 8] = ffwd_amp.DELAY_RETAIL
    return base


# --- patch tests -----------------------------------------------------------


def test_patch_exe_hooks_the_dispatcher_and_writes_the_cave() -> None:
    base = _synth_exe()
    out = ffwd_amp.patch_exe(bytes(base))
    assert len(out) == len(base)
    off = ffwd_amp.file_offset(ffwd_amp.HOOK)
    hook = int.from_bytes(out[off : off + 4], "little")
    assert hook >> 26 == 0x02  # j
    assert (hook & 0x03FFFFFF) << 2 | 0x80000000 == ffwd_amp.CAVE
    code = ffwd_amp.assemble_cave()
    c0 = ffwd_amp.file_offset(ffwd_amp.CAVE)
    assert out[c0 : c0 + len(code)] == code
    # bystanders untouched: everything outside the hook word and the cave code
    diff = [i for i in range(len(base))
            if base[i] != out[i] and not (off <= i < off + 4 or c0 <= i < c0 + len(code))]
    assert not diff


def test_hook_site_drift_is_rejected() -> None:
    base = _synth_exe()
    base[ffwd_amp.file_offset(ffwd_amp.HOOK)] ^= 0xFF
    with pytest.raises(ValueError, match="hook site"):
        ffwd_amp.patch_exe(bytes(base))


def test_delay_slot_drift_is_rejected() -> None:
    base = _synth_exe()
    base[ffwd_amp.file_offset(ffwd_amp.HOOK) + 4] ^= 0xFF
    with pytest.raises(ValueError, match="delay slot"):
        ffwd_amp.patch_exe(bytes(base))


def test_occupied_cave_is_rejected() -> None:
    base = _synth_exe()
    base[ffwd_amp.file_offset(ffwd_amp.CAVE) + 8] = 1
    with pytest.raises(ValueError, match="cave"):
        ffwd_amp.patch_exe(bytes(base))


def test_cave_is_within_its_region() -> None:
    code = ffwd_amp.assemble_cave()
    assert len(code) + 12 <= ffwd_amp.CAVE_LEN  # code + the three counters
    # the counter blob must sit past the code end, or the counter stores
    # corrupt the cave's own tail (the first layout's bug)
    assert ffwd_amp.DATA >= ffwd_amp.CAVE + len(code)


def test_cave_data_accesses_address_the_cave_not_the_module_base() -> None:
    """The page-up $at trick: the counters sit at CAVE+504, whose low half
    (0xBB7C) exceeds the positive 16-bit range, so $at goes one page up and
    the offset goes negative. A bare slot offset would land inside the
    module's own tables (the qa_ffwd4 bug class)."""
    assert ffwd_amp._DATA_HI == 0x8005
    assert ffwd_amp._DATA_OFF == ffwd_amp.DATA - (0x8005 << 16) < 0
    code = ffwd_amp.assemble_cave()
    for i in range(0, len(code), 4):
        word = int.from_bytes(code[i : i + 4], "little")
        op = word >> 26
        rs = (word >> 21) & 31
        imm = word & 0xFFFF
        if op in (0x23, 0x2B, 0x24, 0x28) and rs == ffwd_amp.AT:  # lw/sw/lbu/sb $at
            off = imm - 0x10000 if imm & 0x8000 else imm
            assert ffwd_amp._DATA_OFF <= off < ffwd_amp._DATA_OFF + 12, hex(i)
        if op in (0x23, 0x2B, 0x24, 0x28) and rs == ffwd_amp.T2:  # the SIO page
            assert 0x1000 <= imm < 0x2000, hex(i)


# --- mini MIPS interpreter: runs the cave against a fake SIO0 pad -----------


class _Machine:
    """Sparse 32-bit memory, the opcodes the cave and the dispatcher body
    emit, delay slots, and a fake SIO0: DR writes queue the pad's response
    bytes, SR bit 1 is RXRDY."""

    def __init__(self, pad: int | None, live: bool = True) -> None:
        self.mem: dict[int, int] = {}
        self.reg = [0] * 32
        self.pc = ffwd_amp.CAVE
        self.pad = pad  # active-low button halfword; None = no pad attached
        self.live = live  # RXRDY asserts on a DR write when True
        self.rxrdy = 0
        self.resp: list[int] = []
        self.writes = 0
        self.reg[31] = CALLER
        self.reg[ffwd_amp.SP] = SP0
        for reg, val in _SENTINELS:
            self.reg[reg] = val
        self.mem[ffwd_amp.CLOCK] = CLOCK0
        self.mem[CB_TABLE] = HANDLER  # cb[0] fires; cb[1..7] stay zero
        self.mem[CNT] = 0
        self.mem[ffwd_amp.SIO_CR] = 0  # the CR's boot value
        # the fake cb[0]: bump CNT through $at, then jr $ra
        for i, w in enumerate((ffwd_amp._LUI(ffwd_amp.AT, (CNT + 0x8000) >> 16),
                               ffwd_amp._LW(ffwd_amp.V0, ffwd_amp.AT, CNT - (((CNT + 0x8000) >> 16) << 16)),
                               ffwd_amp._ADDIU(ffwd_amp.V0, ffwd_amp.V0, 1),
                               ffwd_amp._SW(ffwd_amp.V0, ffwd_amp.AT, CNT - (((CNT + 0x8000) >> 16) << 16)),
                               0x03E00008, 0x00000000)):
            self.mem[HANDLER + 4 * i] = w
        # the real dispatcher body, retail bytes
        with open(_ORIG, "rb") as f:
            f.seek(ffwd_amp.file_offset(ffwd_amp.BODY))
            body = f.read(0x8003D8A0 - ffwd_amp.BODY)
        for i in range(0, len(body), 4):
            self.mem[ffwd_amp.BODY + i] = int.from_bytes(body[i : i + 4], "little")

    def _ld(self, addr: int) -> int:
        if addr == ffwd_amp.SIO_SR:
            return self.rxrdy << 1
        if addr == ffwd_amp.SIO_DR:
            val = self.resp.pop(0) if self.resp else 0
            self.rxrdy = 0
            return val
        return self.mem.get(addr, 0)

    def _st(self, addr: int, val: int) -> None:
        if addr == ffwd_amp.SIO_DR:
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
            # load/store: the 16-bit imm is SIGNED (the cave's counter offsets
            # are negative - an unsigned imm lands a page away from the blob)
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
                # hardware: target = (PC+4) + off*4 with PC = the branch word,
                # and self.pc is the delay slot (PC+4) here
                target = self.pc + (off << 2)
        elif op == 0x04:
            if self.reg[rs] == 0:
                off = imm - 0x10000 if imm & 0x8000 else imm
                target = self.pc + (off << 2)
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

    def run(self, max_steps: int = 60000) -> None:
        steps = 0
        while self.pc != CALLER:
            steps += 1
            assert steps < max_steps, "cave never returned to the caller (loop?)"
            word = self.mem.get(self.pc, 0)
            self.pc += 4
            target = self._exec(word)
            if target is not None:
                self._exec(self.mem.get(self.pc, 0))  # delay slot
                self.pc = target


def _run_cave(pad: int | None, live: bool = True) -> tuple[_Machine, int]:
    m = _Machine(pad, live)
    code = ffwd_amp.assemble_cave()
    for i in range(0, len(code), 4):
        m.mem[ffwd_amp.CAVE + i] = int.from_bytes(code[i : i + 4], "little")
    # the counters sit in zero-filled EXE padding (the junon write-proof
    # confirmed the game leaves the run alone), so they start at zero
    for i in range(3):
        m.mem[ffwd_amp.DATA + 4 * i] = 0
    m.run()
    clock = m.mem.get(ffwd_amp.CLOCK)
    assert clock is not None, "cave never advanced the clock"
    return m, clock


@_needs_tree
def test_chord_held_amplifies_the_dispatcher_and_restores_everything() -> None:
    held = (~ffwd_amp.RAW_CHORD) & 0xFFFF  # both shoulder bits 0 (active low)
    m, clock = _run_cave(held)
    assert clock == CLOCK0 + ffwd_amp.AMPLIFY
    assert m.mem[CNT] == ffwd_amp.AMPLIFY  # cb[0] ran once per body execution
    assert m.writes == 4  # exactly one pad transaction
    assert m.mem.get(ffwd_amp.SIO_CR, 0) == 0  # CR back to its boot value
    assert m.reg[ffwd_amp.SP] == SP0
    assert m.reg[31] == CALLER
    for reg, val in _SENTINELS:
        assert m.reg[reg] == val, f"${reg} not restored"


@_needs_tree
def test_chord_released_runs_the_body_once() -> None:
    m, clock = _run_cave(0xFFFF)  # nothing held: active low, all ones
    assert clock == CLOCK0 + 1
    assert m.mem[CNT] == 1
    assert m.writes == 4


@_needs_tree
def test_rxrdy_timeout_treats_the_chord_as_released() -> None:
    m, clock = _run_cave(0x0000, live=False)  # dead pad: RXRDY never asserts
    assert clock == CLOCK0 + 1  # one retail execution, no hang
    assert m.mem[CNT] == 1
    assert m.writes == 1  # bailed out of the first byte's spin
    assert m.mem[ffwd_amp.DATA + 8] == 1  # D_TO counted the timeout
    assert m.reg[ffwd_amp.SP] == SP0


@_needs_tree
def test_counters_count_entries_amplifications_and_timeouts() -> None:
    held = (~ffwd_amp.RAW_CHORD) & 0xFFFF
    m, _ = _run_cave(held)
    assert m.mem[ffwd_amp.DATA] == 1  # D_ENT: one cave entry
    assert m.mem[ffwd_amp.DATA + 4] == 1  # D_AMP: one amplified entry
    assert m.mem[ffwd_amp.DATA + 8] == 0  # D_TO: no timeout