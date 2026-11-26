r"""Clean retail FF7 discs + CTB Wait Plus only (no retranslation, no font).

The mod's CTBplus module (`work/atb_module/BATTLE.X`, sha1 85fdff594041) is built on the
retail engine, so on retail images it goes in as-is - no merge. It is inserted as a FILE
(iso_pack pack overlay), never as a PPF: PPFs are retail-absolute byte offsets and cannot
be replayed on repacked images (ffvii docs/re/atb.md).

usage: python3 -X utf8 tools/retail_ctb.py
"""

import glob
import hashlib
import json
import os
import re
import shutil
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "..", "ffvii", "tools")
)
import iso_pack
from psx_iso import listing

MOD = "work/atb_module/BATTLE.X"
OUT = "ctb_plus_only"


def digest(path: str) -> str:
    """SHA-1 hex of a file's bytes."""
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def read_bytes(path: str) -> bytes:
    """Whole file as bytes."""
    with open(path, "rb") as f:
        return f.read()


assert (
    digest(MOD)
    == "85fdff594041c4add58d79d96cc3d54ee7781368"  # CTBplus (docs/re/atb.md)
)


def layout(binpath: str, path: str) -> int:
    """layout.json for `pack` without extracting the disc (same entry logic as unpack)."""
    entries = [(p, lb, s, r) for p, lb, s, r in listing(binpath) if not p.endswith("/")]
    seen = {p.split("/")[-1].upper() for p, _, _, _ in entries}
    for (name, lba, size), recoff in iso_pack.scan(binpath).items():
        end = lba + (size + 2047) // 2048
        if any(
            lba < b and end > a
            for a, b in [(lb, lb + (s + 2047) // 2048) for _, lb, s, _ in entries]
        ):
            continue  # record found inside file data, not a distinct file
        if (
            name.upper() not in seen
        ):  # scattered records outside the root tree (WORLD.BIN)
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
    slots = {
        p: (lba, size, entries[i + 1][1] if i + 1 < len(entries) else None, recoff)
        for i, (p, lba, size, recoff) in enumerate(entries)
    }
    with open(path, "w") as f:
        json.dump(slots, f)
    return len(entries)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for binpath in sorted(glob.glob("../ffvii/rom/*.bin")):
        found = re.search(r"Disc (\d)", binpath)
        assert found, f"{binpath}: no disc number in name"
        disc = found.group(1)
        overlay = f"work/ctb_retail_d{disc}"
        shutil.rmtree(overlay, ignore_errors=True)
        os.makedirs(os.path.join(overlay, "BATTLE"))
        print(
            f"d{disc}: layout {layout(binpath, os.path.join(overlay, 'layout.json'))} files"
        )
        shutil.copyfile(MOD, os.path.join(overlay, "BATTLE", "BATTLE.X"))
        stem = os.path.splitext(os.path.basename(binpath))[0] + " + CTB Wait Plus v1.01"
        outpath = os.path.join(OUT, stem + ".bin")
        changed = iso_pack.pack(binpath, overlay, outpath)
        print(f"d{disc}: pack rewrote {changed} file(s) -> {outpath}")
        mod = read_bytes(MOD)
        got = None
        for p, lba, size, _ in listing(outpath):
            if p.endswith("BATTLE/BATTLE.X"):
                with open(outpath, "rb") as f:
                    got = iso_pack.read_file(f, lba, size)
                print(f"d{disc}: BATTLE.X now lba={lba} size={size}")
                break
        assert got == mod, f"d{disc}: BATTLE.X verify FAILED"
        print(
            f"d{disc}: BATTLE.X verify OK (CTBplus module, retail engine, unmodified)"
        )
        cue = binpath[:-4] + ".cue"
        if os.path.exists(cue):
            text = read_bytes(cue).replace(
                os.path.basename(binpath).encode(), (stem + ".bin").encode()
            )
            with open(os.path.join(OUT, stem + ".cue"), "wb") as dst:
                dst.write(text)
    print("retail + CTBplus done")
