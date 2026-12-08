# status - ffvii-shinra (current, 2026-12-08)

**v1.5.0: the CTB Wait fix shipped; the user's playtest (2026-12-08, SAC set) confirms Wait holds in real play.** Root cause found by RE + headless QA: SAC's native
Wait-mode pause is a 28-entry jump table at BATTLE.X file 0x1B0 (guest 0x800A01B0), and entry 1
(the main command menu) shipped pointing at the no-pause stub - that is the bug the 2026-12-07
playtest hit (time flowed with the main menu open; submenus paused because they carry pause ids).
The fix retargets that one word to the pause stub 0x800A38AC; `tools/verify_final.py` pins it per
image and prints the engine diff. The CTBplus whole-module merge is retired (it black-stalls at
the first battle load on SAC's battle assets and never loaded in the shipped images, so the
playtest saw SAC native behaviour); `tools/sac_atb.py` now patches SAC's own engine in place.
The earlier tooling-only releases that briefly carried the numbers v1.5.0 and v1.6.0 stay withdrawn
(they shipped no fix; their commits stay in history); v1.5.0 is reused for this fix release. Both
sets rebuilt, gates green, menu-hold QA run on the shipped disc-1 images. Hashes, sizes, apply
commands and the two expected-output tables: README "Release". Each `.cue` names its own `.bin`.

Scope note (2026-12-08, user question): v1.5.0 carries SAC's native ATB + the one-word Wait-mode
fix + the BATINI damage cap - **not** RoSoDude's "Comprehensive ATB Enhancement" module changes
(the animation-start/full-ATB pause rule, Haste 1.5x, battle-speed timer scaling, the
"CTB Wait Addon"). That module was merged in v1.0.0-v1.3.x but is unusable on SAC's battle assets:
it black-stalls at the first battle load when loaded, and in v1.4.0 it never loaded at all (stale
pair) - so its behaviour was never active in any shipped release; every playtest saw SAC native.
That is why v1.5.0 retired the merge and fixed SAC's own Wait routing instead. Selectively
porting individual hunks (e.g. the Haste multiplier, timer tables) is a separate RE+QA project;
the whole-module route is proven dead on SAC's battle assets.

## Gates that stay green

- After any image build, in this order: `tools/verify_kernel.py` per disc (must print `1680/1680`),
  `tools/verify_final.py [IMAGEDIR] [DATBASE]` (defaults: set B and `work/colorfix_r07_dats`; set A:
  `archeology_ctb_chicago_color work/colorfix_dats`; also pins the Wait-mode retarget and prints
  the engine diff offsets), `tools/verify_field_text.py`, `tools/fixedc`,
  then `tools/release_patch.py` and `tools/check_release.py --roundtrip`. The README tables are the
  published claim; `check_release` re-derives every one of those numbers from the files.
- On-screen Wait verdicts: `python3 tools/qa/flow_check.py SHOTDIR --band 112,174,180,194`
  decides PAUSED/FLOW per shot pair from the HP-digit band, and `--expect-paused/--expect-flow`
  turn it into a gate. The LIMIT gauge and the menu cursor blink - a naive status-window band
  reports false FLOW on a frozen clock (gotchas, 2026-12-08).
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
- On-screen QA of the disc 2 and disc 3 field wording and of the Wait fix in their battles:
  needs a save state or memory card from the user's playthrough; proven only at the image level
  (`verify_field_text`, `verify_final` - all three discs carry the same engine word).
- The 5-digit damage rendering was never observed on screen: the cap's BATINI half is proven in
  all six images and in RAM (cap-8 QA), but no QA or playtest hit exceeded 9999, so the >9999
  display path is verified statically only (history, 2026-12-08 audit - retiring CTBplus kept the
  binding half and dropped only a non-binding default). A playtest landing a >9999 hit, or a
  forced-damage QA image, would close it.

## Where the detail lives

`docs/history.md` - the whole phase log: the Chicago font swap, the R06g color port, the damage-cap
BATINI port, `psxkit` as its own submodule, the kernel wording pass, the field wording pass and its
window growth, the drafting queue, both earlier releases, the color-coverage fix, and the v1.5.0
CTB Wait section (root cause, wrong turns kept, verification chain).
`work/color-audit.md` - the color audit: findings F1-F10, the fix, the rebuild gates.
`docs/skill-gotchas.md` - the PS1/ff7tools/emulator traps worth remembering.
`docs/draft-brief.md` - the drafter's brief.