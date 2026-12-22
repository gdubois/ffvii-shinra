"""Patch one guest RAM word inside a DuckStation save state, offline.

Save-state restore brings back the RAM the state was captured with -
including any patched code resident in RAM - so a disc rebuild alone
never reaches a state captured on an older build. This rewrites one
4-byte guest word in place (decompress, patch, recompress, fix the
compressed-size header field) so the state carries the new code.

RAM is located by a known guest word: --pattern-ram is a RAM address
whose current 4 bytes are given as hex --pattern (e.g. a distinctive
cave entry instruction). Every other address follows by offset.

Usage (repo root):
    python -X utf8 tools/qa/patch_duckstate.py in.sav out.sav \
        --pattern-ram 0x8004A700 --pattern 0500083C \
        --addr 0x8004A7xx --word 28840001
"""
import argparse
import struct
import sys
import zlib
from pathlib import Path

try:
    import zstandard
except ImportError:  # zstd states are the common case; zlib-only setups exist
    zstandard = None  # type: ignore[assignment]


def read_header(buf: bytes) -> tuple[tuple[int, int, int, int], int]:
    magic, _version = struct.unpack("<II", buf[0:8])
    if magic != 0x43435544:
        raise SystemExit(f"not a DuckStation state: magic {magic:#010x}")
    fields = struct.unpack("<14I", buf[0xA8:0xE0])
    # 14 fields: ..., dct, dcz, duz, odt at indices 8..11; dcz at 0xCC.
    return fields[8:12], 0xA8 + 9 * 4


def decompress(raw: bytes, dct: int) -> bytes:
    if dct == 2:
        if zstandard is None:
            raise SystemExit("zstd state needs the zstandard package")
        return zstandard.ZstdDecompressor().decompressobj().decompress(raw)
    if dct == 1:
        return zlib.decompress(raw)
    if dct == 0:
        return raw
    raise SystemExit(f"unknown data compression type {dct}")


def compress(blob: bytes, dct: int) -> bytes:
    if dct == 2:
        if zstandard is None:
            raise SystemExit("zstd state needs the zstandard package")
        return zstandard.ZstdCompressor().compress(blob)
    if dct == 1:
        return zlib.compress(blob)
    if dct == 0:
        return blob
    raise SystemExit(f"unknown data compression type {dct}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--pattern-ram", required=True, type=lambda s: int(s, 0))
    ap.add_argument("--pattern", required=True, help="hex bytes of the word at --pattern-ram")
    ap.add_argument("--addr", required=True, type=lambda s: int(s, 0))
    ap.add_argument("--word", required=True, help="new 4-byte guest word, hex")
    a = ap.parse_args()
    buf = Path(a.src).read_bytes()
    (dct, dcz, duz, odt), dcz_off = read_header(buf)
    blob = bytearray(decompress(buf[odt:odt + dcz], dct))
    if len(blob) != duz:
        raise SystemExit(f"decompressed {len(blob)} != header duz {duz}")
    needle = bytes.fromhex(a.pattern)
    idx = blob.find(needle)
    if idx < 0:
        raise SystemExit(f"pattern {a.pattern} not found in state blob")
    if blob.find(needle, idx + 1) >= 0:
        raise SystemExit(f"pattern {a.pattern} not unique in state blob")
    off = idx + (a.addr - a.pattern_ram)
    old = struct.unpack_from("<I", blob, off)[0]
    new = int(a.word, 16)
    struct.pack_into("<I", blob, off, new)
    print(f"patched {a.addr:#010x}: {old:#010x} -> {new:#010x}")
    packed = compress(bytes(blob), dct)
    out = bytearray(buf[:odt]) + bytearray(packed)
    struct.pack_into("<I", out, dcz_off, len(packed))
    Path(a.dst).write_bytes(out)
    print(f"wrote {a.dst}: dcz {dcz} -> {len(packed)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
