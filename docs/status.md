# status - ffvii-shinra (current, 2026-12-08)

Released **v1.5.0** (`gdubois/ffvii-shinra`, tag `v1.5.0`): a tooling and documentation release -
no new assets; the deltas, sizes and hashes under README "Release" remain those of v1.4.0. What
lands: `psxkit.iso.pack` patches the directory records the PVD-rooted walk reaches (not stale
duplicates), keeps a same-size rewrite on its own extent, and syncs `INIT/YAMADA.BIN` pairs;
`verify_final` gates those pairs; the field-text gate compares color macros per map; `sac_atb`
reads only `*Disc *.bin` inputs. The rebuilt images (fixed pack) passed every image gate, but the
QA probe shows the merged CTB module still black-stalls the engine at the first battle on the SAC
base (history 2026-12-08), so no CTB image ships until the merge is re-derived against SAC.
Hashes, sizes, apply commands and the two expected-output tables: README "Release". Each `.cue`
names its own `.bin`.

## Gates that stay green

- After any image build, in this order: `tools/verify_kernel.py` per disc (must print `1680/1680`),
  `tools/verify_final.py [IMAGEDIR] [DATBASE]` (defaults: set B and `work/colorfix_r07_dats`; set A:
  `archeology_ctb_chicago_color work/colorfix_dats`), `tools/verify_field_text.py`, `tools/fixedc`,
  then `tools/release_patch.py` and `tools/check_release.py --roundtrip`. The README tables are the
  published claim; `check_release` re-derives every one of those numbers from the files.
- The color pools live in `work/colorfix_dats` (set A) and `work/colorfix_r07_dats` (set B); the old
  `work/color_dats` is the v1.3.1 baseline, kept for reference only - verifying an image against it
  fails by design now.
- Kernel landmine: a stale `work/r07_ov` member puts SAC's kernel wording back and the build still
  "succeeds" - `verify_kernel` is the catch (log entry 2026-11-28).
- Color macros: the field wording pass carries `{BLUE}…{WHITE}` and `{YELLOW}…{WHITE}` across; a
  build that drops them is a regression (log entry 2026-11-29). `verify_field_text` strips macros,
  so color coverage itself is proven at the dump level (`work/color-audit.md`), not by that gate.
- Names: `docs/names.md` is canonical, `tools/namecheck.py` vetoes misses.
- Docs-only commits run `tools/check_release.py`; code commits run pytest + ruff + mypy (hook and
  `.github/workflows/check.yml`).

## Open

- The visual gate for speaker-name color is the user's playtest: no scripted route triggers a field
  dialog box from a cold boot (the reactor-dialog route's blue frames are the battle menu), so
  headless QA cannot show a name at all.
- On-screen QA of the disc 2 and disc 3 field wording: needs a save state or memory card from the
  user's playthrough; proven only at the image level (`verify_field_text`).
- CTB Wait (user playtest 2026-12-07: "wait does not feel fully implemented"): answered at runtime,
  not from stills - `INIT/YAMADA.BIN` holds (lba, size) pairs the engine resolves by absolute LBA,
  ignoring the ISO directory, and every shipped image still carries the pre-pack BATTLE.X pair, so
  the merged CTB module has never executed (history 2026-12-07, boot table). When forced to load
  mid-disc it black-stalls at the first battle: the merge itself is broken on the SAC base. The
  2026-12-08 rebuild on the fixed pack passed every image gate, and its QA probe reproduced the
  stall - the merged gate table loads at F17839, then a flat black frame and frames stop advancing
  (`work/qa_v15b`) - confirming the merge as the cause; the rebuilt images are not released.
  `psxkit.iso.pack` syncs the pairs and `verify_final` gates them; the published v1.4.0 images fail
  that gate by design until a working CTB image lands.
- Merge-reference risk (found 2026-12-07): 371 bytes below the string pool where the CTBplus
  module and the R06g engine agree against both `rom/` and SAC (e.g. `0x22E88`, `0x414A4`,
  `0x527D8`). `tools/sac_atb.py` merges against R06g as "retail", so those shared data edits stay
  SAC's retail values in our images. Not code sites; consequence unquantified - now a candidate
  cause of the post-load black stall (entry above), still unproven.

## Where the detail lives

`docs/history.md` - the whole phase log: the Chicago font swap, the R06g color port, the damage-cap
BATINI port, `psxkit` as its own submodule, the kernel wording pass, the field wording pass and its
window growth, the drafting queue, both earlier releases and the color-coverage fix.
`work/color-audit.md` - the color audit: findings F1-F10, the fix, the rebuild gates.
`docs/skill-gotchas.md` - the PS1/ff7tools/emulator traps worth remembering.
`docs/draft-brief.md` - the drafter's brief.