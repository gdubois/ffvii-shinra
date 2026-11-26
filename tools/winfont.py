r"""INIT/WINDOW.BIN = FF7 PSX window/font archive: (0,0) window strings, (0,1) font
texture (32 B header + 256 cells of 128 B = 16x16 px, 4bpp), (1,0) per-char metrics.

The R06g PSX patch (beacause_patch/ "[R06g] Beacause Canon + Chicago") redraws the font
texture (Chicago, 123 of 256 cells) and its metrics (183 bytes); SAC keeps the stock
glyphs (only the ff7tools -f fixes: 11 cells, 19 metric bytes). Merge = R06g font +
metrics, except any glyph SAC draws and R06g leaves blank (code 0x27, SAC's raised dot)
- that cell and its metric byte stay SAC's, otherwise the glyph vanishes.

Dump the mod's font out of a patched disc: python3 tools/winfont.py dump <image.bin> <dir>
"""

import gzip
import struct

CELL, HDR = 128, 32
FONT, METRICS = (0, 1), (1, 0)


def members(blob: bytes) -> list:
    """-> [[dirID, index, rawdata], ...]"""
    out: list = []
    off, idx = 0, 0
    prev: int | None = None
    while off + 6 <= len(blob):
        cmpsize, _, dirid = struct.unpack_from("<HHH", blob, off)
        if dirid != prev:
            idx, prev = 0, dirid
        out.append([dirid, idx, gzip.decompress(blob[off + 6 : off + 6 + cmpsize])])
        off += 6 + cmpsize
        idx += 1
    return out


def emit(mem: list) -> bytes:
    out = b""
    for dirid, idx, data in mem:
        cmp_ = gzip.compress(data, 9)
        out += struct.pack("<HHH", len(cmp_), len(data), dirid) + cmp_
    return out


def get(mem: list, key: tuple) -> bytes:
    return next(d for s, i, d in mem if (s, i) == key)


def read_window(binpath: str) -> bytes:
    """INIT/WINDOW.BIN out of a disc image; rejects candidates that do not parse as the
    3-member font archive (a stray dir record can name the same file at a wrong extent)."""
    import iso_pack
    from psx_iso import listing

    with open(binpath, "rb") as f:
        for p, lba, size, _ in listing(binpath):
            if not p.upper().endswith("INIT/WINDOW.BIN"):
                continue
            blob = iso_pack.read_file(f, lba, size)
            keys = {(s, i) for s, i, _ in members(blob)}
            if FONT in keys and METRICS in keys:
                return blob
    raise SystemExit(f"INIT/WINDOW.BIN not found in {binpath}")


def merge_window(sac_blob: bytes, r06g_blob: bytes) -> tuple:
    """-> (merged WINDOW.BIN, merged font, merged metrics)"""
    ms, mr = members(sac_blob), members(r06g_blob)
    font, metrics = bytearray(get(mr, FONT)), bytearray(get(mr, METRICS))
    sac_font, sac_metrics = get(ms, FONT), get(ms, METRICS)
    assert len(font) == len(sac_font) == HDR + 256 * CELL
    for c in range(256):
        a, b = HDR + c * CELL, HDR + (c + 1) * CELL
        if not any(font[a:b]) and any(sac_font[a:b]):
            font[a:b] = sac_font[a:b]
            metrics[c] = sac_metrics[c]
    replace = {FONT: bytes(font), METRICS: bytes(metrics)}
    merged = emit([[s, i, replace.get((s, i), d)] for s, i, d in ms])
    return merged, bytes(font), bytes(metrics)


if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(
        0, os.path.join(os.path.dirname(__file__), "..", "..", "ffvii", "tools")
    )
    img, outdir = [a for a in sys.argv[1:] if a != "dump"]
    mem = members(read_window(img))
    os.makedirs(outdir, exist_ok=True)
    for key, name in ((FONT, "font_16x16_4bpp"), (METRICS, "metrics")):
        data = get(mem, key)
        path = os.path.join(outdir, f"r06g_chicago_{name}.bin")
        with open(path, "wb") as f:
            f.write(data)
        print(
            path, len(data), "sha1", __import__("hashlib").sha1(data).hexdigest()[:12]
        )
