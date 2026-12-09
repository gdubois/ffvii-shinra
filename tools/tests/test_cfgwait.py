"""Tests for tools/cfgwait.py (boot-exe Wait-by-default edit)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cfgwait as M


def fake_exe() -> bytearray:
    """A zeroed exe long enough for both edit sites, retail words in place."""
    exe = bytearray(b"\x00" * (M.file_offset(M.STORE) + 8))
    exe[M.file_offset(M.ORIG) : M.file_offset(M.ORIG) + 4] = M.RETAIL
    exe[M.file_offset(M.STORE) : M.file_offset(M.STORE) + 4] = M.STORE_RETAIL
    return exe


def test_patch_flips_only_the_default_immediate():
    exe = fake_exe()
    out = M.patch(bytes(exe))
    off = M.file_offset(M.ORIG)
    assert out[off : off + 4] == M.DEFAULT
    assert out == bytes(exe[:off] + M.DEFAULT + bytes(exe[off + 4 :]))


def test_patch_rejects_a_drifted_base():
    exe = fake_exe()
    exe[M.file_offset(M.ORIG)] ^= 0xFF
    with pytest.raises(AssertionError, match="not the retail ori"):
        M.patch(bytes(exe))
    exe = fake_exe()
    exe[M.file_offset(M.STORE) + 1] ^= 0xFF
    with pytest.raises(AssertionError, match="not the retail sh"):
        M.patch(bytes(exe))