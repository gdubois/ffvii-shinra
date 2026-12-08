r"""Build a merged BATTLE.X (Shinra Archaeology Cut battle retranslation + CTB Wait Plus
ATB mod) and insert it into the SAC disc images -> archeology_ctb/.

SAC and the CTB mod BOTH rewrite BATTLE.X. PPFs are retail-absolute offsets and must
never touch repacked images (ffvii docs/re/atb.md); insert is via psxkit.iso pack overlay.
Merge rule (engine, 342188 B): base = that disc's SAC engine; take CTB-module bytes
wherever CTB differs from retail/R06g below the battle string pool (0x532F4) - that is
all ATB code hunks + timer tables; keep SAC's pool region wholesale (its battle-text
rewrites; CTB rearranged the same pool with retail-era wording, mixing them corrupts text).
QA: boot + scripted first battle before handing over.
`--font`: additionally merge the R06g "Chicago" font, read out of work/r06g/R06g-DiscN.bin
(built by tools/prepare_inputs.py), into INIT/WINDOW.BIN.
"""

import glob
import gzip
import hashlib
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "psxkit"))
import dmgcap
import winfont

from psxkit import codecs, iso

POOL = 0x532F4
ENGINE = 342188
OUTDIR = "archeology_ctb"
FONT = "--font" in sys.argv
if FONT:
    OUTDIR = "archeology_ctb_chicago"
if "--out" in sys.argv:
    OUTDIR = sys.argv[sys.argv.index("--out") + 1]
DATDIR = sys.argv[sys.argv.index("--dat") + 1] if "--dat" in sys.argv else None
MEMBERDIR = (
    sys.argv[sys.argv.index("--members") + 1] if "--members" in sys.argv else None
)
# BATINI.X damage limit (tools/dmgcap.py): the ARMs DMB half the CTBplus archive omits.
# SymphoniC's PAL Damage Break patch vs a clean PAL BATINI.X = these two immediates.
# DMGCAP=8 builds a causal-test image (every hit then lands at 8).
CAP = int(os.environ.get("DMGCAP", "32000"))
SACDIR = os.environ.get("SACDIR", "work/sac")  # which SAC base images to build on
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


def collect_members(srcdir: str, overlay: str) -> dict[str, bytes]:
    """Mirror an ISO-tree subtree of replacement members into a pack overlay.

    Every file under `srcdir` is written to the same relative path under
    `overlay`, creating directories and overwriting whatever already sits there
    (last writer wins), so `--members DIR/INIT/KERNEL.BIN` stages the member
    `iso.pack` replaces at INIT/KERNEL.BIN.

    Skipped: `layout.json` at any depth (the packer's layout is staged from the
    base image), and any file directly at the top level of `srcdir` -- a stray
    note there names no disc member, whose path always has a directory.

    Returns {member path in the disc tree, upper-cased with "/" separators:
    bytes}, e.g. {"INIT/KERNEL.BIN": b"..."} -- the keys the post-pack
    verification loop looks up in the output image's directory records.
    """
    mods: dict[str, bytes] = {}
    for root, _, names in os.walk(srcdir):
        rel = os.path.relpath(root, srcdir)
        if rel == os.curdir:
            continue
        relpath = "/".join(rel.split(os.sep))
        for name in names:
            if name == "layout.json":
                continue
            src = os.path.join(root, name)
            dst = os.path.join(overlay, rel, name)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            data = read_bytes(src)
            write_bytes(dst, data)
            mods[f"{relpath}/{name}".upper()] = data
    return mods


if __name__ == "__main__":
    ctb = gzip.decompress(read_bytes("work/atb_module/BATTLE.X")[8:])
    assert (
        digest("work/atb_module/BATTLE.X")
        == "85fdff594041c4add58d79d96cc3d54ee7781368"  # CTBplus (docs/re/atb.md D13)
    )

    # RoSoDude's "Alternative Wait" pause gate (atb_alternate.asm, "New code (ATB Global
    # Pause)"): in Wait mode time stops on ANY open command menu (the add-on's docs: "not
    # just submenus"). The CTBplus module carries it at offset 0x3868 and the merge below
    # keeps the module's bytes wherever module and retail differ, so it reaches the image;
    # pin it so a future merge change that drops the gate fails the build instead of
    # silently shipping the submenu-only table.
    ALT_GATE = bytes.fromhex(
        "0F80033C AA7D6394 02000234 0E006214 00000000 0F80033C 96386384 00000000"
        " 09006004 21800000 1580023C 8E244294 07006334 04004310 00000000 00000000"
        " 00000000 01001034 A092020C 00000000 25800202 1080033C D0836394 0F80023C"
        " E439428C 03006330 2B180300 01004228 02004014 25800302 01001034 21100002"
        " 1400BF8F 1000B08F 1800BD27 0800E003 00000000".replace(" ", "")
    )

    # retail base = R06g engine 7d9110625aa4
    if not os.path.exists("work/r06g_engine.bin"):
        rb = "work/r06g/R06g-Disc1.bin"
        for p, lba, size, _ in iso.listing(rb):
            if p.endswith("BATTLE/BATTLE.X"):
                with open(rb, "rb") as f:
                    module = iso.read_file(f, lba, size)
                write_bytes("work/r06g_engine.bin", codecs.gunzip_member(module[8:]))
                break
    retail = read_bytes("work/r06g_engine.bin")
    assert hashlib.sha1(retail).hexdigest().startswith("7d9110625aa4")
    assert len(ctb) == len(retail) == ENGINE

    os.makedirs(OUTDIR, exist_ok=True)
    # the input dir has been caught with stray tmp copies before: only "*Disc *" is a disc
    for binpath in sorted(glob.glob(os.path.join(SACDIR, "*Disc *.bin"))):
        disc = binpath.split("Disc ")[1][0]
        dats = (
            sorted(glob.glob(os.path.join(DATDIR, f"d{disc}", "*.DAT")))
            if DATDIR
            else []
        )
        tree = f"work/{os.path.basename(SACDIR)}_tree_d{disc}"
        if not os.path.exists(os.path.join(tree, "layout.json")):
            print(f"d{disc}: unpacking layout...")
            print(f"d{disc}: {iso.unpack(binpath, tree)} files")
        sac = gzip.decompress(read_bytes(os.path.join(tree, "BATTLE", "BATTLE.X"))[8:])
        print(f"d{disc}: SAC engine sha1 {hashlib.sha1(sac).hexdigest()[:12]}")
        if FONT:
            rb = f"work/r06g/R06g-Disc{disc}.bin"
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
            ctb[i] if i < POOL and ctb[i] != retail[i] else sac[i]
            for i in range(ENGINE)
        )
        assert (
            merged[0x3868 : 0x3868 + len(ALT_GATE)] == ALT_GATE
        ), f"d{disc}: the add-on pause gate did not survive the merge"
        mod_out = codecs.write_container(merged, 0x741D8, level=9)
        print(
            f"d{disc}: merged module {len(mod_out)} B, engine sha1 "
            f"{hashlib.sha1(merged).hexdigest()[:12]}"
        )

        overlay = f"work/{os.path.basename(SACDIR)}_atb_tree_d{disc}"
        os.makedirs(os.path.join(overlay, "BATTLE"), exist_ok=True)
        shutil.copyfile(
            os.path.join(tree, "layout.json"), os.path.join(overlay, "layout.json")
        )
        write_bytes(os.path.join(overlay, "BATTLE", "BATTLE.X"), mod_out)
        bat_out = dmgcap.patch(
            read_bytes(os.path.join(tree, "BATTLE", "BATINI.X")), CAP
        )
        write_bytes(os.path.join(overlay, "BATTLE", "BATINI.X"), bat_out)
        if FONT:
            os.makedirs(os.path.join(overlay, "INIT"), exist_ok=True)
            write_bytes(os.path.join(overlay, "INIT", "WINDOW.BIN"), win_out)
        if dats:
            shutil.rmtree(os.path.join(overlay, "FIELD"), ignore_errors=True)
            os.makedirs(os.path.join(overlay, "FIELD"))
            for d in dats:
                shutil.copyfile(d, os.path.join(overlay, "FIELD", os.path.basename(d)))
        members = collect_members(MEMBERDIR, overlay) if MEMBERDIR else {}
        for key in sorted(members):
            print(f"d{disc}: + {key}")

        # release name is fixed and self-describing, independent of how the base image is named
        stem = (
            "Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01"
            + (" + Chicago font" if FONT else "")
            + (" + R06g text colors" if DATDIR else "")
            + (" + R07 kernel wording" if MEMBERDIR else "")
            + ("" if CAP == 9999 else f" + damage cap {CAP}")
            + f")[Disc {disc}]"
        )
        outpath = os.path.join(OUTDIR, stem + ".bin")
        changed = iso.pack(binpath, overlay, outpath)
        print(f"d{disc}: pack rewrote {changed} file(s) -> {outpath}")

        # verify against the OUTPUT image's own directory records (pack may relocate)
        mods = {"BATTLE/BATTLE.X": mod_out, "BATTLE/BATINI.X": bat_out, **members}
        found: dict[str, bytes] = {}
        with open(outpath, "rb") as f:
            for p, lba, size, _ in iso.listing(outpath):
                key = p.upper()
                if key in mods and key not in found:
                    found[key] = iso.read_file(f, lba, size)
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
            want = {
                ("FIELD/" + os.path.basename(d)).upper(): read_bytes(d) for d in dats
            }
            seen = set()
            with open(outpath, "rb") as f:
                for p, lba, size, _ in iso.listing(outpath):
                    if p.upper() in want:
                        assert iso.read_file(f, lba, size) == want[p.upper()], (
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
