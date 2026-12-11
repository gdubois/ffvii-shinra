#!/usr/bin/env python3
"""Disassemble PS1 game code at a runtime (KSEG0) address.

Consolidates the ad-hoc capstone disasm scripts the ffwd investigations grew in
work/ (qa_ffwd_clock/disasm_driver.py, qa_ffwd_clock/disasm_re.py, waitre/disasm.py)
into one reusable tool. Placement: tools/, because disassembly needs capstone
(third-party). The PS-X EXE header parse below (parse_psx_exe) is dependency-free
and is the piece that would move to psxkit if a second consumer -- the EXE
patchers -- ever needs it.

Images understood:
  - PS-X EXE (boot exe, e.g. SCUS_941.63): auto-detected by the "PS-X EXE" magic.
    The load base and the text's file offset come from the header, not a hardcoded
    constant: load addr @0x18; the loaded image is the file tail, so its file
    offset = filesize - image_size (@0x1c). For SCUS_941.63 that is 0x80010000 /
    0x800 -- the same mapping the investigation scripts hardcoded.
  - Raw image (e.g. a gunzipped .X engine module): pass --base <ram>; file offset
    0 maps to --base. A gzip stream is decompressed automatically (a .X module
    carries an 8-byte prefix before the stream, which is skipped).

The CPU sees little-endian MIPS here: capstone CS_MODE_MIPS32's default endianness
decodes known instructions correctly, big-endian does not (verified against the
boot exe). capstone 6 renders MIPS operands as "$reg" with lowercase hex and
"off($base)" memory operands, which is what --xrefs parses.

Usage:
  python3 -X utf8 tools/psx_disasm.py <image> <ram_addr> [--len N] [--xrefs] [--base RAM]

    <ram_addr>   hex (0x...) or decimal runtime address
    --len N      bytes to disassemble (default 0x100)
    --xrefs      annotate lui(+ori)+memory pairs with the absolute RAM address built
    --base RAM   load base for a raw image (required unless the image is a PS-X EXE)
"""

from __future__ import annotations

import argparse
import gzip
import re
import struct
import sys

from capstone import CS_ARCH_MIPS, CS_MODE_MIPS32, Cs

EXE_MAGIC = b"PS-X EXE"
GZIP_MAGIC = b"\x1f\x8b"
# memory operand "off($base)" with off possibly negative; capstone 6 MIPS style
_MEM_RE = re.compile(r"(-?0x[0-9a-f]+|-?\d+)\(\s*(\$\w+)\s*\)")
# kernel RAM window for --xrefs annotations (KSEG0 up to just past the 2 MB stack)
_RAM_LO, _RAM_HI = 0x80000000, 0x80200000


def parse_psx_exe(data: bytes) -> tuple[int, int] | None:
    """Return (load_addr, image_file_offset) from a PS-X EXE header, else None.

    The loaded image is the file tail, so image_file_offset = len(data) - image_size.
    Raises ValueError if the header implies an implausible offset.
    """
    if data[:8] != EXE_MAGIC:
        return None
    (load_addr,) = struct.unpack_from("<I", data, 0x18)
    (image_size,) = struct.unpack_from("<I", data, 0x1C)
    image_off = len(data) - image_size
    if not 0 < image_off < len(data):
        raise ValueError(
            f"PS-X EXE header implies image offset {image_off:#x} "
            f"(image_size={image_size:#x}, filesize={len(data):#x})"
        )
    return load_addr, image_off


def load_image(path: str, base: int | None) -> tuple[bytes, int, int]:
    """Return (code_bytes, load_addr, image_file_offset) for the image at path."""
    with open(path, "rb") as fh:
        data = fh.read()
    exe = parse_psx_exe(data)
    if exe is not None:
        return data, exe[0], exe[1]
    if data[:2] == GZIP_MAGIC:
        data = gzip.decompress(data)
    elif data[8:10] == GZIP_MAGIC:  # .X module: 8-byte prefix before the gzip stream
        data = gzip.decompress(data[8:])
    if base is None:
        sys.exit(f"{path}: not a PS-X EXE and no --base given (raw image needs a load address)")
    return data, base, 0


def _xref_note(ins, himark: dict[str, int]) -> str:
    """Track lui/ori immediates; on a memory op whose base was built, resolve it.

    himark maps a register to the 32-bit value most recently built into it via a
    lui (high half) optionally completed by an ori (low half). Heuristic: a register
    reused for an unrelated lui later will mis-annotate; the RAM-window filter keeps
    the noise down.
    """
    mnemonic, ops = ins.mnemonic, ins.op_str
    if mnemonic == "lui":
        reg, imm = (part.strip() for part in ops.split(","))
        himark[reg] = int(imm, 0) << 16
        return ""
    if mnemonic == "ori":
        rd, rs, imm = (part.strip() for part in ops.split(","))
        if rs in himark:
            himark[rd] = (himark[rs] & 0xFFFF0000) | int(imm, 0)
        return ""
    mem = _MEM_RE.search(ops)
    if mem is None:
        return ""
    off, reg = int(mem.group(1), 0), mem.group(2)
    if reg not in himark:
        return ""
    addr = (himark[reg] + off) & 0xFFFFFFFF
    if _RAM_LO <= addr < _RAM_HI:
        return f"   ; ABS {addr:#010x}"
    return ""


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("image", help="PS-X EXE, or a raw/gunzipped image (use --base)")
    ap.add_argument("ram_addr", help="runtime address, hex (0x...) or decimal")
    ap.add_argument(
        "--len", type=lambda s: int(s, 0), default=0x100,
        help="bytes to disassemble (default 0x100)",
    )
    ap.add_argument(
        "--xrefs", action="store_true",
        help="annotate absolute RAM addresses built via lui(+ori)+memory",
    )
    ap.add_argument(
        "--base", type=lambda s: int(s, 0), default=None,
        help="load base for a raw image (required unless the image is a PS-X EXE)",
    )
    args = ap.parse_args(argv)

    code, load_addr, img_off = load_image(args.image, args.base)
    start = int(args.ram_addr, 0)
    offset = start - load_addr + img_off
    img_end = load_addr + len(code) - img_off
    if not 0 <= offset < len(code):
        sys.exit(f"address {start:#x} is outside the image [{load_addr:#x}, {img_end:#x})")

    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32)
    himark: dict[str, int] = {}
    end = min(offset + args.len, len(code))
    for ins in md.disasm(code[offset:end], start):
        note = _xref_note(ins, himark) if args.xrefs else ""
        print(f"{ins.address:#010x}: {ins.mnemonic} {ins.op_str}{note}")


if __name__ == "__main__":
    main()
