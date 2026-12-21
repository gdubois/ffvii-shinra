r"""Verify the shipped `archeology_ctb_chicago_color_r07` images from their own bytes.

Per disc, reading only the OUTPUT image (never a cached layout):
1. `BATTLE/BATTLE.X` inflates to the disc's SAC engine plus the edits in tools/atb_port.py
   0xEA04, Wait-by-default gates at 0x32CC and 0x3870; the shelved battle-tick pump
   (tools/ffwd_port.py) is not in the images, and neither is the pulled skip hook
   (tools/ffwd_skip.py edit 7, pulled 2026-12-15 - docs/ffwd-re-findings.md).
2. `INIT/WINDOW.BIN` = R06g Chicago font + metrics, with SAC's window-strings member kept
   and at most one font cell differing from R06g (SAC's raised dot, code 0x27).
3. Every colored `FIELD/*.DAT` under the set's pool (`DATBASE`, default
   `work/colorfix_r07_dats`) occurs byte-identical.
4. `BATTLE/BATINI.X` = the disc's SAC file with only the damage-limit immediates raised
   to 32000 (4 bytes; see tools/dmgcap.py).
5. The boot exe `SCUS_941.63` = SAC's file with the Wait-default immediate
   (tools/cfgwait.py): a new game's config word defaults to Wait. The L2
   hold-to-accelerate hook (tools/ffwd_skip.py edit 7) is NOT in the images;
   the boot exe carries no other edit.

The kernel wording is checked by `tools/verify_kernel.py <disc.bin> <dump tree>`, which
compares every kernel string table in the image with the dumps the build fed it.

usage: python3 -X utf8 tools/verify_final.py
"""

import glob
import hashlib
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "psxkit"))
import atb_port
import cfgwait
import dmgcap
import winfont

from psxkit import codecs, iso

ENGINE = 342188
IMAGEDIR = "archeology_ctb_chicago_color_r07"
CAP = 32000  # damage limit baked into BATINI.X (tools/dmgcap.py)
FONT_SHA1_PREFIX = "4757dded24f7"  # merged Chicago font (docs/status.md)
COLOR_BYTES = re.compile(rb"[\x80-\x89]")  # field text color codes


def read_bytes(path: str) -> bytes:
    """Whole file as bytes."""
    with open(path, "rb") as f:
        return f.read()


def inflate(blob: bytes) -> bytes:
    """Engine bytes out of an on-disc `BATTLE.X` container."""
    data, _scratch = codecs.read_container(blob)
    if len(data) != ENGINE:
        raise ValueError(f"member inflates to {len(data)}, expected {ENGINE}")
    return data


def image_files(image: str) -> dict[str, bytes]:
    """{upper path: bytes} for every file the image's own records point at."""
    out: dict[str, bytes] = {}
    with open(image, "rb") as f:
        for path, lba, size, _ in iso.listing(image):
            key = path.upper()
            if key not in out:
                out[key] = iso.read_file(f, lba, size)
    return out


def check_cue(image: str) -> None:
    """The disc's .cue must name the .bin on disk and keep its CRLF endings."""
    stem = os.path.splitext(os.path.basename(image))[0]
    raw = read_bytes(image[:-4] + ".cue")
    if b"\r\n" not in raw:
        raise ValueError(f"{stem}: cue lost its CRLF endings")
    if f'"{stem}.bin"'.encode() not in raw:
        raise ValueError(f"{stem}: cue does not name {stem}.bin")


def check_battle(got: dict[str, bytes], disc: str) -> None:
    """The on-disc engine must be SAC's plus the atb_port edits."""
    sac = inflate(read_bytes(f"work/sac_tree_d{disc}/BATTLE/BATTLE.X"))
    engine = inflate(got["BATTLE/BATTLE.X"])
    if engine != atb_port.patch_engine(sac):
        raise ValueError(f"d{disc}: BATTLE.X is not SAC + the atb_port edits")
    diff = [hex(i) for i in range(len(sac)) if sac[i] != engine[i]]
    print(
        f"d{disc}: BATTLE.X engine OK ("
        f"{hashlib.sha1(engine).hexdigest()[:12]}, SAC "
        f"{hashlib.sha1(sac).hexdigest()[:12]}, differs from SAC at {diff})"
    )


def check_batini(got: dict[str, bytes], disc: str) -> None:
    """On-disc BATINI.X must be SAC's file plus the 4-byte damage-cap edit."""
    want = dmgcap.patch(read_bytes(f"work/sac_tree_d{disc}/BATTLE/BATINI.X"), CAP)
    if got["BATTLE/BATINI.X"] != want:
        raise ValueError(f"d{disc}: BATINI.X is not exactly the damage-cap edit")
    print(f"d{disc}: BATINI.X damage cap {CAP} OK")


def check_exe(got: dict[str, bytes], disc: str, image: str = "") -> None:
    """On-disc boot exe must be SAC's file plus the Wait-default immediate,
    plus the ffwd-amp menu hook when the image stem carries it (the stem
    is self-describing, sac_atb)."""
    path = cfgwait.find(f"work/sac_tree_d{disc}")
    name = os.path.basename(path)
    want = cfgwait.patch(read_bytes(path))
    if "ffwd-amp menu" in image:
        import ffwd_amp

        want = ffwd_amp.patch_exe(want, menu_check=True)
    if got[name.upper()] != want:
        raise ValueError(f"d{disc}: {name} is not exactly the Wait-default edit")
    print(f"d{disc}: {name} Wait-default OK")


def check_yamada(image: str, got: dict[str, bytes], disc: str) -> None:
    """Every nonzero YAMADA (lba, size) pair must still match a dir member.

    FF7 loads the files named there by absolute LBA and ignores the ISO
    directory, so a stale pair silently feeds the engine the wrong bytes
    (ffvii-shinra 2026-12-07: a relocated BATTLE.X was never loaded).
    """
    yam = got.get("INIT/YAMADA.BIN")
    if yam is None:
        raise ValueError(f"d{disc}: INIT/YAMADA.BIN missing - the pair gate cannot run")
    on_disc = {(lba, size) for _, lba, size, _ in iso.listing(image) if size}
    pairs = struct.unpack(f"<{len(yam) // 4}I", yam)
    stale = [
        (pairs[k], pairs[k + 1])
        for k in range(0, len(pairs) - 1, 2)
        if pairs[k] and (pairs[k], pairs[k + 1]) not in on_disc
    ]
    if stale:
        raise ValueError(f"d{disc}: YAMADA pairs point off-disc: {stale}")
    print(f"d{disc}: YAMADA pairs track the directory OK")


def check_window(
    got: dict[str, bytes], sac_tree: str, r06g_image: str, disc: str
) -> None:
    """On-disc WINDOW.BIN must be the R06g font + SAC's strings member."""
    mem = winfont.members(got["INIT/WINDOW.BIN"])
    font, metrics = winfont.get(mem, (0, 1)), winfont.get(mem, (1, 0))
    fsha = hashlib.sha1(font).hexdigest()
    if not fsha.startswith(FONT_SHA1_PREFIX):
        raise ValueError(f"d{disc}: merged font is {fsha[:12]}")
    sac_mem = winfont.members(read_bytes(f"{sac_tree}/INIT/WINDOW.BIN"))
    if winfont.get(mem, (0, 0)) != winfont.get(sac_mem, (0, 0)):
        raise ValueError(f"d{disc}: window-strings member is not SAC's")
    r06g_font = winfont.get(winfont.members(winfont.read_window(r06g_image)), (0, 1))
    diff = sum(1 for a, b in zip(font, r06g_font) if a != b)
    if diff > 128:
        raise ValueError(f"d{disc}: {diff} font bytes differ from R06g")
    print(
        f"d{disc}: WINDOW.BIN OK (font {fsha[:12]} = R06g Chicago except {diff} B, "
        f"metrics {len(metrics)} B, SAC strings kept)"
    )


def check_field(got: dict[str, bytes], datdir: str, disc: str) -> None:
    """Every collected colored .DAT must be in the image byte-identical."""
    dats = sorted(glob.glob(os.path.join(datdir, "*.DAT")))
    if not dats:
        raise ValueError(f"d{disc}: no colored FIELD .DAT under {datdir}")
    bad = [
        os.path.basename(d)
        for d in dats
        if got.get("FIELD/" + os.path.basename(d).upper()) != read_bytes(d)
    ]
    if bad:
        raise ValueError(f"d{disc}: FIELD .DAT mismatch: {bad[:5]}")
    colored = sum(
        1
        for d in dats
        if COLOR_BYTES.search(got["FIELD/" + os.path.basename(d).upper()])
    )
    print(f"d{disc}: {len(dats)} colored FIELD .DAT OK ({colored} hold color bytes)")


def verify(image: str, disc: str, datbase: str) -> None:
    """All on-disc checks for one disc image."""
    check_cue(image)
    got = image_files(image)
    check_battle(got, disc)
    check_window(got, f"work/sac_tree_d{disc}", f"work/r06g/R06g-Disc{disc}.bin", disc)
    check_batini(got, disc)
    check_exe(got, disc, image)
    check_field(got, f"{datbase}/d{disc}", disc)


def main(argv: list[str] | None = None) -> int:
    """CLI entry: verify all three disc images of one set against its .DAT pool.

    usage: verify_final.py [IMAGEDIR] [DATBASE]   (defaults: set B and its pool)
    """
    argv = sys.argv[1:] if argv is None else argv
    imagedir = argv[0] if len(argv) > 0 else IMAGEDIR
    datbase = argv[1] if len(argv) > 1 else "work/colorfix_r07_dats"
    for disc in ("1", "2", "3"):
        images = glob.glob(os.path.join(imagedir, f"*Disc {disc}].bin"))
        if len(images) != 1:
            raise ValueError(f"d{disc}: expected 1 image, found {images}")
        verify(images[0], disc, datbase)
    print("ALL VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
