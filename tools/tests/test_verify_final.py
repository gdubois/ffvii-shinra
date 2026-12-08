"""Tests for tools/verify_final.py (pure parts of the shipped-image verifier)."""

import os
import struct
import sys
import zlib

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import verify_final as V


def container(data: bytes) -> bytes:
    """On-disc BATTLE.X container framing: u32 sizes + a gzip member."""
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = co.compress(data) + co.flush()
    member = (
        b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\x03"
        + raw
        + struct.pack("<II", zlib.crc32(data), len(data))
    )
    return struct.pack("<II", len(data), 0x741D8) + member


def test_inflate_recovers_the_engine_bytes() -> None:
    engine = bytes(range(256)) * (V.ENGINE // 256) + bytes(V.ENGINE % 256)
    assert len(engine) == V.ENGINE
    assert V.inflate(container(engine)) == engine


def test_inflate_rejects_a_bad_container() -> None:
    blob = container(bytes(V.ENGINE))
    bad = struct.pack("<II", V.ENGINE - 1, 0x741D8) + blob[8:]
    with pytest.raises(ValueError):
        V.inflate(bad)


def test_waitfix_retargets_only_table_entry_one() -> None:
    sac = bytearray(V.ENGINE)
    sac[0x1B4:0x1B8] = (0x800A38B0).to_bytes(4, "little")  # the no-pause stub
    sac[0x1000] = 3  # everything else must survive untouched
    out = V.waitfix(bytes(sac))
    assert out[0x1B4:0x1B8] == (0x800A38AC).to_bytes(4, "little")  # the pause stub
    assert out[:0x1B4] == bytes(sac)[:0x1B4]
    assert out[0x1B8:] == bytes(sac)[0x1B8:]
    assert out[0x1000] == 3


def test_waitfix_rejects_a_moved_table() -> None:
    sac = bytearray(V.ENGINE)  # entry 1 left zeroed: the table moved
    with pytest.raises(ValueError):
        V.waitfix(bytes(sac))


def test_check_cue_requires_the_real_name(tmp_path) -> None:
    image = tmp_path / "Game [Disc 1].bin"
    image.write_bytes(b"")
    (tmp_path / "Game [Disc 1].cue").write_bytes(b'FILE "Other.bin" BINARY\r\n')
    with pytest.raises(ValueError):
        V.check_cue(str(image))
    (tmp_path / "Game [Disc 1].cue").write_bytes(b'FILE "Game [Disc 1].bin" BINARY\r\n')
    V.check_cue(str(image))
