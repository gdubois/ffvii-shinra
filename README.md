# FF7 Shinra Archaeology Cut + CTB Wait Plus + Chicago font + R06g text colors

Build/integration tools and notes for a PlayStation 7 *Final Fantasy VII* mod stack:

**Shinra Archaeology Cut v1.0.5** (battle/text retranslation) **+ Comprehensive ATB
Enhancement v1.01 "CTBplus"** (RoSoDude - ATB rework with the CTB Wait addon) **+ the R06g
"Chicago" UI font** **+ R06g's text colors ported onto SAC's wording** **+ the ARMs Damage
Limit Break (per-hit damage 9999 -> 32000).**

No copyrighted material is committed or published here: no disc images, no `.cue`, no
archives, no game screenshots. The GitHub release carries **xdelta patches only**, applied
by the user to their own legally obtained SAC v1.0.5 images.

## Release

Release assets (one patch per disc, base = the stock SAC v1.0.5 `.bin`):

```
sac-ctb-chicago-color-disc1.xdelta
sac-ctb-chicago-color-disc2.xdelta
sac-ctb-chicago-color-disc3.xdelta
```

Apply with [xdelta3](https://github.com/jmacd/xdelta):

```
xdelta3 -f -d -s "Final Fantasy 7 (Shinra Archaeology Cut v1.0.5)[Disc 1].bin" \
        sac-ctb-chicago-color-disc1.xdelta \
       "Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01 + Chicago font + R06g text colors + damage cap 32000)[Disc 1].bin"
```

Keep the `.cue` you already have next to the patched file; it still refers to the disc name
you chose. Verify the patched disc against the expected `.bin` sha1:

| disc | patched .bin bytes | sha1 |
|---|---|---|
| 1 | 742,919,184 | `87c8a0269f2106810de4be39839b555916b4b2d9` |
| 2 | 728,141,568 | `701781fc256f865361380680638cd13dcf96f54b` |
| 3 | 656,384,400 | `f2e51de43bd4b15194367cdb5206847ffdfaec88` |

Test in PCSX-Redux (DuckStation misbehaves with this ATB mod even on stock ROMs).
Play-tested end to end on all three discs (2026-11-27); the v1.1.0 assets below are the build that
was tested.

## What the patch rewrites

477 records per disc, everything else byte-identical to SAC v1.0.5:

- `BATTLE/BATTLE.X` - the author's `CTB Wait modules/CTBplus/BATTLE.X` merged into the
  disc's own SAC engine (CTB's bytes everywhere CTB differs from retail below the battle
  string pool `0x532F4`, SAC's string pool kept whole so SAC's battle wording survives).
  The mod's PPFs are retail-absolute and are never applied to repacked images.
  CTBplus is a "Plus" build, so its engine bytes also carry the `BATTLE.X` half of the ARMs
  Damage Limit Break; the matching `BATINI.X` half is not redistributed by the mod.
- `BATTLE/BATINI.X` - 4 bytes: that other half, ported here (`tools/dmgcap.py`) - the
  per-entity damage limit `ori $v0,$zero,9999` -> `32000`, same two offsets on every disc.
  USA retail already prints 5-digit damage numbers, so the raised cap displays cleanly.
- `INIT/WINDOW.BIN` - member-level merge: R06g's font texture + per-char metrics, SAC's
  window-string member and SAC's one drawn cell that R06g leaves blank.
- `FIELD/*.DAT` - 474 maps per disc: R06g's speaker/label colors and inline item colors
  ported onto SAC's text. Only confident matches are colored (`tools/colorport.py`); the
  rest are logged and skipped. Colors exist only in field/world text in these builds.

## Layout

```
tools/            the pipeline (see below)
tools/tests/      pytest suite for the non-trivial logic
docs/status.md    running technical log: findings, dead ends, sha1s, QA
docs/skill-gotchas.md   PS1/ff7tools/emulator traps worth remembering
```

## Inputs you supply (copyrighted - never committed here)

| input | where it goes | how the build ties to it |
|---|---|---|
| SAC v1.0.5 `[Disc N].7z` | `shinra_archaeology_cut/` | `tools/extract_sac.py` -> `work/sac/*.bin/.cue` |
| Comprehensive ATB Enhancement v1.01 archive | `ctb_plus_patch/` | its `Source Files/CTB Wait modules/CTBplus/BATTLE.X` (sha1 `85fdff594041…`) is copied to `work/atb_module/`; `sac_atb.py` asserts that sha1 |
| R06g image carrying the Chicago font | `../ffvii/build/R06g-DiscN.bin` | merged font sha1 `4757dded24f7`; the Beacause Canon `CD*.xdelta` set is sha1-identical to `../ffvii/example_psx_patch` |
| `ff7tools` (ISC, Christian Bauer) | `tools/ff7tools/` | `untrans` / `trans`, used by the color port |
| the `ffvii` checkout | `../ffvii` | `iso_pack.py` + `psx_iso.py` are imported from `../ffvii/tools`; `xdelta3` runs from there |

Python: `py7zr`; checks use `pytest`, `ruff`, `mypy`.

## Reproducing the images (per disc N = 1, 2, 3)

```
python3 -X utf8 tools/extract_sac.py                       # .7z -> work/sac/*.bin/.cue
7z e -y -o work/atb_module "ctb_plus_patch/<archive>.zip" \
   "Source Files/CTB Wait modules/CTBplus/BATTLE.X"
python3 ../ffvii/tools/iso_pack.py unpack "work/sac/<SAC Disc N>.bin" work/color_tree_dN
tools/ff7tools/untrans "work/sac/<SAC Disc N>.bin" work/sac_dumps_dN
tools/ff7tools/untrans ../ffvii/build/R06g-DiscN.bin work/trans_chicago_dN   # ~20 min per disc
python3 -X utf8 tools/colorport.py work/sac_dumps_dN work/trans_chicago_dN work/color_dumps_dN field
tools/ff7tools/trans work/color_dumps_dN work/color_tree_dN                  # only FIELD output is kept
# copy the maps colorport actually changed (see work/colorport_report.tsv) -> work/color_dats/dN/
DMGCAP=32000 python3 -X utf8 tools/sac_atb.py --font --dat work/color_dats --out archeology_ctb_chicago_color
python3 -X utf8 tools/verify_final.py                      # asserts every shipped file, from the image
```

`sac_atb.py` unpacks its own trees (`work/sac_tree_dN`) and asserts the CTB module sha1, the
merged engine `85f6ed0886b6`, the merged font `4757dded24f7`, and byte equality of `BATTLE.X`,
`BATINI.X`, `WINDOW.BIN` and every collected `.DAT` against the finished image. `DMGCAP` is the
damage limit written into `BATINI.X` (default 32000; `DMGCAP=8` makes the causal-test disc from
`docs/status.md`). Optional: build `tools/fixedc.c` and run it over the images - 0 sectors need
repair on all three.

## Rebuilding the release patches

```
for N in 1 2 3; do
  SRC="work/sac/Final Fantasy 7 (Shinra Archaeology Cut v1.0.5)[Disc $N].bin"
  TGT="archeology_ctb_chicago_color/Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01 + Chicago font + R06g text colors + damage cap 32000)[Disc $N].bin"
  ../ffvii/tools/xdelta3 -f -e -s "$SRC" "$TGT" "dist/sac-ctb-chicago-color-disc$N.xdelta"
  ../ffvii/tools/xdelta3 -f -d -s "$SRC" "dist/sac-ctb-chicago-color-disc$N.xdelta" work/verify_patch/d$N.bin
  sha1sum "$TGT" work/verify_patch/d$N.bin                 # both must match the table above
done
cd dist && sha256sum sac-ctb-chicago-color-disc*.xdelta > SHA256SUMS
```

Those commands produce every asset on the release. Images, archives, dumps, `work/` and `dist/`
are gitignored, so nothing copyrighted or generated is ever committed.

Checks: `python3 -m pytest tools/tests/` (21 tests), `ruff check tools/*.py tools/tests/*.py`,
`mypy tools/*.py` (vendored third-party code excluded).

## Credits

- Shinra Archaeology Cut v1.0.5 - the SAC team.
- Comprehensive ATB Enhancement v1.01 + CTB Wait Addon - RoSoDude.
- Chicago UI font as shipped in the R06g / Beacause Canon patch.
- `ff7tools` - Layte (ff7tools PSX translation toolchain).
- ARMs Damage Limit Break - ARM; Count SymphoniC's PAL Damage Break patch is the reference
  for the minimal `BATINI.X` edit.
