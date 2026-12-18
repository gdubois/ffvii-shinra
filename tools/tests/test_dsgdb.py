"""Unit tests for the DuckStation GDB-remote client in tools/qa/dsgdb.py.

The emulator is not involved: the protocol layer (checksum, packet framing,
ack handling, stop/register parsing) is tested against byte fixtures, which
is where a wrong assumption would silently desync a live capture.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "qa"))

import dsgdb


class FakeSock:
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = list(chunks)
        self.sent: list[bytes] = []

    def recv(self, _n: int) -> bytes:
        return self._chunks.pop(0) if self._chunks else b""

    def sendall(self, data: bytes) -> None:
        self.sent.append(data)

    def close(self) -> None:
        pass

    def settimeout(self, _t: float) -> None:
        pass


def test_checksum_vectors() -> None:
    assert dsgdb.checksum(b"abc") == "26"  # 97+98+99 = 294 = 0x126
    assert dsgdb.checksum(b"") == "00"
    assert dsgdb.checksum(b"OK") == "9a"


def test_encode_framing() -> None:
    assert dsgdb.encode(b"abc") == b"$abc#26"


def test_parse_stop_signals() -> None:
    assert dsgdb.parse_stop("T05;thread:0:p0.0;") == 5
    assert dsgdb.parse_stop("T02;thread:0:p0.0;") == 2
    assert dsgdb.parse_stop("OK") is None
    assert dsgdb.parse_stop("T") is None


def test_parse_regs_pc_at_word_37_byteswapped() -> None:
    # DuckStation's legacy 'g' puts pc at wire word 37, dumped big-endian:
    # 0x8001155C arrives as 5c150180. Slots DS never populates are 'xxxxxxxx'.
    words = ["00000000"] * 37 + ["5c150180", "xxxxxxxx"]
    regs = dsgdb.parse_regs("".join(words))
    assert len(regs) == 39
    assert dsgdb.bswap32(regs[dsgdb.PC_REG_INDEX]) == 0x8001155C
    assert regs[38] is None
    assert dsgdb.bswap32(None) == 0


def test_parse_mem() -> None:
    assert dsgdb.parse_mem("0102ff") == b"\x01\x02\xff"


def test_write_mem_packet() -> None:
    sock = FakeSock([b"+", dsgdb.encode(b"OK")])
    rsp = dsgdb.RSP(sock)
    dsgdb.write_mem(rsp, 0x8009C747, b"\xff")
    assert sock.sent == [dsgdb.encode(b"M8009c747,01:ff")]


def test_read_mem16_little_endian() -> None:
    sock = FakeSock([b"+", dsgdb.encode(b"3412")])
    rsp = dsgdb.RSP(sock)
    assert dsgdb.read_mem16(rsp, 0x800F7DAA) == 0x1234
    assert sock.sent == [dsgdb.encode(b"m800f7daa,0002")]


def test_send_waits_for_ack() -> None:
    sock = FakeSock([b"+"])
    rsp = dsgdb.RSP(sock)
    rsp.send(b"q")
    assert sock.sent == [dsgdb.encode(b"q")]


def test_send_retries_on_nack() -> None:
    sock = FakeSock([b"-", b"+"])
    rsp = dsgdb.RSP(sock)
    rsp.send(b"q")
    assert sock.sent == [dsgdb.encode(b"q"), dsgdb.encode(b"")]


def test_recv_skips_acks_and_verifies_checksum() -> None:
    sock = FakeSock([b"+$OK#9a"])
    rsp = dsgdb.RSP(sock)
    assert rsp.recv(timeout=1.0) == "OK"


def test_recv_keeps_packet_seen_during_send() -> None:
    # a packet can arrive where an ack was expected: send must not eat its '$'
    sock = FakeSock([b"$OK#9a"])
    rsp = dsgdb.RSP(sock)
    rsp.send(b"q")
    assert rsp.recv(timeout=1.0) == "OK"


def test_recv_times_out_empty() -> None:
    rsp = dsgdb.RSP(FakeSock([]))
    assert rsp.recv(timeout=0.01) is None