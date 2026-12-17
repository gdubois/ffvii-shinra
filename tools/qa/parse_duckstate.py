"""Read a DuckStation save state's guest RAM without the emulator.

The 2026-12-17 New Game freeze forensics (work/hooktest2/black screen.sav) needed
the frozen RAM: which words the game held, and whether the ffwd hook's cave
region still carried its code. This parses the .sav container and decompresses
the serialized core so words and regions can be inspected offline.

Container layout (src/core/save_state_version.h, version 109 as written by
DuckStation 1.4): magic u32 ("DUCC" as 0x43435544 LE), version u32, title
128 B, serial 32 B, then 14 u32 header fields at 0xA8; the core blob sits at
offset_to_data with data_compression_type 1 = zlib, 2 = zstd. Inside the blob
the RAM region is stored as host-order (little-endian) u32 words, so a guest
word W appears as struct.pack("<I", W) bytes.

The RAM base is not stored as an address: locate it by searching the blob for
the little-endian encoding of one guest word whose RAM address is known
(--pattern / --pattern-ram), then every other word follows by offset.

Usage (repo root):
    python -X utf8 tools/qa/parse_duckstate.py work/hooktest2/black screen.sav \
        --pattern-ram 0x8003D854 --pattern 080188E4 \
        --words 0x80051568 0x80095DD4 0x80062D78 \
        --regions hookcave:0x80062390:16
"""
import argparse
import struct
import zlib

try:
    import zstandard
except ImportError:  # zstd states are the common case; zlib-only setups exist
    zstandard = None  # type: ignore[assignment]


def read_header(buf: bytes) -> dict:
    magic, version = struct.unpack("<II", buf[0:8])
    if magic != 0x43435544:
        raise SystemExit(f"not a DuckStation state: magic {magic:#010x}")
    title = buf[8:8 + 128].split(b"\0")[0]
    serial = buf[0x88:0x88 + 32].split(b"\0")[0]
    (_mpl, _omp, _msi, _sc, _st, _sh, _scs, _oss,
     dct, dcz, duz, odt, _eol, _eoo) = struct.unpack("<14I", buf[0xA8:0xE0])
    return {"title": title, "serial": serial, "version": version,
            "data": (dct, dcz, duz, odt)}


def read_blob(buf: bytes, data: tuple) -> bytes:
    dct, dcz, duz, odt = data
    raw = buf[odt:odt + dcz]
    if dct == 2:
        if zstandard is None:
            raise SystemExit("zstd state needs the zstandard package")
        return zstandard.ZstdDecompressor().decompressobj().decompress(raw)
    if dct == 1:
        return zlib.decompress(raw)
    if dct == 0:
        return raw[:duz]
    raise SystemExit(f"unknown data compression type {dct}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("state")
    ap.add_argument("--pattern", help="guest word hex, little-endian bytes of the marker")
    ap.add_argument("--pattern-ram", type=lambda s: int(s, 0),
                    help="RAM address the marker word lives at")
    ap.add_argument("--words", nargs="*",
                    type=lambda s: int(s, 0), help="guest word addresses to dump")
    ap.add_argument("--regions", action="append", default=[],
                    help="name:ram:len hex regions to checksum (sum, nonzero bytes)")
    args = ap.parse_args()

    with open(args.state, "rb") as fh:
        buf = fh.read()
    hdr = read_header(buf)
    blob = read_blob(buf, hdr["data"])
    print(f"{args.state}: {hdr['title'].decode(errors='replace')} "
          f"{hdr['serial'].decode(errors='replace')} v{hdr['version']} "
          f"blob {len(blob)} bytes")

    base = 0
    if args.pattern and args.pattern_ram is not None:
        pat_bytes = struct.pack("<I", int(args.pattern, 16))
        off = blob.find(pat_bytes)
        if off < 0:
            raise SystemExit(f"marker {args.pattern} not in blob")
        base = off - (args.pattern_ram - 0x80000000)
        print(f"RAM base at blob {base:#x} (marker {args.pattern} at "
              f"{args.pattern_ram:#x}, {blob.count(pat_bytes)} occurrences)")
    elif args.words or args.regions:
        # no marker: guess the base so the first 0x10000 words start at blob 0
        print("no marker: assuming blob offset 0 == RAM 0x80000000")

    def word(addr: int) -> int:
        return struct.unpack("<I", blob[base + (addr - 0x80000000):
                                base + (addr - 0x80000000) + 4])[0]
    for addr in args.words:
        print(f"  {addr:#010x} = {word(addr):08x}")
    for spec in args.regions:
        name, ram, ln = spec.split(":")
        ram, ln = int(ram, 0), int(ln, 0)
        seg = blob[base + (ram - 0x80000000): base + (ram - 0x80000000) + ln]
        print(f"  region {name} {ram:#010x}+{ln}: sum {sum(seg) & 0xFFFFFFFF:08x} "
              f"nonzero {sum(1 for b in seg if b)}/{len(seg)}")


if __name__ == "__main__":
    main()
