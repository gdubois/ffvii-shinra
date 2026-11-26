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


def test_merge_takes_ctb_only_below_the_string_pool() -> None:
    sac = bytearray(V.ENGINE)
    ctb = bytearray(V.ENGINE)
    retail = bytearray(V.ENGINE)
    sac[0x1000] = 3  # CTB differs from retail here -> CTB byte wins
    ctb[0x1000] = 5
    sac[0x2000] = 3  # CTB matches retail -> SAC byte kept
    ctb[0x2000] = 0
    sac[V.POOL + 0x10] = 7  # in the string pool -> SAC kept even if CTB differs
    ctb[V.POOL + 0x10] = 9
    out = V.merge(bytes(sac), bytes(ctb), bytes(retail))
    assert out[0x1000] == 5
    assert out[0x2000] == 3
    assert out[V.POOL + 0x10] == 7


def test_check_cue_requires_the_real_name(tmp_path) -> None:
    image = tmp_path / "Game [Disc 1].bin"
    image.write_bytes(b"")
    (tmp_path / "Game [Disc 1].cue").write_bytes(b'FILE "Other.bin" BINARY\r\n')
    with pytest.raises(ValueError):
        V.check_cue(str(image))
    (tmp_path / "Game [Disc 1].cue").write_bytes(b'FILE "Game [Disc 1].bin" BINARY\r\n')
    V.check_cue(str(image))
