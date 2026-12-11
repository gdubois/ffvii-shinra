"""Tests for tools/psx_disasm.py (the reusable PS1 disassembly helper)."""

import os
import struct
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
pytest.importorskip("capstone")  # the helper imports capstone at module load

import psx_disasm as M


def _fake_exe(load_addr: int, image_size: int, header_size: int = 0x800) -> bytes:
    header = bytearray(header_size)
    header[0:8] = M.EXE_MAGIC
    struct.pack_into("<I", header, 0x18, load_addr)
    struct.pack_into("<I", header, 0x1C, image_size)
    return bytes(header) + b"\xcc" * image_size


def test_parse_psx_exe_derives_tail_mapping() -> None:
    # the loaded image is the file tail: offset = filesize - image_size
    assert M.parse_psx_exe(_fake_exe(0x80010000, 0x100)) == (0x80010000, 0x800)


def test_parse_psx_exe_rejects_non_exe() -> None:
    assert M.parse_psx_exe(b"this is not a psx exe file!!") is None


def test_parse_psx_exe_rejects_implausible_offset() -> None:
    header = bytearray(0x800)
    header[0:8] = M.EXE_MAGIC
    struct.pack_into("<I", header, 0x18, 0x80010000)
    struct.pack_into("<I", header, 0x1C, 0x99999999)  # image bigger than the file
    with pytest.raises(ValueError):
        M.parse_psx_exe(bytes(header))


def test_load_image_raw_uses_base(tmp_path) -> None:
    p = tmp_path / "raw.bin"
    p.write_bytes(b"\x00" * 16)
    code, load_addr, img_off = M.load_image(str(p), 0x800A0000)
    assert (code, load_addr, img_off) == (b"\x00" * 16, 0x800A0000, 0)


class _FakeIns:
    """Duck type for _xref_note, which only reads .mnemonic and .op_str."""

    def __init__(self, mnemonic: str, op_str: str) -> None:
        self.mnemonic = mnemonic
        self.op_str = op_str


def test_xref_note_resolves_lui_plus_memory() -> None:
    himark: dict[str, int] = {}
    assert M._xref_note(_FakeIns("lui", "$at, 0x800f"), himark) == ""
    assert M._xref_note(_FakeIns("lw", "$v0, 0x39e4($at)"), himark) == "   ; ABS 0x800f39e4"


def test_xref_note_ori_completes_low_half() -> None:
    himark: dict[str, int] = {}
    M._xref_note(_FakeIns("lui", "$at, 0x800f"), himark)
    M._xref_note(_FakeIns("ori", "$at, $at, 0x39e4"), himark)
    assert M._xref_note(_FakeIns("sw", "$s1, 0($at)"), himark) == "   ; ABS 0x800f39e4"


def test_xref_note_ignores_non_ram_bases() -> None:
    himark: dict[str, int] = {}
    M._xref_note(_FakeIns("lui", "$t0, 0x1f80"), himark)  # scratchpad, not kernel RAM
    assert M._xref_note(_FakeIns("lw", "$v0, 0($t0)"), himark) == ""
