"""dsgdb.py - DuckStation GDB-remote watchpoint capture for autonomous RE.

DuckStation's GDB server (settings.ini: ``EnableGDBServer`` / ``GDBServerPort``,
default 2345) speaks the GNU remote serial protocol. This client connects,
arms a write watchpoint on a guest address, resumes emulation and logs the PC
(a register snapshot plus a code dump around the PC on every new site) on each
hit: the writer-identification measurement PCSX-Redux cannot provide (no data
watchpoints in its Lua API, and per-frame watchpoints cost ~1.3 fps there).

    python tools/qa/dsgdb.py --addr 0x80051568 --hits 40 --seconds 60 \
        --out work/ds_wp

Drive the game with tools/qa/dsinput.py while the capture runs; the log line
per hit carries wall-clock seconds, the hit sequence, the PC and key
registers. New PCs also dump 256 bytes around themselves to <out>/pc_*.bin
for offline disassembly.

Protocol: packets are ``$payload#checksum`` (hex sum of payload bytes mod 256),
acked by the peer with ``+``/``-``. Watchpoint packets are ``Z2<addr>,<len>``
(write) and ``z2`` (remove). A stop is reported as a ``T`` packet; ``g``
returns the register file in DuckStation's target.xml order, big-endian on
the wire (``pc`` sits at ``PC_REG_INDEX``).
"""
from __future__ import annotations

import argparse
import socket
import time
from pathlib import Path
from typing import Protocol

PC_REG_INDEX = 37  # legacy 'g' order: r0..r31, lo, hi, ?, ?, pc (regnum 37 in DS target.xml)
SNAP_REGS = ("r2", "r3", "r4", "r5", "r6", "r7", "r28", "r29", "r30", "r31")
REG_NAMES = tuple(f"r{i}" for i in range(32)) + ("lo", "hi", "pc")
DUMP_AROUND = 256


def checksum(payload: bytes) -> str:
    """The two hex digits the protocol appends after ``#``."""
    return "%02x" % (sum(payload) & 0xFF)


def bswap32(value: int | None) -> int:
    """DuckStation dumps registers big-endian over the wire; the CPU is LE."""
    if value is None:
        return 0
    return int.from_bytes(value.to_bytes(4, "little"), "big")


def encode(payload: bytes) -> bytes:
    return b"$" + payload + b"#" + checksum(payload).encode()


def parse_stop(packet: str) -> int | None:
    """Signal number of a stop packet (``T`` or DuckStation's ``S``), else None."""
    if not packet or packet[0] not in "TS":
        return None
    head = packet[1:].split(";", 1)[0]
    return int(head, 16) if head else None


def parse_regs(hex_words: str) -> list[int | None]:
    """Legacy ``g`` words; DuckStation marks unpopulated slots ``xxxxxxxx``."""
    out: list[int | None] = []
    for i in range(0, len(hex_words), 8):
        word = hex_words[i : i + 8]
        out.append(None if word.startswith("x") else int(word, 16))
    return out


def parse_mem(hex_bytes: str) -> bytes:
    return bytes.fromhex(hex_bytes)


class SockLike(Protocol):
    """The socket surface RSP uses; lets tests inject a fake."""

    def recv(self, n: int) -> bytes: ...

    def sendall(self, data: bytes) -> None: ...

    def close(self) -> None: ...


class RSP:
    """Minimal remote-serial-protocol client over a connected socket."""

    def __init__(self, sock: SockLike) -> None:
        self._sock = sock
        self._buf = bytearray()

    def close(self) -> None:
        self._sock.close()

    def _fill(self) -> bool:
        try:
            data = self._sock.recv(4096)
        except TimeoutError:
            return False
        if not data:
            return False
        self._buf += data
        return True

    def send(self, payload: bytes, timeout: float = 5.0) -> None:
        self._sock.sendall(encode(payload))
        deadline = time.monotonic() + timeout
        while True:
            while not self._buf and not self._fill():
                if time.monotonic() > deadline:
                    raise ConnectionError("no ack from server")
            first = self._buf[0]
            if first == ord("+"):
                self._buf.pop(0)
                return
            if first == ord("-"):
                self._buf.pop(0)
                self._sock.sendall(encode(b""))
                continue
            # a packet arrived where an ack was expected: leave it for recv
            return

    def recv(self, timeout: float = 5.0) -> str | None:
        deadline = time.monotonic() + timeout
        while True:
            if len(self._buf) >= 1:
                if self._buf[0] in (ord("+"), ord("-")):
                    self._buf.pop(0)
                    continue
                if self._buf[0] == ord("$"):
                    end = self._buf.find(b"#", 1)
                    if end < 0:
                        if time.monotonic() > deadline:
                            return None
                        if not self._fill():
                            return None
                        continue
                    want = bytes(self._buf[end + 1 : end + 3])
                    if len(want) < 2:
                        if not self._fill():
                            return None
                        continue
                    payload = bytes(self._buf[1:end])
                    self._buf = bytearray(self._buf[end + 3 :])
                    if want.decode() == checksum(payload):
                        return payload.decode("utf-8", "replace")
                    continue
            if time.monotonic() > deadline:
                return None
            if not self._fill():
                continue

    def sync(self, timeout: float = 3.0) -> str | None:
        """No-op: the fork's stub handler dies on any control packet.

        Measured 2026-12-19: ``\\x03``, ``?`` and ``c`` each silence the
        stub for the rest of the connection; only ``m`` packets are
        answered. Interrupting syncs are gone from the DS harness.
        """
        return None

    def command(self, payload: bytes, timeout: float = 5.0) -> str | None:
        self.send(payload)
        return self.recv(timeout)


def connect(port: int, timeout: float = 10.0) -> RSP:
    sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    sock.settimeout(0.25)  # recv loops on their own deadlines; _fill just polls
    return RSP(sock)


def arm_write(rsp: RSP, addr: int, length: int = 4) -> None:
    rsp.command(b"Z2%08x,%02x" % (addr, length))


def disarm_write(rsp: RSP, addr: int, length: int = 4) -> None:
    rsp.command(b"z2%08x,%02x" % (addr, length))


def read_regs(rsp: RSP) -> list[int | None]:
    pkt = rsp.command(b"g")
    if pkt is None:
        raise ConnectionError("no register reply")
    return parse_regs(pkt)


def read_mem(rsp: RSP, addr: int, size: int) -> bytes:
    pkt = rsp.command(b"m%08x,%04x" % (addr, size))
    if pkt is None:
        raise ConnectionError("no memory reply")
    return parse_mem(pkt)


def read_mem16(rsp: RSP, addr: int) -> int:
    return int.from_bytes(read_mem(rsp, addr, 2), "little")


def wait_responsive(rsp: RSP, addr: int, timeout: float = 120.0) -> bool:
    """Poll a word until the stub acks; early in boot it swallows packets."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            read_mem(rsp, addr, 4)
            return True
        except ConnectionError:
            time.sleep(2.0)
    return False


def write_mem(rsp: RSP, addr: int, data: bytes) -> None:
    """M packet: overwrite guest memory (little-endian on PSX)."""
    pkt = b"M%08x,%02x:" % (addr, len(data)) + data.hex().encode("ascii")
    if rsp.command(pkt) is None:
        raise ConnectionError("no memory-write reply")


def hit_loop(
    rsp: RSP,
    addr: int,
    length: int,
    hits: int,
    seconds: float,
    out: Path,
    log,
) -> list[int]:
    """Arm the watchpoint on an open, stopped session and log hits.

    One ``hit`` line per stop (sequence, seconds since call, epoch, PC, a
    register snapshot) plus a 256-byte code dump around every new PC; returns
    the list of hit PCs.
    """
    pcs: list[int] = []
    seen: dict[int, int] = {}
    start = time.monotonic()
    arm_write(rsp, addr, length)
    rsp.command(b"c")
    log.write(f"armed c={time.monotonic() - start:.1f}\n")
    seq = 0
    while seq < hits and time.monotonic() - start < seconds:
        pkt = rsp.recv(timeout=max(1.0, seconds - (time.monotonic() - start)))
        if pkt is None:
            log.write(f"timeout seq={seq}\n")
            break
        if parse_stop(pkt) is None:
            log.write(f"nonstop {pkt[:40]!r} seq={seq}\n")
            rsp.command(b"c")
            continue
        seq += 1
        regs = read_regs(rsp)
        pc = bswap32(regs[PC_REG_INDEX])
        pcs.append(pc)
        snap = " ".join(
            f"{n}={bswap32(regs[REG_NAMES.index(n)]):08X}" for n in SNAP_REGS
        )
        now = time.monotonic() - start
        log.write(
            f"hit {seq} t={now:.1f} epoch={time.time():.3f} "
            f"pc={pc:08X} {snap}\n"
        )
        if pc not in seen:
            seen[pc] = seq
            lo = pc - DUMP_AROUND // 2
            dump = read_mem(rsp, lo, DUMP_AROUND)
            (out / f"pc_{pc:08X}.bin").write_bytes(dump)
            log.write(f"dump pc={pc:08X} base={lo:08X} hits1\n")
        else:
            log.write(f"repeat pc={pc:08X} count={seen[pc]}\n")
            seen[pc] = seq
        rsp.command(b"c")
    disarm_write(rsp, addr, length)
    log.write(f"done hits={seq} pcs={len(seen)}\n")
    return pcs


def capture(
    port: int,
    addr: int,
    length: int,
    hits: int,
    seconds: float,
    out: Path,
) -> list[int]:
    """Arm the watchpoint and log hits until ``hits`` or ``seconds`` elapse."""
    out.mkdir(parents=True, exist_ok=True)
    rsp = connect(port)
    with (out / "log.txt").open("w", encoding="utf-8") as log:
        reason = rsp.sync()
        log.write(f"connect stop={reason!r} addr={addr:08X} len={length}\n")
        pcs = hit_loop(rsp, addr, length, hits, seconds, out, log)
    rsp.close()
    return pcs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=2345)
    ap.add_argument("--addr", type=lambda s: int(s, 0), required=True)
    ap.add_argument("--len", type=int, default=4)
    ap.add_argument("--hits", type=int, default=40)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--out", type=Path, default=Path("work/ds_wp"))
    a = ap.parse_args()
    capture(a.port, a.addr, a.len, a.hits, a.seconds, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())