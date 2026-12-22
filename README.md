# FF7 Shinra Archaeology Cut + CTB Wait fix + ATB timer rebalance + Chicago font + R06g text colors + R07 kernel wording

Build/integration tools and notes for a PlayStation 7 *Final Fantasy VII* mod stack:

**Shinra Archaeology Cut v1.0.5** (battle/text retranslation) **+ a CTB Wait mode that actually
waits** (SAC's native Wait now freezes the battle clock while any menu is open - one retargeted
word in the battle engine; the CTBplus module merge that earlier releases carried is retired,
history 2026-12-08) **+ Haste retuned to 1.5x and the Death Sentence / Slow-numb timers scaled to
the Battle Speed setting** (the one part of RoSoDude's Comprehensive ATB Enhancement that ports
cleanly onto SAC's engine) **+ the R06g "Chicago" UI font** **+ R06g's text colors ported onto
SAC's wording** **+ The Reunion 0.7.5 (R07) kernel wording for the menu/item/materia text** **+ the
ARMs Damage Limit Break (per-hit damage 9999 -> 32000).**

No copyrighted material is committed or published here: no disc images, no `.cue`, no
archives, no game screenshots. The GitHub release carries **xdelta patches only**, applied
by the user to their own legally obtained SAC v1.0.5 images.

## Release

Assets: two alternative patch sets, three deltas each, plus `SHA256SUMS` (both sets). **Set B** (the
`-r07-` files) is the full build: set A's stack plus the R07 kernel and field wording. **Set A**
keeps SAC's own wording. v1.6.0 rebuilds both sets with the CTB Wait fix (v1.5.0: in Wait mode the
battle clock now freezes while any menu is open - before, only the submenus paused, the main
command menu left the clock running and enemies kept acting; user playtest 2026-12-07, root cause
and proof: history, 2026-12-08) plus the timer/Haste hunk ported from RoSoDude's Comprehensive
ATB Enhancement: Haste now speeds status timers 1.5x instead of 2x, and Death Sentence / Slow-numb
tick with the Battle Speed setting. Two tooling-only releases briefly carried the numbers v1.5.0
and v1.6.0 and were withdrawn on 2026-12-08 (tags and releases deleted); v1.5.0 was reused for the
Wait fix, v1.6.0 for the timer hunk. v1.6.1 adds Wait-by-default for a new game: the boot exe's
config-default immediate becomes 0x81, so a fresh game starts on Wait; Options -> ATB mode still
toggles and existing saves are untouched. v1.6.2 adds the limits/counters pause (the CTB Wait
Plus 0x32C0 function rewrite): a limit break or a counter now queues a clock pause too, so they
no longer leave the battle clock running for minutes. v1.6.3 publishes the hook-free rebuild of
that stack as the record (2026-12-16): the same v1.6.2 code with the pulled L2+R2 candidate's
bytes removed, playtested by the user 2026-12-16 (cold-boot Wait confirmed). v1.7.0 was **reserved and held** for an
L2+R2 hold-to-accelerate hook on 2026-12-15 and the reservation was lifted the same day: the hook
never passed its own safety gate (every clock-preserving cave shape hangs the QA emulator on a
mid-episode save-state restore, and its amplification was never observed end-to-end - see
`docs/ffwd-re-findings.md` "Session 6: hook safety closure"), so the sets carry no hook bytes and
are the released v1.6.2 stack again. v1.6.4 adds the animation speed-up the work item asked for:
hold **L2** during a limit break or summon cinematic and its cutscene clock runs at 8x, so the
animation finishes in an eighth of the time; releasing L2 stops instantly. The hook lives in a
cave in the boot exe, reads the decoded pad word, and only amplifies while the battle menu is
closed inside an armed episode - the cast's `MENU == 0x0018` confirm-pending phase counts as
closed while an episode is active - so normal battle and field play are untouched. Proven
end-to-end on DuckStation against both sets' builds (patched cast deltas 200 per 0.25 s poll vs
25 on control, in every phase including `0x0018`; see `docs/ffwd-re-findings.md` Sessions 20-33). Image sizes are
unchanged from v1.5.0, so only the sha1s and delta hashes move - the tables below are the claim.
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
       "Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait fix + Chicago font + R06g text colors + R07 kernel wording + damage cap 32000 + ffwd-amp scratch + ffwd-amp menu)[Disc 1].bin"
```

For set A, swap in `sac-ctb-chicago-color-disc1.xdelta` and drop `R07 kernel wording + ` from the
output name.

Rename the result however you like and keep a `.cue` beside it that names that file. Verify the
patched disc against the expected `.bin` sha1:

| disc | patched .bin bytes | sha1 |
|---|---|---|
| 1 | 742,900,368 | `ac8ccdfda4721a2b9c3af57ac3496472bd6ce60f` |
| 2 | 728,122,752 | `5ba349ac8631996408c58e290bbae8aaa1323cc7` |
| 3 | 656,365,584 | `90c8d5accd6790f0f58faea782b4965f1c4711a8` |

These sha1s and the delta tables below are the **v1.6.6 record**: the v1.6.5 stack plus the
`MENU == 0x0018` EP gate (L2 now amplifies the whole cast, not just its menu-hidden tail) and
the factor doubled to 8x, built 2026-12-22. `sac_atb` builds are not byte-reproducible
(`docs/skill-gotchas.md`); `dist/` was regenerated from this build and
`check_release --roundtrip` proves base + delta == these bytes.

Set A's expected output (the v1.6.3 stack - Wait fix, timer/Haste hunk, Wait-by-default,
limits/counters pause; applying the three `dist/` deltas regenerated from this rebuild
reproduces these images byte-for-byte):

| disc | patched .bin bytes | sha1 |
|---|---|---|
| 1 | 742,923,888 | `5a4025fb19764f626d4a1a6bfda6856b41e400fb` |
| 2 | 728,146,272 | `a5e96e6987197987ab857d5b5db99e33c6a495f2` |
| 3 | 656,389,104 | `7255580c788c363f0bb4fcf00e53a979aaffd05e` |

All three discs now carry both wording passes: the `FIELD/*.DAT` field text and the R07 kernel
wording in `INIT/KERNEL.BIN`. Discs 2 and 3 are new here - they used to keep SAC's field text - and
each carries its own FIELD members, with the same per-disc result: 476 maps reworded, 10,185
strings replaced (620 already matched), 2,385 of them with drafted shorter wording, 41 accepted
only because a field window may grow by up to 32 px, and 6,969 color macros (`{BLUE}item{WHITE}`,
`{YELLOW}name{WHITE}`) carried across onto the new wording. SAC ships the same field wording on every
disc, which is why one drafted table covers all three. The set-B `.bin` byte sizes are 10 sectors
smaller than set A's on every disc - what the current pack writes; the sha1 values are the check.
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
beats, because a reworded dialog box stays up a different number of frames (`docs/status.md`). The
CTB Wait fix has its own on-screen gate: the menu-hold route (`tools/qa/route_menu_hold.txt`)
opens the command menu in the first battle and holds it while the skill's `flow_check.py` hashes the
HP-digit band (`--band 112,174,180,194`) across the hold - PAUSED on the shipped disc, FLOW on a
vanilla control (the detector sees the clock run).

## What the patch rewrites

478 records per disc, everything else byte-identical to SAC v1.0.5:

- `BATTLE/BATTLE.X` - the disc's own SAC engine plus four engine edits (`tools/atb_port.py`, the
  single source shared by the build and the gate; `tools/verify_final.py` proves each in every
  shipped image). (1) The CTB Wait fix: the native Wait-mode jump table entry 1 (the main command
  menu) pointed SAC at the no-pause stub (0x800a38b0); it now points at the pause stub (0x800a38ac),
  so Wait freezes the battle clock on any open menu. (2) The timer/Haste hunk (28 bytes at 0xEA04,
  the one part of RoSoDude's Comprehensive ATB Enhancement that ports cleanly onto SAC): Haste now
  speeds status timers 1.5x instead of 2x, and the Death Sentence / Slow-numb timers tick with the
  Battle Speed setting. (3) The menu-hold mode gate (0x3870): SAC gated its menu-hold pause on the
  battle ATB mode word being exactly 2 (Wait); the test now fires for every even mode. The new
  game's Wait default is the boot exe's, not this gate: a new game's mode is odd (Recommended)
  until v1.6.1's `tools/cfgwait.py` flips the config default to Wait, so no on-disc gate sees it.
  (4) The limits/counters pause (0x32C0): SAC queued a clock pause only for normal attacks, so
  limits and counters left time running for minutes; the function is rewritten with the CTB Wait
  Plus module's own bytes so a limit or counter pauses the clock too. The CTBplus whole-module
  merge earlier releases carried is retired: it black-stalled on SAC's battle assets and, in the
  shipped images, never loaded at all (history, 2026-12-08).
- `BATTLE/BATINI.X` - 4 bytes (`tools/dmgcap.py`): the ARMs Damage Limit Break value - the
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
| `ff7tools` (ISC, Christian Bauer) | the author's release | `tools/ff7tools/` | `untrans` / `trans`, used by the color port and by the kernel wording pass |
| `xdelta3` | github.com/jmacd/xdelta (autotools build) or your package manager | on `PATH`, else `tools/xdelta3` | applying the SAC/Beacause deltas, and the release deltas |
| PCSX-Redux + PS1 BIOS (QA only) | `python3 .agents/skills/translate-retro-game/scripts/fetch_emu.py pcsx psx-bios` | `tools/pcsx/`, `tools/bios/` | scripted route QA (`tools/routes/`) |

Python: `py7zr` (archive extraction). Checks: `pytest`, `ruff`, `mypy` (search paths in `mypy.ini`).

## Reproducing the images (per disc N = 1, 2, 3)

```
python3 -X utf8 tools/prepare_inputs.py        # retail + SAC, retail + Beacause -> work/{sac,r06g}
PYTHONPATH=psxkit python3 -m psxkit unpack "work/sac/Final Fantasy VII (SAC) (Disc N).bin" work/color_tree_dN
tools/ff7tools/untrans "work/sac/Final Fantasy VII (SAC) (Disc N).bin" work/sac_dumps_dN
tools/ff7tools/untrans work/r06g/R06g-DiscN.bin work/trans_chicago_dN   # ~20 min per disc
python3 -X utf8 tools/colorport.py work/sac_dumps_dN work/trans_chicago_dN work/colorfix_dumps_dN field
tools/ff7tools/trans work/colorfix_dumps_dN work/colorfix_tree_dN        # whole tree; only FIELD is reused
# copy the maps colorport actually changed (see work/colorport_report.tsv) -> work/colorfix_dats/dN/
# Set A pool - colored SAC wording, no R07 wording or kernel. Both sets
# carry the L2-hold fast-forward hook (--ffwd-amp --ffwd-amp-menu: hold
# L2 during a limit/summon cinematic to run its clock at 4x):
DMGCAP=32000 python3 -X utf8 tools/sac_atb.py --font --dat work/colorfix_dats --ffwd-amp --ffwd-amp-menu --out archeology_ctb_chicago_color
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
tools/fixedc archeology_ctb_chicago_color/*.bin archeology_ctb_chicago_color_r07/*.bin   # normalizes EDC (the base carries 4 bad sectors/disc, both sets)
python3 .agents/skills/translate-retro-game/scripts/fetch_emu.py pcsx psx-bios   # -> tools/pcsx/, tools/bios/
python3 .agents/skills/translate-retro-game/scripts/emu.py "$(realpath archeology_ctb_chicago_color_r07/*"[Disc 1].cue")" --emu "$(realpath tools/pcsx/pcsx-redux.main)" --out work/qa_d1 --route tools/routes/disc1-opening-battle.txt --shot-every 1500 --smoke --sheet   # absolute paths: emu.py chdirs; the AppImage needs FUSE this box lacks, use the extracted binary
```

`sac_atb.py` unpacks its own trees (`work/sac_tree_dN`), applies the four engine edits through
`tools/atb_port.py` (which asserts the edit sites are at the expected SAC retail bytes before
writing), merges the font, and checks byte equality of `BATTLE.X`, `BATINI.X`, `WINDOW.BIN`, every
collected `.DAT` and every `--members` file against the finished image. `DMGCAP` is the damage
limit written into `BATINI.X` (default 32000).

Required before hashing or shipping: build `tools/fixedc.c` and run it over the images - the base
carries 4 bad-EDC sectors per disc, and after the repair the discs hash to the expected-output
tables under "Release" above.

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

Publishing a release, in order (the sequence v1.6.1/v1.6.2 followed; step 2 is the gate the
withdrawn v1.5.0/v1.6.0 numbers lacked - a release must carry its fix, proven, before it ships):

1. Bump the version in every place it is claimed: this file's "Release" section (the version
   sentences and both hash tables), `dist/release_notes.md` (title and body), `docs/status.md`
   (the lead paragraph), and a `docs/history.md` entry.
2. Re-run the gates in the AGENTS.md order - `verify_kernel`, `verify_final`, `verify_field_text`,
   `fixedc`, `release_patch`, `check_release --roundtrip` - plus an on-screen QA run for anything
   player-visible. All green before anything is tagged.
3. Commit and push `main`, tag `vN.M.P`, push the tag. The number is the user's call; default to
   patch for fixes and minor for a new feature stack, and ask when it is ambiguous.
4. `gh release create vN.M.P` with exactly the seven `dist/` assets (six deltas + `SHA256SUMS`),
   `--notes-file dist/release_notes.md`.
5. `python3 -X utf8 tools/check_release.py --github vN.M.P` - 0 mismatches against the live
   release is the completion criterion. Publishing needs the user's go-ahead.

Checks: `python3 -X utf8 -m pytest tools/tests/ psxkit/tests/`, `ruff check tools psxkit`,
`mypy tools` (search path and flags in `mypy.ini`). `tools/hooks/pre-commit` (installed per clone
with `git config core.hooksPath tools/hooks`) runs that trio on a commit touching code and
`tools/check_release.py` on a docs-only commit; `.github/workflows/check.yml` runs the trio on
every push, so the hook is not the only guardrail.

## Credits

- Shinra Archaeology Cut v1.0.5 - the SAC team.
- Chicago UI font as shipped in the R06g / Beacause Canon patch.
- The Reunion 0.7.5 - the Reunion team; its PC `Kernel2.txt` is the kernel wording corpus.
- `ff7tools` - Layte (ff7tools PSX translation toolchain).
- ARMs Damage Limit Break - ARM; Count SymphoniC's PAL Damage Break patch is the reference
  for the minimal `BATINI.X` edit.
- Comprehensive ATB Enhancement (the ported timer/Haste hunk) - RoSoDude.
