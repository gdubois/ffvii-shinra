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

Third-party tools this pipeline expects but does not redistribute: `ff7tools`
(untrans/trans, field encoders) - keep it at `tools/ff7tools/`.

## Reproducing a build

```
python3 -X utf8 tools/extract_sac.py ...          # dump SAC text sections (untrans)
python3 -X utf8 tools/colorport.py <sac_dumps> <r06g_dumps> <out_tree> field
python3 -X utf8 tools/sac_atb.py --font --dat work/color_dats --out <images_dir>
python3 -X utf8 tools/verify_final.py             # asserts the shipped images
```

Checks: `python3 -m pytest tools/tests/` (21 tests), `ruff check tools/*.py tools/tests/*.py`,
`mypy tools/*.py` (vendored third-party code excluded).

## Credits

- Shinra Archaeology Cut v1.0.5 - the SAC team.
- Comprehensive ATB Enhancement v1.01 + CTB Wait Addon - RoSoDude.
- Chicago UI font as shipped in the R06g / Beacause Canon patch.
- `ff7tools` - Layte (ff7tools PSX translation toolchain).
- ARMs Damage Limit Break - ARM; Count SymphoniC's PAL Damage Break patch is the reference
  for the minimal `BATINI.X` edit.
