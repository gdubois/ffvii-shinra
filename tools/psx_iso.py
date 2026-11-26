"""PSX MODE2/2352 .bin: ISO9660 listing and raw-sector helpers.

Sector layout: 24 sync/header + 2048 data + 8 EDC/P + 32 EDCC + 392 ECC = 2352.
FF7 (USA) discs are Mode 2 Form 1.
usage: python -X utf8 tools/psx_iso.py list "Final Fantasy VII (USA) (Disc 1).bin"
"""

import struct
import sys
from typing import BinaryIO

SEC = 2352
DATA_OFF = 24


def sector(f: BinaryIO, lba: int, size: int = 2048) -> bytes:
    """Raw bytes of sector `lba` (default: the 2048-byte data field)."""
    f.seek(lba * SEC + DATA_OFF)
    return f.read(size)


def extent(f: BinaryIO, lba: int, nbytes: int) -> bytes:
    """Up to `nbytes` raw bytes from the data field of sector `lba`."""
    f.seek(lba * SEC + DATA_OFF)
    return f.read(nbytes)


def read_extent(f: BinaryIO, lba: int, nbytes: int) -> bytes:
    """Contiguous bytes from interleaved MODE2 sectors (multi-sector data
    is NOT contiguous in the raw .bin). `f` is the open .bin handle; returns
    short if EOF is hit before `nbytes`."""
    out = b""
    while len(out) < nbytes:
        f.seek((lba + len(out) // 2048) * SEC + DATA_OFF)
        chunk = f.read(min(2048, nbytes - len(out)))
        if not chunk:
            break
        out += chunk
    return out


def listing(path: str) -> list[tuple[str, int, int, int]]:
    """-> list of (path, lba, size, recoff); recoff = byte offset of the dir
    record, so pack can update extents/sizes in place. Dirs have size 0.
    Raises SystemExit if `path` has no ISO9660 PVD at LBA 16."""
    out: list[tuple[str, int, int, int]] = []  # (path, lba, size, recoff)
    with open(path, "rb") as f:
        if sector(f, 16, 8)[:7] != b"\x01CD001\x01":
            raise SystemExit(f"{path}: no ISO9660 PVD at LBA16")
        pvd = sector(f, 16, 2048)
        dr = pvd[156:190]  # root directory record
        root, rsize = struct.unpack("<II", dr[2:6] + dr[10:14])

        def walk(lba: int, size: int, prefix: str) -> None:
            data = read_extent(f, lba, ((size + 2047) // 2048 + 1) * 2048)
            pos = 0
            while pos < size:
                if pos >= len(data):
                    break  # extent read hit EOF: directory claims more than exists
                ln = data[pos]
                if ln == 0:
                    nxt = (pos // 2048 + 1) * 2048
                    if nxt >= size or not 33 <= data[nxt] <= 250:
                        break  # end padding: directory entries stop here
                    pos = nxt
                    continue
                flags, namelen = data[pos + 25], data[pos + 32]
                if ln < 33 or not 1 <= namelen <= 32 or pos + 33 + namelen > len(data):
                    break
                raw = data[pos + 33 : pos + 33 + namelen]
                if raw in (b"\x00", b"\x01"):
                    pos += ln
                    continue
                if any(c < 0x20 or c > 0x7E for c in raw):
                    break  # junk past the end of the entry list
                name = raw.decode("latin1")
                if not (flags & 2):
                    name = name.split(";")[0]
                flba, fsize = struct.unpack(
                    "<II", data[pos + 2 : pos + 6] + data[pos + 10 : pos + 14]
                )
                p = f"{prefix}/{name}" if prefix else name
                if flags & 2:
                    out.append((p + "/", flba, 0, 0))
                    walk(flba, fsize, p)
                else:
                    out.append(
                        (
                            p,
                            flba,
                            fsize,
                            (lba + pos // 2048) * SEC + DATA_OFF + pos % 2048,
                        )
                    )
                pos += ln

        walk(root, max(rsize, 2048), "")
    return out


def scan(path: str) -> dict[tuple[str, int, int], int]:
    """Every ISO dir record found anywhere on the disc (FF7 scatters them).
    -> {(name, lba, size): byte offset of the record}."""
    import re

    with open(path, "rb") as f:
        data = f.read()
    out: dict[tuple[str, int, int], int] = {}
    for m in re.finditer(rb"[A-Z0-9._]{2,29};1", data):
        nl = m.end() - m.start()
        pos = m.start() - 33
        if pos < 0 or data[pos + 32] != nl or data[pos + 1] != 0:
            continue
        ln = data[pos]
        if not 33 + nl <= ln <= 250:
            continue
        le_e = struct.unpack("<I", data[pos + 2 : pos + 6])[0]
        be_e = struct.unpack(">I", data[pos + 6 : pos + 10])[0]
        le_s = struct.unpack("<I", data[pos + 10 : pos + 14])[0]
        be_s = struct.unpack(">I", data[pos + 14 : pos + 18])[0]
        if le_e != be_e or le_s != be_s:
            continue
        name = data[m.start() : m.start() + nl - 2].decode("latin1")
        flba, fsize = le_e, le_s
        key = (name, flba, fsize)
        if key not in out and not (data[pos + 25] & 2):
            out[key] = pos
    return out


if __name__ == "__main__":
    if sys.argv[1] == "scan":
        for (name, flba, fsize), off in sorted(scan(sys.argv[2]).items()):
            print(f"{flba * SEC:>12} {fsize:>10} {name}  rec@{off}")
    else:
        for p, lba, size, recoff in listing(sys.argv[1]):
            print(f"{lba * SEC:>12} {size:>10} {p}")
