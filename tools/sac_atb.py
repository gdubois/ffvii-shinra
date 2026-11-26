r"""Build a merged BATTLE.X (Shinra Archaeology Cut battle retranslation + CTB Wait Plus
ATB mod) and insert it into the SAC disc images -> archeology_ctb/.

SAC and the CTB mod BOTH rewrite BATTLE.X. PPFs are retail-absolute offsets and must
never touch repacked images (ffvii docs/re/atb.md); insert is via iso_pack pack overlay.
Merge rule (engine, 342188 B): base = that disc's SAC engine; take CTB-module bytes
wherever CTB differs from retail/R06g below the battle string pool (0x532F4) - that is
all ATB code hunks + timer tables; keep SAC's pool region wholesale (its battle-text
rewrites; CTB rearranged the same pool with retail-era wording, mixing them corrupts text).
QA: boot + scripted first battle before handing over.
`--font`: additionally merge the R06g "Chicago" font (beacause_patch CD*.xdelta set,
repacked in ../ffvii/build/R06g-DiscN.bin) into INIT/WINDOW.BIN -> arecheology_ctb_chicago/.
"""

import glob
import gzip
import hashlib
import os
import re
import shutil
import struct
import sys
import zlib

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "..", "ffvii", "tools")
)
import dmgcap
import iso_pack
import winfont
from psx_iso import listing

POOL = 0x532F4
ENGINE = 342188
OUTDIR = "archeology_ctb"
FONT = "--font" in sys.argv
if FONT:
    OUTDIR = "archeology_ctb_chicago"
if "--out" in sys.argv:
    OUTDIR = sys.argv[sys.argv.index("--out") + 1]
DATDIR = sys.argv[sys.argv.index("--dat") + 1] if "--dat" in sys.argv else None
# BATINI.X damage limit (tools/dmgcap.py): the ARMs DMB half the CTBplus archive omits.
# SymphoniC's PAL Damage Break patch vs a clean PAL BATINI.X = these two immediates.
# DMGCAP=8 builds a causal-test image (every hit then lands at 8).
CAP = int(os.environ.get("DMGCAP", "32000"))
seen_fonts = set()


def read_bytes(path: str) -> bytes:
    """Whole file as bytes."""
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path: str, data: bytes) -> None:
    """Write `data` to `path`."""
    with open(path, "wb") as f:
        f.write(data)


def digest(path: str) -> str:
    """SHA-1 hex of a file's bytes."""
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


ctb = gzip.decompress(read_bytes("work/atb_module/BATTLE.X")[8:])
assert (
    digest("work/atb_module/BATTLE.X")
    == "85fdff594041c4add58d79d96cc3d54ee7781368"  # CTBplus (docs/re/atb.md D13)
)

if not os.path.exists(
    "work/r06g_engine.bin"
):  # retail base, = R06g engine 7d9110625aa4
    rb = "../ffvii/build/R06g-Disc1.bin"
    for p, lba, size, _ in listing(rb):
        if p.endswith("BATTLE/BATTLE.X"):
            with open(rb, "rb") as f:
                module = iso_pack.read_file(f, lba, size)
            write_bytes("work/r06g_engine.bin", gzip.decompress(module[8:]))
            break
retail = read_bytes("work/r06g_engine.bin")
assert hashlib.sha1(retail).hexdigest().startswith("7d9110625aa4")
assert len(ctb) == len(retail) == ENGINE


def gz9(data: bytes) -> bytes:
    """gzip member with the on-disc modules' exact header (XFL=02, mtime 0)."""
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = co.compress(data) + co.flush()
    return (
        b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\x03"
        + raw
        + struct.pack("<II", zlib.crc32(data), len(data))
    )


os.makedirs(OUTDIR, exist_ok=True)
for binpath in sorted(glob.glob("work/sac/*.bin")):
    disc = binpath.split("Disc ")[1][0]
    dats = (
        sorted(glob.glob(os.path.join(DATDIR, f"d{disc}", "*.DAT"))) if DATDIR else []
    )
    tree = f"work/sac_tree_d{disc}"
    if not os.path.exists(os.path.join(tree, "layout.json")):
        print(f"d{disc}: unpacking layout...")
        print(f"d{disc}: {iso_pack.unpack(binpath, tree)} files")
    sac = gzip.decompress(read_bytes(os.path.join(tree, "BATTLE", "BATTLE.X"))[8:])
    print(f"d{disc}: SAC engine sha1 {hashlib.sha1(sac).hexdigest()[:12]}")
    if FONT:
        rb = f"../ffvii/build/R06g-Disc{disc}.bin"
        r06g_window = winfont.read_window(rb)
        sac_window = read_bytes(os.path.join(tree, "INIT", "WINDOW.BIN"))
        win_out, font, metrics = winfont.merge_window(sac_window, r06g_window)
        seen_fonts.add(
            hashlib.sha1(
                winfont.get(winfont.members(r06g_window), winfont.FONT)
            ).hexdigest()
        )
        print(
            f"d{disc}: merged WINDOW.BIN {len(win_out)} B (SAC {len(sac_window)}), "
            f"merged font sha1 {hashlib.sha1(font).hexdigest()[:12]}"
        )

    merged = bytes(
        ctb[i] if i < POOL and ctb[i] != retail[i] else sac[i] for i in range(ENGINE)
    )
    mod_out = struct.pack("<II", ENGINE, 0x741D8) + gz9(merged)
    print(
        f"d{disc}: merged module {len(mod_out)} B, engine sha1 "
        f"{hashlib.sha1(merged).hexdigest()[:12]}"
    )

    overlay = f"work/atb_tree_d{disc}"
    os.makedirs(os.path.join(overlay, "BATTLE"), exist_ok=True)
    shutil.copyfile(
        os.path.join(tree, "layout.json"), os.path.join(overlay, "layout.json")
    )
    write_bytes(os.path.join(overlay, "BATTLE", "BATTLE.X"), mod_out)
    bat_out = dmgcap.patch(read_bytes(os.path.join(tree, "BATTLE", "BATINI.X")), CAP)
    write_bytes(os.path.join(overlay, "BATTLE", "BATINI.X"), bat_out)
    if FONT:
        os.makedirs(os.path.join(overlay, "INIT"), exist_ok=True)
        write_bytes(os.path.join(overlay, "INIT", "WINDOW.BIN"), win_out)
    if dats:
        shutil.rmtree(os.path.join(overlay, "FIELD"), ignore_errors=True)
        os.makedirs(os.path.join(overlay, "FIELD"))
        for d in dats:
            shutil.copyfile(d, os.path.join(overlay, "FIELD", os.path.basename(d)))

    base = os.path.basename(binpath)
    stem = re.sub(r" \(1\)$", "", os.path.splitext(base)[0])
    tag = (
        " + CTB Wait Plus v1.01"
        + (" + Chicago font" if FONT else "")
        + (" + R06g text colors" if DATDIR else "")
        + ("" if CAP == 9999 else f" + damage cap {CAP}")
    )
    stem = re.sub(r"\)(\[Disc \d\])$", tag + r")\1", stem)
    outpath = os.path.join(OUTDIR, stem + os.path.splitext(base)[1])
    changed = iso_pack.pack(binpath, overlay, outpath)
    print(f"d{disc}: pack rewrote {changed} file(s) -> {outpath}")

    # verify against the OUTPUT image's own directory records (pack may relocate)
    mods = {"BATTLE/BATTLE.X": mod_out, "BATTLE/BATINI.X": bat_out}
    found: dict[str, bytes] = {}
    with open(outpath, "rb") as f:
        for p, lba, size, _ in listing(outpath):
            key = p.upper()
            if key in mods and key not in found:
                found[key] = iso_pack.read_file(f, lba, size)
                print(f"d{disc}: {key} now lba={lba} size={size}")
    for key, data in mods.items():
        assert found.get(key) == data, f"d{disc}: {key} verify FAILED"
    print(f"d{disc}: BATTLE.X + BATINI.X verify OK (damage cap {CAP})")
    if FONT:
        mem = winfont.members(winfont.read_window(outpath))
        assert winfont.get(mem, winfont.FONT) == font
        assert winfont.get(mem, winfont.METRICS) == metrics
        assert winfont.get(mem, (0, 0)) == winfont.get(
            winfont.members(sac_window), (0, 0)
        )
        print(f"d{disc}: WINDOW.BIN verify OK (R06g font+metrics, SAC strings)")
    if dats:
        want = {("FIELD/" + os.path.basename(d)).upper(): read_bytes(d) for d in dats}
        seen = set()
        with open(outpath, "rb") as f:
            for p, lba, size, _ in listing(outpath):
                if p.upper() in want:
                    assert iso_pack.read_file(f, lba, size) == want[p.upper()], (
                        f"d{disc}: {p} verify FAILED"
                    )
                    seen.add(p.upper())
        assert seen == set(want), (
            f"d{disc}: no output copy for {sorted(set(want) - seen)}"
        )
        print(f"d{disc}: {len(dats)} fitted FIELD .DAT verify OK")

    cue = binpath[:-4] + ".cue"
    if os.path.exists(cue):
        text = read_bytes(cue).replace(
            os.path.basename(binpath).encode(), (stem + ".bin").encode()
        )
        write_bytes(os.path.join(OUTDIR, stem + ".cue"), text)
if FONT:
    assert len(seen_fonts) == 1, f"R06g font differs across discs: {seen_fonts}"
print("all discs done")
