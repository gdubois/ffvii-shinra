r"""Turn the originals into the build's inputs: retail USA discs + the two published hacks.

Nothing is downloaded here and nothing is redistributed: the archives and the retail discs are
user-supplied (README "Inputs you supply"). Per disc N:

  work/sac/Final Fantasy VII (SAC) (Disc N).bin
      retail .bin + the SAC v1.0.5 xdelta3 patch from
      `sac_patch/Final Fantasy VII (Shinra Archaeology Cut).zip` (romhacking.net hack 9352)
  work/r06g/R06g-DiscN.bin
      retail .bin + `CD{N}.xdelta` from
      `beacause_patch/[R06g] Beacause Canon + Chicago (08-06-2021).7z` (thereunion.live/patch);
      only `INIT/WINDOW.BIN` (the Chicago font) is ever read out of this one

A `.cue` is written next to each output (the retail cue with its FILE line renamed, CRLF kept).
Every input and output is sha256'd into `work/inputs.json`; an existing output is reused only if
its hash matches the recorded one *and* its inputs still hash to what was recorded, so replacing
an archive rebuilds instead of silently reusing a stale image.

usage: python3 -X utf8 tools/prepare_inputs.py [--force]
"""

import json
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "psxkit"))
import py7zr

from psxkit import patches

SAC_ZIP = "sac_patch/Final Fantasy VII (Shinra Archaeology Cut).zip"
R06G_7Z = "beacause_patch/[R06g] Beacause Canon + Chicago (08-06-2021).7z"
RETAIL_DIR = os.environ.get("RETAIL_DIR", "rom")  # your retail USA .bin/.cue set
RETAIL = "Final Fantasy VII (USA) (Disc {})"
SAC_OUT = "work/sac/Final Fantasy VII (SAC) (Disc {})"
R06G_OUT = "work/r06g/R06g-Disc{}"
DELTAS = "work/deltas"
MANIFEST = "work/inputs.json"
XDELTA3 = os.environ.get("XDELTA3") or shutil.which("xdelta3") or "tools/xdelta3"
if not shutil.which(XDELTA3):
    sys.exit(
        "xdelta3 missing: put the binary at tools/xdelta3 or on PATH (github.com/jmacd/xdelta)"
    )


def extract_zip_member(archive: str, member: str, dst: str) -> None:
    """Write one member of a .zip to `dst`."""
    with zipfile.ZipFile(archive) as z, open(dst, "wb") as out:
        out.write(z.read(member))


def extract_7z_member(archive: str, member: str, dst: str) -> None:
    """Write one member of a .7z to `dst` (py7zr can only extract to a directory)."""
    tmp = dst + ".tmp"
    os.makedirs(tmp, exist_ok=True)
    with py7zr.SevenZipFile(archive) as z:
        z.extract(targets=[member], path=tmp)
    os.replace(os.path.join(tmp, member), dst)
    os.rmdir(tmp)


def write_cue(base: str, out: str) -> None:
    """Copy `base`'s .cue with its FILE line pointing at `out` (CRLF untouched)."""
    src = os.path.splitext(base)[0] + ".cue"
    if not os.path.exists(src):
        return
    with open(src, "rb") as f:
        text = f.read().replace(
            os.path.basename(src).encode().replace(b".cue", b".bin"),
            os.path.basename(out).encode(),
        )
    with open(os.path.splitext(out)[0] + ".cue", "wb") as f:
        f.write(text)


def build(delta: str, base: str, out: str, record: dict, force: bool) -> None:
    """Apply `delta` to `base` unless `out` is already recorded as that exact result."""
    sources = [delta, base]
    cached = record.get(out, {})
    current = {p: patches.sha256(p) for p in sources}
    if (
        not force
        and os.path.exists(out)
        and patches.sha256(out) == cached.get("out")
        and current == cached.get("sources")
    ):
        print(f"reuse {out}")
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    patches.xdelta3_apply(delta, base, out, xdelta3=XDELTA3)
    write_cue(base, out)
    record[out] = {"sources": current, "out": patches.sha256(out)}
    print(f"built  {out} ({os.path.getsize(out):,} B)")


def main() -> None:
    force = "--force" in sys.argv
    for archive in (SAC_ZIP, R06G_7Z):
        if not os.path.exists(archive):
            raise SystemExit(f"missing {archive} - see README, 'Inputs you supply'")
    os.makedirs(DELTAS, exist_ok=True)
    record: dict[str, object] = {}
    if os.path.exists(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            record = json.load(f)

    for disc in (1, 2, 3):
        retail = os.path.join(RETAIL_DIR, RETAIL.format(disc) + ".bin")
        if not os.path.exists(retail):
            raise SystemExit(f"missing retail disc - {retail} is required")
        sac_delta = os.path.join(DELTAS, f"sac_d{disc}.xdelta")
        r06g_delta = os.path.join(DELTAS, f"r06g_d{disc}.xdelta")
        extract_zip_member(
            SAC_ZIP, f"Final Fantasy VII (SAC) (Disc {disc}).xdelta", sac_delta
        )
        extract_7z_member(R06G_7Z, f"CD{disc}.xdelta", r06g_delta)
        build(sac_delta, retail, SAC_OUT.format(disc) + ".bin", record, force)
        build(r06g_delta, retail, R06G_OUT.format(disc) + ".bin", record, force)

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=1, sort_keys=True)
    print(f"{MANIFEST}: {len(record)} images recorded")


if __name__ == "__main__":
    main()
