"""Tests for tools/dmgcap.py (BATINI.X damage-limit edit)."""

import gzip
import os
import struct
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "psxkit"))
import dmgcap as M

from psxkit import codecs


def fake_batini(limit: int = M.OLD) -> bytes:
    """A BATINI container of the real size with the two limit instructions in place."""
    data = bytearray(M.DECOMP)
    for off in M.SITES:
        struct.pack_into("<HH", data, off, limit, 0x3402)
    return struct.pack("<II", len(data), 0) + codecs.gzip_member(bytes(data), 6)


def test_patch_changes_only_the_two_immediates() -> None:
    out = M.patch(fake_batini(), 32000)
    before = gzip.decompress(fake_batini()[8:])
    after = gzip.decompress(out[8:])
    assert [i for i in range(M.DECOMP) if before[i] != after[i]] == [
        off + k for off in M.SITES for k in (0, 1)
    ]
    assert struct.unpack_from("<HH", after, M.SITES[1]) == (32000, 0x3402)


def test_recompression_reproduces_the_input_member() -> None:
    raw = fake_batini()
    assert codecs.gzip_member(gzip.decompress(raw[8:]), 6) == raw[8:]


def test_patch_refuses_a_file_without_the_retail_pattern() -> None:
    with pytest.raises(ValueError):
        M.patch(fake_batini(32000), 32000)
    with pytest.raises(ValueError):
        M.patch(b"\x00" * 100, 32000)
