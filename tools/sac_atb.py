r"""Build the CTB Wait-fixed BATTLE.X (Shinra Archaeology Cut battle retranslation + the
one-word Wait menu-hold fix) and insert it into the SAC disc images -> archeology_ctb/.

SAC rewrites BATTLE.X. PPFs are retail-absolute offsets and must never touch repacked
images (ffvii docs/re/atb.md); insert is via psxkit.iso pack overlay.
Engine change (342188 B): that disc's SAC engine plus the four tools/atb_port.py edits.
The headline: SAC's native Wait-mode jump table (0x1B0) sends the main command menu (id 1)
to the no-pause stub;
entry 1 points at the pause stub 0x800a38ac instead, so Wait mode freezes the battle
clock on any open menu, the way submenus already do (docs/history.md, v1.5.0 section:
gateforce control + menu-hold verification). The CTBplus module is deliberately NOT grafted:
it black-stalls at the first battle load on SAC's battle assets and never loaded in
the shipped images, so players saw SAC native behaviour (history 2026-12-08).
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
import atb_port
import cfgwait
import dmgcap
import ffwd_amp
import ffwd_skip
import winfont

from psxkit import cave, codecs, iso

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
FFWD_AMP = "--ffwd-amp" in sys.argv
FFWD_AMP_COUNT = FFWD_AMP and "--ffwd-amp-count" in sys.argv
FFWD_SKIP = "--ffwd-skip" in sys.argv
FFWD_AMP_ST = "--ffwd-amp-st" in sys.argv  # QA knob: cave logs its own guard view
FFWD_AMP_FORCE = FFWD_AMP and "--ffwd-amp-force" in sys.argv # QA: guard bypassed
FFWD_AMP_EP = FFWD_AMP and "--ffwd-amp-ep" in sys.argv # QA: guard reads the EP word
FFWD_AMP_CENSUS = FFWD_AMP and "--ffwd-amp-census" in sys.argv  # QA: clobber census
FFWD_AMP_NOMASK = FFWD_AMP and "--ffwd-amp-nomask" in sys.argv  # QA: A/B without the CP0 mask
FFWD_AMP_MENU = FFWD_AMP and "--ffwd-amp-menu" in sys.argv  # QA: in-hook menu-span predicate
# QA control shape: write the cave span but leave the site retail (never executed).
FFWD_CAVE_ONLY = "--ffwd-skip-cave-only" in sys.argv
FFWD_SKIP_NOPAD = "--ffwd-skip-nopad" in sys.argv
FFWD_SKIP_PURE = "--ffwd-skip-pure" in sys.argv  # v8 diagnostic: replay-only cave
FFWD_SKIP_MIN = "--ffwd-skip-min" in sys.argv  # v9 diagnostic: nop-only cave
FFWD_SKIP_COUNT = "--ffwd-skip-count" in sys.argv  # v17 diagnostic: gate-entry counter
# Cave map file (psxkit.cave): records which patch's function lives at which
# address of which module image; the build gate below repopulates it per run.
CAVE_MAP_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "cave_map.json")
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


def gate_caves(
    exe_key: str, exe: bytes, claims: list[tuple[str, int, int]], base: int
) -> None:
    """Register every hook cave in the map file and validate it against the exe.

    Call this on the PRE-patch image: the cave must still be clean zero
    padding with no references before the hook writes into it.

    Args:
        exe_key: cave-map key for this module image.
        exe: unpatched exe bytes about to be patched.
        claims: (patch name, cave start, cave length) per active hook; the
            cave starts are guest addresses inside ``exe``.
        base: guest address of ``exe[0]``.

    Raises:
        cave.CaveError: a claim overlaps another, leaves the image, or the
            span is not clean zero padding free of references.
    """
    cmap = cave.CaveMap(base, base + len(exe))
    for name, start, size in claims:
        cmap.allocate(name, start, size)
        # Module/EXE images are little-endian per word (psxkit.cave); a
        # big-endian decode misses LE references and waves invalid caves
        # through the census.
        report = cave.validate(exe, start, size, base=base, endian="little")
        if not report.ok:
            raise cave.CaveError(
                f"{name} cave {start:#010x}+{size}: all_zero={report.all_zero} "
                f"references={len(report.references)}"
            )
    registry = cave.load_registry(CAVE_MAP_FILE)
    registry[exe_key] = cmap
    cave.save_registry(CAVE_MAP_FILE, registry)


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
        assert len(sac) == ENGINE, f"d{disc}: SAC engine size {len(sac)} != {ENGINE}"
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

        # The shipped engine = SAC + the four edits in tools/atb_port.py: the CTB Wait
        # menu-hold fix at 0x1B4, the timer/Haste hunk at 0xEA04, the Wait-by-default gate
        # at 0x3870, and the limits/counters pause rewrite at 0x32C0 (each asserts the
        # retail base). The shelved hook is tools/ffwd_port.py's edit 5 (a BATTLE.X
        # patch at 0x3934): its tick pump was never cleanly observed on hardware
        # (history 2026-12-10) and the build does not apply it. --ffwd-skip applies
        # edit 7 v2 (tools/ffwd_skip.py): the L2+R2 hold-to-accelerate amplifier on
        # the BATTLE.X episode gate at 0x800A1158. --ffwd-skip-nopad drops the
        # chord gate (v5 isolation diagnostic: gate-fire vs the pad word's value
        # at gate time, work/qa_gate_v4/v5). Test-build only until the episode
        # QA validates it; the earlier boot-exe dispatcher shape (0x8003D854) was
        # pulled 2026-12-15 after hanging PCSX-Redux on a mid-episode state restore
        # (docs/ffwd-re-findings.md, "Hook safety closure"). The CTBplus whole-module
        # merge stays retired: it black-stalls at the first battle load on SAC's
        # battle assets and never loaded in the shipped images (history 2026-12-08).
        merged = atb_port.patch_engine(sac)
        if FFWD_SKIP:
            if FFWD_SKIP_PURE:
                ffwd_skip.PURE_CHECK = True  # v8 isolation diagnostic
            if FFWD_SKIP_MIN:
                ffwd_skip.MIN_CHECK = True  # v9 isolation diagnostic
            if FFWD_SKIP_COUNT:
                ffwd_skip.COUNT_CHECK = True  # v17 isolation diagnostic
            if FFWD_SKIP_NOPAD:
                ffwd_skip.PAD_CHECK = False  # v5 isolation diagnostic
            gate_caves(
                f"d{disc}:BATTLE/BATTLE.X",
                merged,
                [(ffwd_skip.__name__, ffwd_skip.CAVE, ffwd_skip.CAVE_LEN)],
                base=ffwd_skip.BASE,
            )
            merged = ffwd_skip.patch_engine(merged, site=not FFWD_CAVE_ONLY)
        mod_out = codecs.write_container(merged, 0x741D8, level=9)
        print(
            f"d{disc}: BATTLE.X {len(mod_out)} B, engine sha1 "
            f"{hashlib.sha1(merged).hexdigest()[:12]}"
        )

        overlay = f"work/{os.path.basename(SACDIR)}_atb_tree_d{disc}"
        # A prior build that passed --members stages its kernel member here and nothing
        # removes it, so a later member-less build would silently pack that stale member
        # (e.g. the R07 kernel) into its image. Stage the overlay fresh every run.
        shutil.rmtree(overlay, ignore_errors=True)
        os.makedirs(os.path.join(overlay, "BATTLE"), exist_ok=True)
        shutil.copyfile(
            os.path.join(tree, "layout.json"), os.path.join(overlay, "layout.json")
        )
        write_bytes(os.path.join(overlay, "BATTLE", "BATTLE.X"), mod_out)
        bat_out = dmgcap.patch(
            read_bytes(os.path.join(tree, "BATTLE", "BATINI.X")), CAP
        )
        write_bytes(os.path.join(overlay, "BATTLE", "BATINI.X"), bat_out)
        exe_in = cfgwait.find(tree)
        exe_name = os.path.basename(exe_in)
        exe_out = cfgwait.patch(read_bytes(exe_in))
        if FFWD_AMP:
            gate_caves(
                f"d{disc}:{exe_name}",
                exe_out,
                [(ffwd_amp.__name__, ffwd_amp.CAVE, ffwd_amp.CAVE_LEN)],
                base=ffwd_amp.TEXT - ffwd_amp.HEADER,
            )
            exe_out = ffwd_amp.patch_exe(
                exe_out,
                counters=FFWD_AMP_COUNT,
                st_check=FFWD_AMP_ST,
                force=FFWD_AMP_FORCE,
                state_word=ffwd_amp.EP_WORD if FFWD_AMP_EP else ffwd_amp.STATE_WORD,
                census=FFWD_AMP_CENSUS,
                mask=not FFWD_AMP_NOMASK,
                menu_check=FFWD_AMP_MENU,
            )
        write_bytes(os.path.join(overlay, exe_name), exe_out)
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
            "Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait fix"
            + (" + Chicago font" if FONT else "")
            + (" + R06g text colors" if DATDIR else "")
            + (" + R07 kernel wording" if MEMBERDIR else "")
            + ("" if CAP == 9999 else f" + damage cap {CAP}")
            + (" + ffwd-amp scratch" if FFWD_AMP else "")
            + (" + ffwd-amp count" if FFWD_AMP_COUNT else "")
            + (" + ffwd-amp census" if FFWD_AMP_CENSUS else "")
            + (" + ffwd-amp nomask" if FFWD_AMP_NOMASK else "")
            + (" + ffwd-amp menu" if FFWD_AMP_MENU else "")
            + (" + ffwd-skip test" if FFWD_SKIP else "")
            + (" + ffwd-skip cave-only" if FFWD_CAVE_ONLY else "")
            + f")[Disc {disc}]"
        )
        outpath = os.path.join(OUTDIR, stem + ".bin")
        changed = iso.pack(binpath, overlay, outpath)
        print(f"d{disc}: pack rewrote {changed} file(s) -> {outpath}")

        # verify against the OUTPUT image's own directory records (pack may relocate)
        mods = {
            "BATTLE/BATTLE.X": mod_out,
            "BATTLE/BATINI.X": bat_out,
            exe_name: exe_out,
            **members,
        }
        found: dict[str, bytes] = {}
        with open(outpath, "rb") as f:
            for p, lba, size, _ in iso.listing(outpath):
                key = p.upper()
                if key in mods and key not in found:
                    found[key] = iso.read_file(f, lba, size)
                    print(f"d{disc}: {key} now lba={lba} size={size}")
        for key, data in mods.items():
            assert found.get(key) == data, f"d{disc}: {key} verify FAILED"
        print(
            f"d{disc}: BATTLE.X + BATINI.X + {exe_name} "
            f"verify OK (damage cap {CAP})"
        )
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
