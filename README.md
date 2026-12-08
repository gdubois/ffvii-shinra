# FF7 Shinra Archaeology Cut + CTB Wait Plus + Chicago font + R06g text colors + R07 kernel wording

Build/integration tools and notes for a PlayStation 7 *Final Fantasy VII* mod stack:

**Shinra Archaeology Cut v1.0.5** (battle/text retranslation) **+ Comprehensive ATB
Enhancement v1.01 "CTBplus"** (RoSoDude - ATB rework with the CTB Wait addon) **+ the R06g
"Chicago" UI font** **+ R06g's text colors ported onto SAC's wording** **+ The Reunion 0.7.5 (R07)
kernel wording for the menu/item/materia text** **+ the ARMs Damage Limit Break (per-hit damage
9999 -> 32000).**

No copyrighted material is committed or published here: no disc images, no `.cue`, no
archives, no game screenshots. The GitHub release carries **xdelta patches only**, applied
by the user to their own legally obtained SAC v1.0.5 images.

## Release

Assets: two alternative patch sets, three deltas each, plus `SHA256SUMS` (set B). **Set B** (the
`-r07-` files) is the full build: set A's stack plus the R07 kernel and field wording. **Set A**
keeps SAC's own wording. v1.4.0 rebuilds both sets on a second color-port pass (more of R06g's
colors reach the screen), so set A is no longer byte-identical to v1.2.0.

v1.5.0 ships no new assets - the deltas, sizes and hashes below are exactly v1.4.0's. v1.5.0 is a
repository release: disc-pack correctness and QA-harness fixes. v1.6.0 ships no new assets either:
the CTB Wait Plus module stays unloaded in the shipped image and this release adds the menu-hold
QA harness (`tools/qa/`) plus the on-screen verdict on every candidate engine rule - merged and
fullmod black-stall at the first battle on the QA emulator, codeonly plays but its pause gate
never fires on the SAC layout (history, 2026-12-08).
The base is the file you get by applying the SAC v1.0.5 patch ([RHD hack 9352](https://www.romhacking.net/hacks/9352/)) to your own retail disc -
`Final Fantasy VII (SAC) (Disc N).bin`. No republished/scene image is anywhere in the chain.

```
sac-ctb-chicago-color-r07-disc1.xdelta   # set B (new): set A plus the R07 wording
sac-ctb-chicago-color-r07-disc2.xdelta
sac-ctb-chicago-color-r07-disc3.xdelta
sac-ctb-chicago-color-disc1.xdelta       # set A: SAC's own wording, v1.4.0 colors
sac-ctb-chicago-color-disc2.xdelta
sac-ctb-chicago-color-disc3.xdelta
```

Apply with [xdelta3](https://github.com/jmacd/xdelta):

```
xdelta3 -f -d -s "Final Fantasy VII (SAC) (Disc 1).bin" \
        sac-ctb-chicago-color-r07-disc1.xdelta \
       "Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01 + Chicago font + R06g text colors + R07 kernel wording + damage cap 32000)[Disc 1].bin"
```

For set A, swap in `sac-ctb-chicago-color-disc1.xdelta` and drop `R07 kernel wording + ` from the
output name.

Rename the result however you like and keep a `.cue` beside it that names that file. Verify the
patched disc against the expected `.bin` sha1:

| disc | patched .bin bytes | sha1 |
|---|---|---|
| 1 | 742,883,904 | `c8a5c2f85e0aed2ae1000a9b80fadaa908a2de4f` |
| 2 | 728,106,288 | `d065edc6b17256b868256d9ab3406ca8254b5267` |
| 3 | 656,349,120 | `34a081c1ae1f1e1973866a722419fad375619b4d` |

Set A's expected output (v1.4.0: same sizes as v1.2.0, new colors; re-verified: applying those
three deltas reproduces these images byte-for-byte):

| disc | patched .bin bytes | sha1 |
|---|---|---|
| 1 | 742,919,184 | `8a4596e32ce7954ae31601d90fe29a24328be814` |
| 2 | 728,141,568 | `ae197465279f0ac92477e887df984eed808f85d1` |
| 3 | 656,384,400 | `d164b5ef9d9b1cc6d0fdfa342029d2cbe75f8176` |

All three discs now carry both wording passes: the `FIELD/*.DAT` field text and the R07 kernel
wording in `INIT/KERNEL.BIN`. Discs 2 and 3 are new here - they used to keep SAC's field text - and
each carries its own FIELD members, with the same per-disc result: 476 maps reworded, 10,185
strings replaced (620 already matched), 2,385 of them with drafted shorter wording, 41 accepted
only because a field window may grow by up to 32 px, and 6,969 color macros (`{BLUE}item{WHITE}`,
`{YELLOW}name{WHITE}`) carried across onto the new wording. SAC ships the same field wording on every
disc, which is why one drafted table covers all three. The set-B `.bin` byte sizes are 15 sectors
smaller than set A's because that is what the current pack writes; the sha1 values are the check.
`tools/fixedc` has normalized the four error-detection sectors per disc that the hack-9352 base
carries, so these hashes are what a user who patches their own retail disc should see.

Both DuckStation and PCSX-Redux work with these discs (the v1.1.0 discs were played start to finish
in DuckStation, no issues). Headless QA here uses PCSX-Redux because it takes scripted routes: the
disc-1 route to the Mako Reactor 1 approach (`tools/routes/disc1-reactor-dialog.txt`) runs clean on
the shipped disc - 38 shots, smoke ok - and the reworded boxes, including ones whose window grew,
render inside their windows. Discs 2 and 3 boot clean (15 s of boot each, final frame has content) but
were not walked on screen - no scripted route reaches their content from a cold boot - so their
wording is proven at the image level instead: `tools/verify_field_text.py` decodes all 474 field maps
out of each finished image and they match the wording the build was fed. The v1.3.0 comparison still
holds for disc 1: against a same-session control run of the v1.2.0 disc, frames are pixel-identical
except inside the text boxes, and from the first battle on the runs land at different
beats, because a reworded dialog box stays up a different number of frames (`docs/status.md`).

## What the patch rewrites

478 records per disc, everything else byte-identical to SAC v1.0.5:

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
- `INIT/KERNEL.BIN` - 874 kernel strings (item/materia/ability names, help text, battle messages)
  reworded to The Reunion 0.7.5's English, re-encoded through the disc's own kernel codec. Every
  string passes a width gate measured off the console, so nothing overflows its help box; the ten
  Reunion strings that cannot fit are replaced by fitted wording (`tools/r07_kernel.py`). The nine
  party names are deliberately left as SAC spells them, so the kernel never contradicts the field
  and battle text this build does not touch.

## Layout

```
tools/            the pipeline (see below)
tools/routes/     scripted emulator QA routes (frames + buttons)
tools/tests/      pytest suite for the non-trivial logic
psxkit/           submodule: gdubois/psxkit, the PS1 disc-image toolkit (iso/codecs/patches)
rom/              your retail USA .bin/.cue set (gitignored; `RETAIL_DIR` to move it)
tools/pcsx/       PCSX-Redux AppImage (gitignored; fetched, QA only)
tools/bios/       scph5500.bin (gitignored; fetched, QA only)
docs/status.md    current state and open items
docs/history.md   the phase log, append-only: findings, dead ends, sha1s, QA
docs/skill-gotchas.md   PS1/ff7tools/emulator traps worth remembering
```

The build reads nothing outside this repo except the inputs in the table below - no other checkout
is involved.

## Inputs you supply (copyrighted - never committed here)

| input | source | where it goes | how the build ties to it |
|---|---|---|---|
| original FF7 USA disc images | your own legally obtained copy | `rom/` (override with `RETAIL_DIR`) | the base every patch is applied to |
| SAC v1.0.5 patch | [RHD hack 9352](https://www.romhacking.net/hacks/9352/) | `sac_patch/Final Fantasy VII (Shinra Archaeology Cut).zip` | `tools/prepare_inputs.py` applies `Final Fantasy VII (SAC) (Disc N).xdelta` with xdelta3 -> `work/sac/` |
| Beacause Canon + Chicago (R06g) | [thereunion.live/patch](https://thereunion.live/patch) | `beacause_patch/[R06g] Beacause Canon + Chicago (08-06-2021).7z` | its `CD{N}.xdelta` applied to retail -> `work/r06g/`; the Chicago font source (merged font sha1 `4757dded24f7`) |
| The Reunion 0.7.5 (R07) PC patch | [thereunion.live/patch](https://thereunion.live/patch) | `R07_5_pc_patch/BASE/New_Translation/text/` | `tools/r07_kernel.py` reads `Kernel2.txt` (one `# section` per PS1 kernel table) as the wording corpus; nothing else from that patch is used |
| Comprehensive ATB Enhancement v1.01 | the CTB mod thread | `ctb_plus_patch/` | `Source Files/CTB Wait modules/CTBplus/BATTLE.X` (sha1 `85fdff594041...`) copied to `work/atb_module/`; `sac_atb.py` asserts that sha1 |
| `ff7tools` (ISC, Christian Bauer) | the author's release | `tools/ff7tools/` | `untrans` / `trans`, used by the color port and by the kernel wording pass |
| `xdelta3` | github.com/jmacd/xdelta (autotools build) or your package manager | on `PATH`, else `tools/xdelta3` | applying the SAC/Beacause deltas, and the release deltas |
| PCSX-Redux + PS1 BIOS (QA only) | `python3 .agents/skills/translate-retro-game/scripts/fetch_emu.py pcsx psx-bios` | `tools/pcsx/`, `tools/bios/` | scripted route QA (`tools/routes/`) |

Python: `py7zr` (archive extraction). Checks: `pytest`, `ruff`, `mypy` (search paths in `mypy.ini`).

## Reproducing the images (per disc N = 1, 2, 3)

```
python3 -X utf8 tools/prepare_inputs.py        # retail + SAC, retail + Beacause -> work/{sac,r06g}
7z e -y -o work/atb_module "ctb_plus_patch/<archive>.zip" \
   "Source Files/CTB Wait modules/CTBplus/BATTLE.X"
PYTHONPATH=psxkit python3 -m psxkit unpack "work/sac/Final Fantasy VII (SAC) (Disc N).bin" work/color_tree_dN
tools/ff7tools/untrans "work/sac/Final Fantasy VII (SAC) (Disc N).bin" work/sac_dumps_dN
tools/ff7tools/untrans work/r06g/R06g-DiscN.bin work/trans_chicago_dN   # ~20 min per disc
python3 -X utf8 tools/colorport.py work/sac_dumps_dN work/trans_chicago_dN work/colorfix_dumps_dN field
tools/ff7tools/trans work/colorfix_dumps_dN work/colorfix_tree_dN        # whole tree; only FIELD is reused
# copy the maps colorport actually changed (see work/colorport_report.tsv) -> work/colorfix_dats/dN/
# Set A pool - colored SAC wording, no R07 wording or kernel:
DMGCAP=32000 python3 -X utf8 tools/sac_atb.py --font --dat work/colorfix_dats --out archeology_ctb_chicago_color
# Set B's wording pass (The Reunion text plus drafted refusals, windows +32 px) re-runs on the
# colored dumps and folds over a copy of the set-A pool: tools/build_setB_colorfix.sh, run once
# the R07 kernel member below exists. It ends with the set-B release build itself.
# R07 kernel wording - one member, identical on all three discs (INIT/KERNEL.BIN is the same
# file on each SAC disc), so it is built once from the disc-1 dumps. `trans` wants the complete
# dump set and a complete unpacked tree; the tree is only a vehicle here - the kernel is what gets
# collected afterwards, and the color build has already taken its FIELD .DAT out of that tree.
cp -a work/sac_dumps_d1 work/r07_dumps
python3 -X utf8 tools/r07_kernel.py R07_5_pc_patch/BASE/New_Translation/text work/r07_dumps --write --report work/r07_kernel_report.tsv
tools/ff7tools/trans work/r07_dumps work/color_tree_d1
mkdir -p work/r07_ov/INIT && cp work/color_tree_d1/INIT/KERNEL.BIN work/r07_ov/INIT/
# That `trans` is what puts the R07 wording into KERNEL.BIN - never take the member from an older
# tree copy. A stale one (here: 22,323 B, sha `09c985a9b2dc`) puts SAC's kernel wording back and the
# build still "succeeds"; `verify_kernel` after the build is the catch - it prints `N/1680`, and
# anything but `1680/1680` is a failure to fix, not a report to read past.
bash tools/build_setB_colorfix.sh
for N in 1 2 3; do python3 -X utf8 tools/verify_kernel.py archeology_ctb_chicago_color_r07/*"[Disc $N].bin" work/r07_dumps; done   # every kernel entry, from each image
python3 -X utf8 tools/verify_final.py           # asserts every shipped file, from the image
python3 -X utf8 tools/verify_field_text.py      # every field map, decoded back out of each image
tools/fixedc archeology_ctb_chicago_color_r07/*.bin   # normalizes EDC (the base carries 4 bad sectors/disc)
python3 .agents/skills/translate-retro-game/scripts/fetch_emu.py pcsx psx-bios   # -> tools/pcsx/, tools/bios/
python3 .agents/skills/translate-retro-game/scripts/emu.py "$(realpath archeology_ctb_chicago_color_r07/*"[Disc 1].cue")" --emu "$(realpath tools/pcsx/PCSX-Redux-HEAD-x86_64.AppImage)" --out work/qa_d1 --route tools/routes/disc1-opening-battle.txt --shot-every 1500 --smoke --sheet   # absolute paths: emu.py chdirs
```

`sac_atb.py` unpacks its own trees (`work/sac_tree_dN`) and asserts the CTB module sha1, the
merged engine `85f6ed0886b6`, the merged font `4757dded24f7`, and byte equality of `BATTLE.X`,
`BATINI.X`, `WINDOW.BIN`, every collected `.DAT` and every `--members` file against the finished
image. `DMGCAP` is the damage limit written into `BATINI.X` (default 32000; `DMGCAP=8` makes the
causal-test disc from `docs/status.md`).

Required before hashing or shipping: build `tools/fixedc.c` and run it over the images - the base
carries 4 bad-EDC sectors per disc, and after the repair the discs hash to the table under
## Release.

## Rebuilding the release patches

The delta base is `work/sac/Final Fantasy VII (SAC) (Disc N).bin` - exactly what a user gets by
applying the SAC v1.0.5 patch (hack 9352) to their own retail disc, so no scene image is needed
anywhere in the chain.

```
python3 -X utf8 tools/release_patch.py work/sac archeology_ctb_chicago_color_r07 dist sac-ctb-chicago-color-r07
python3 -X utf8 tools/release_patch.py work/sac archeology_ctb_chicago_color dist sac-ctb-chicago-color
python3 -X utf8 tools/check_release.py --roundtrip   # re-derives every published number, applies every delta back to its base
```

Those commands produce every asset on the release. Images, archives, dumps, `work/` and `dist/`
are gitignored, so nothing copyrighted or generated is ever committed. `tools/check_release.py
--github TAG` compares `dist/` against a live release - run it against the previous release before
publishing and against the new one after; publishing needs the user's go-ahead.

Checks: `python3 -X utf8 -m pytest tools/tests/ psxkit/tests/`, `ruff check tools psxkit`,
`mypy tools` (search path and flags in `mypy.ini`). `tools/hooks/pre-commit` (installed per clone
with `git config core.hooksPath tools/hooks`) runs that trio on a commit touching code and
`tools/check_release.py` on a docs-only commit; `.github/workflows/check.yml` runs the trio on
every push, so the hook is not the only guardrail.

## Credits

- Shinra Archaeology Cut v1.0.5 - the SAC team.
- Comprehensive ATB Enhancement v1.01 + CTB Wait Addon - RoSoDude.
- Chicago UI font as shipped in the R06g / Beacause Canon patch.
- The Reunion 0.7.5 - the Reunion team; its PC `Kernel2.txt` is the kernel wording corpus.
- `ff7tools` - Layte (ff7tools PSX translation toolchain).
- ARMs Damage Limit Break - ARM; Count SymphoniC's PAL Damage Break patch is the reference
  for the minimal `BATINI.X` edit.
