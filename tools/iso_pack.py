"""Unpack a FF7 PSX .bin to a directory, and pack directory changes back.

unpack: layout.json maps path -> [lba, size, next_lba, recoff] (recoff = byte
offset of the ISO dir record). Files scattered outside the root tree are
nested under their closest sibling directory.

pack: changed files are written in place; files that outgrew their slot extend
into the gap before the next file (the dir record size is patched); files with
no gap room are relocated to free space past the last file (extent patched).
FF7 opens game files by name, except startup/movies, which resolve by absolute
LBA via MINT/MOVIE_ID.BIN - files pinned there are never relocated (error).

usage:
  python3 tools/iso_pack.py unpack in.bin out_dir
  python3 tools/iso_pack.py pack  in.bin changed_dir out.bin
"""

import json
import os
import struct
import sys
from typing import BinaryIO

sys.path.insert(0, os.path.dirname(__file__))
from psx_iso import DATA_OFF, SEC, listing, scan


def _edc_table() -> list[int]:
    """CRC table for the CD-ROM EDC polynomial (reflected 0x8001801B)."""
    t = []
    for i in range(256):
        edc = i
        for _ in range(8):
            edc = (edc >> 1) ^ (0xD8018001 if edc & 1 else 0)
        t.append(edc)
    return t


_EDC = _edc_table()
_ECC_F = [(i << 1) ^ (0x11D if i & 0x80 else 0) for i in range(256)]
_ECC_B = [0] * 256
for _i, _j in enumerate(_ECC_F):
    _ECC_B[_i ^ _j] = _i


def _ecc_block(
    src: bytearray, major_count: int, minor_count: int, major_mult: int, minor_inc: int
) -> bytearray:
    """ecmtools Reed-Solomon block with a zeroed 4-byte address prefix."""
    length = major_count * minor_count
    out = bytearray(major_count * 2)
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = b = 0
        for _ in range(minor_count):
            temp = src[index - 4] if index >= 4 else 0
            index += minor_inc
            if index >= length:
                index -= length
            a ^= temp
            b ^= temp
            a = _ECC_F[a]
        a = _ECC_B[_ECC_F[a] ^ b]
        out[major] = a
        out[major + major_count] = a ^ b
    return out


def fixup_sector(sector: bytearray) -> None:
    """Recompute EDC + ECC of one MODE2 Form1 sector in place.
    Geometry verified byte-for-byte against retail FF7 sectors (mkpsxiso
    M2F1: EDC over sector[16:2072] @2072; P=172B @2076, Q=104B @2248; address
    bytes excluded from ECC like the original masters).
    Form2-flagged sectors (subheader flag byte18 bit 0x40) are XA/full-payload:
    their "EDC/ECC" region carries live movie/audio bytes - never touch them
    (a full-disc pass on these is what made FF7 opening-FMV audio click)."""
    if sector[18] & 0x40:
        return
    edc = 0
    for byte in sector[16:2072]:
        edc = (edc >> 8) ^ _EDC[(edc ^ byte) & 0xFF]
    sector[2072:2076] = struct.pack("<I", edc)
    p = _ecc_block(sector[16:], 86, 24, 2, 86)
    sector[2076:2248] = p
    # Q's code words sample the P block, so P must be in place first.
    q = _ecc_block(sector[16:], 52, 43, 86, 88)
    sector[2248:2352] = q


def read_file(f: BinaryIO, lba: int, size: int) -> bytes:
    """Concatenate `size` bytes from interleaved MODE2 sectors starting at
    `lba`. Raises EOFError if the handle ends before `size` bytes are read."""
    chunks = []
    n = 0
    while n < size:
        f.seek((lba + n // 2048) * SEC + DATA_OFF)
        chunk = f.read(min(2048, size - n))
        if not chunk:
            raise EOFError(f"EOF reading lba {lba} size {size}")
        chunks.append(chunk)
        n += len(chunk)
    return b"".join(chunks)


def write_file(f: BinaryIO, lba: int, data: bytes) -> None:
    """Write `data` over MODE2 sectors from `lba`, zero-padding the last, and
    recompute each touched sector's EDC/ECC (the retail masters carry valid
    codes; upstream patches left stale ones, which breaks strict loaders)."""
    for i in range(0, len(data), 2048):
        off = (lba + i // 2048) * SEC
        f.seek(off)
        sector = bytearray(f.read(SEC).ljust(SEC, b"\x00"))
        sector[DATA_OFF : DATA_OFF + 2048] = data[i : i + 2048].ljust(2048, b"\x00")
        fixup_sector(sector)
        f.seek(off)
        f.write(sector)


def unpack(binpath: str, outdir: str) -> int:
    """Extract every disc file under `outdir` and write layout.json; -> count.
    Propagates SystemExit (no PVD) and EOFError (truncated extents)."""
    entries = [(p, lb, s, r) for p, lb, s, r in listing(binpath) if not p.endswith("/")]
    seen = {p.split("/")[-1].upper() for p, _, _, _ in entries}
    for (name, lba, size), recoff in scan(binpath).items():
        end = lba + (size + 2047) // 2048
        if any(
            lba < b and end > a
            for a, b in [(lb, lb + (s + 2047) // 2048) for _, lb, s, _ in entries]
        ):
            continue  # record found inside file data, not a distinct file
        # scattered records outside the root tree (WORLD.BIN)
        if name.upper() not in seen:
            # nest under the dir of the closest sibling (WM8.TXZ -> WORLD/)
            pre, d = max(
                (
                    (
                        os.path.commonprefix([name, r[0].split("/")[-1]]),
                        r[0].rsplit("/", 1)[0],
                    )
                    for r in entries
                    if "/" in r[0]
                ),
                key=lambda t: len(t[0]),
                default=("", ""),
            )
            if len(pre) >= 2:
                name = d + "/" + name
            entries.append((name, lba, size, recoff))
    entries.sort(key=lambda e: e[1])
    with open(binpath, "rb") as f:
        for p, lba, size, _ in entries:
            dest = os.path.join(outdir, p)
            os.makedirs(os.path.dirname(dest) or outdir, exist_ok=True)
            with open(dest, "wb") as w:
                w.write(read_file(f, lba, size))
    slots: dict[str, tuple[int, int, int | None, int]] = {}
    for i, (p, lba, size, recoff) in enumerate(entries):
        nxt = entries[i + 1][1] if i + 1 < len(entries) else None
        slots[p] = (lba, size, nxt, recoff)
    with open(os.path.join(outdir, "layout.json"), "w") as jf:
        json.dump(slots, jf)
    return len(entries)


def _fixup_span(f: BinaryIO, off: int, size: int) -> None:
    """Recompute EDC/ECC of every 2352-byte sector touched by an in-place write
    (dir-record fields live inside EDC/ECC-covered payload like file data)."""
    for s in range(off // SEC, (off + size - 1) // SEC + 1):
        start = s * SEC
        f.seek(start)
        sector = bytearray(f.read(SEC))
        fixup_sector(sector)
        f.seek(start)
        f.write(sector)


def pack(binpath: str, srcdir: str, outpath: str) -> int:
    """Copy `binpath` to `outpath`, rewrite files changed under `srcdir` into
    their gap or (if full) free space past the last file; -> rewritten count."""
    import shutil

    shutil.copyfile(binpath, outpath)
    with open(os.path.join(srcdir, "layout.json")) as jf:
        slots = json.load(jf)
    order = sorted(slots.items(), key=lambda kv: kv[1][0])
    cursor = max(lb + (s + 2047) // 2048 for _, (lb, s, *_) in order) + 1
    changed = moved = 0
    movie_lbas = set()
    mp = os.path.join(srcdir, "MINT", "MOVIE_ID.BIN")
    if os.path.exists(mp):  # movies pin absolute LBAs (docs/re/psx-layout.md)
        with open(mp, "rb") as g:
            mv = g.read()
        movie_lbas = {struct.unpack_from("<I", mv, i)[0] for i in range(0, len(mv), 20)}
    maxend = 0
    with open(outpath, "r+b") as f:
        for p, (lba, size, nxt, recoff) in order:
            src = os.path.join(srcdir, p)
            if not os.path.exists(src):
                continue
            with open(src, "rb") as g:
                data = g.read()
            if data == read_file(f, lba, size):
                continue
            nsec = (len(data) + 2047) // 2048
            # last file (nxt None) capped by cursor: growing it past the
            # original max end would overwrite files relocated there
            if nsec > (nxt if nxt is not None else cursor) - lba:  # no room: relocate
                if lba in movie_lbas:
                    raise ValueError(
                        f"{p}: MOVIE_ID.BIN pins LBA {lba}; cannot relocate"
                    )
                lba, cursor = cursor, cursor + nsec
                moved += 1
                f.seek(recoff + 2)
                f.write(struct.pack("<I", lba))
                f.seek(recoff + 6)
                f.write(struct.pack(">I", lba))
                _fixup_span(f, recoff + 2, 8)
            write_file(f, lba, data)
            if len(data) != size:
                f.seek(recoff + 10)
                f.write(struct.pack("<I", len(data)))
                f.seek(recoff + 14)
                f.write(struct.pack(">I", len(data)))
                _fixup_span(f, recoff + 10, 8)
            maxend = max(maxend, lba + nsec)
            changed += 1
    orig = os.path.getsize(binpath)
    with open(outpath, "r+b") as f:
        f.truncate(max(orig, maxend * SEC))
        if maxend * SEC > orig:  # image grew: keep the PVD volume size honest
            f.seek(16 * 2352 + 24 + 80)
            f.write(struct.pack("<I", maxend))
            f.seek(16 * 2352 + 24 + 84)
            f.write(struct.pack(">I", maxend))
            _fixup_span(f, 16 * 2352 + 24 + 80, 8)
    return changed


def edc(binpath: str) -> tuple[int, int]:
    """Recompute EDC/ECC of every Form1 sector in a MODE2/2352 bin, in place.
    Form2/XA sectors are skipped (live payload at 2072+); stale Form1 codes
    match the R06g/upstream state and strict cores read them fine (user-verified
    on DuckStation), so a full-disc fix is unnecessary - only pack's own writes
    need fixing."""
    fixed = total = 0
    with open(binpath, "r+b") as f:
        for s in range(os.path.getsize(binpath) // SEC):
            start = s * SEC
            f.seek(start)
            sector = bytearray(f.read(SEC))
            if len(sector) != SEC:
                break
            total += 1
            ref = bytearray(sector)
            fixup_sector(ref)
            if sector[2072:2352] != ref[2072:2352]:
                f.seek(start)
                f.write(ref)
                fixed += 1
    return fixed, total


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "unpack":
        print(unpack(sys.argv[2], sys.argv[3]), "files ->", sys.argv[3])
    elif cmd == "edc":
        fixed, total = edc(sys.argv[2])
        print(f"{sys.argv[2]}: {fixed}/{total} sectors fixed")
    else:
        print(pack(sys.argv[2], sys.argv[3], sys.argv[4]), "files rewritten")
