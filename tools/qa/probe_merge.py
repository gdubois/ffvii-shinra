"""QA: pack disc 1 with a candidate BATTLE.X engine rule, for menu-hold QA.

rule = current | mirror | codeonly | hooks | fullmod | waitfix (docs/history.md CTB sections);
waitfix - the shipped rule - reads only work/sac_tree_d1, the merge-era rules also need the
retired work/atb_module/BATTLE.X and work/r06g_engine.bin (no longer repo inputs)
Writes work/<out>.bin + .cue; run it with the skill's scripts/emu.py and
tools/qa/route_menu_hold.txt + tools/qa/probe_wait.lua.
"""

import gzip
import hashlib
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "psxkit"))
from psxkit import codecs, iso

rule, outbin = sys.argv[1], sys.argv[2]


def rb(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


sac = gzip.decompress(rb(os.path.join(ROOT, "work/sac_tree_d1/BATTLE/BATTLE.X"))[8:])
POOL, ENGINE = 0x532F4, 342188
if rule != "waitfix":
    # The retired CTBplus module (work/atb_module) is no longer a repo input; only
    # the merge-era rules read it. waitfix - the shipped rule - needs only SAC.
    ctb = gzip.decompress(rb(os.path.join(ROOT, "work/atb_module/BATTLE.X"))[8:])
    retail = rb(os.path.join(ROOT, "work/r06g_engine.bin"))
    assert len(ctb) == len(retail) == len(sac) == ENGINE

if rule == "current":
    merged = bytes(
        ctb[i] if i < POOL and ctb[i] != retail[i] else sac[i] for i in range(ENGINE)
    )
elif rule == "mirror":
    merged = bytes(
        sac[i] if i < POOL and sac[i] != retail[i] else ctb[i] for i in range(ENGINE)
    )
elif rule == "codeonly":
    # sac base + only the mod's new code (pause function + gate table region)
    merged = bytes(
        ctb[i] if 0x3000 <= i < 0x3A00 and ctb[i] != retail[i] else sac[i]
        for i in range(ENGINE)
    )
elif rule == "hooks":
    # sac base + every mod hunk below the pool except the three relocated
    # table regions (0x47d50+, 0x4ea48+, 0x4ebb8+): those carry mod-layout
    # pointers and are the suspected stall sites.
    skip = [(0x47D50, 0x1021), (0x4EA48, 0x32), (0x4EBB8, 0x9EA)]
    merged_b = bytearray(sac)
    for i in range(POOL):
        if ctb[i] != retail[i] and not any(
            s <= i < s + l for s, l in skip
        ):
            merged_b[i] = ctb[i]
    merged = bytes(merged_b)
elif rule == "waitfix":
    # sac base, no module: SAC's own Wait-mode jump table (0x1B0) sends the
    # main command menu (id 1) to the no-pause stub; retarget id 1 to the
    # native pause stub 0x800a38ac so Wait pauses on any open menu, the way
    # the submenus already do. One word, Wait-mode gated by the native check.
    merged_b = bytearray(sac)
    assert merged_b[0x1B4:0x1B8] == (0x800A38B0).to_bytes(4, "little"), "table moved"
    merged_b[0x1B4:0x1B8] = (0x800A38AC).to_bytes(4, "little")
    merged = bytes(merged_b)
elif rule == "fullmod":
    # the author's module as-is, self-consistent mod layout; cost = SAC's
    # 601-byte battle-log pool reverts to retail-era wording (history 2026-12-07)
    merged = bytes(ctb)
else:
    raise SystemExit(f"unknown rule {rule}")

ALT = bytes.fromhex(
    "0F80033C AA7D6394 02000234 0E006214 00000000 0F80033C 96386384 00000000"
    " 09006004 21800000 1580023C 8E244294 07006334 04004310 00000000 00000000"
    " 00000000 01001034 A092020C 00000000 25800202 1080033C D0836394 0F80023C"
    " E439428C 03006330 2B180300 01004228 02004014 25800302 01001034 21100002"
    " 1400BF8F 1000B08F 1800BD27 0800E003 00000000".replace(" ", "")
)
print(
    f"rule={rule} engine sha1 {hashlib.sha1(merged).hexdigest()[:12]} "
    f"gate={merged[0x3868:0x3868 + len(ALT)] == ALT}"
)

tree = os.path.join(ROOT, "work/sac_tree_d1")
overlay = os.path.join(ROOT, "work/probe_tree")
shutil.rmtree(overlay, ignore_errors=True)
os.makedirs(os.path.join(overlay, "BATTLE"))
shutil.copyfile(
    os.path.join(tree, "layout.json"), os.path.join(overlay, "layout.json")
)
with open(os.path.join(overlay, "BATTLE", "BATTLE.X"), "wb") as f:
    f.write(codecs.write_container(merged, 0x741D8, level=9))

base = os.path.join(ROOT, "work/sac/Final Fantasy VII (SAC) (Disc 1).bin")
iso.pack(base, overlay, outbin)
with open(os.path.splitext(outbin)[0] + ".cue", "w") as cuef:
    cuef.write(
        f'FILE "{os.path.basename(outbin)}" BINARY\n'
        "  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n"
    )
print("packed", outbin)