"""Regenerate gitignored RE inputs from a patched disc image (build/R06g-DiscN.bin).

  data/WINDOW.BIN      - INIT/WINDOW.BIN as stored (px-fit metrics; ff7tools parses it)
  data/SCEAP-R06G.LZS  - STARTUP/SCEAP.LZS trimmed to its u32 stream length
                         (dir-record size over-reads padding - quirk ruling)

Usage: python3 tools/extract_data.py build/R06g-Disc1.bin
Source chain: retail disc + Reunion CD<N>.xdelta (sha1-pinned in docs/status.md);
the blobs themselves never go in git (copyright)."""

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from iso_pack import read_file
from psx_iso import listing

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def read_in_image(binpath: str, want: str) -> bytes:
    for p, lba, size, _ in listing(binpath):
        if p.upper() == want.upper():
            with open(binpath, "rb") as f:
                return read_file(f, lba, size)
    raise SystemExit(f"{want} not found in {binpath}")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: extract_data.py build/R06g-DiscN.bin")
    img = sys.argv[1]
    window = read_in_image(img, "INIT/WINDOW.BIN")
    sceap = read_in_image(img, "STARTUP/SCEAP.LZS")
    n = struct.unpack_from("<I", sceap)[0]  # u32 stream length + 4-byte header
    for name, blob in (("WINDOW.BIN", window), ("SCEAP-R06G.LZS", sceap[: 4 + n])):
        p = os.path.join(OUT, name)
        with open(p, "wb") as w:
            w.write(blob)
        print(p, len(blob))
    return 0


if __name__ == "__main__":
    sys.exit(main())
