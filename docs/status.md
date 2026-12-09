# status - ffvii-shinra (current, 2026-12-09)

**v1.6.1: new games start on Wait by default.** The ATB mode is bits 6-7 of the config word
0x8009D7BE; a new game's value comes from the boot exe's config-default writer (`ori
$v0, $zero, 0x41` = Recommended at 0x8002629C, stored at 0x800262B4 - caught by a RAM write
watchpoint on a headless new game, frame 4502). `tools/cfgwait.py` flips that immediate to 0x81 =
Wait in every image's boot exe (SCUS_941.NN, one per disc; both edit sites assert the retail
bytes), and `verify_final` pins it from every shipped image. Options -> ATB mode still toggles -
the toggle writes the config word itself - and existing saves keep their value. No on-disc gate
could deliver this: a new game's mode never reaches an even value for the widened gates to see.
Proven with no force and no options change: headless boot -> first battle reads mode 2 at
0x800F7DAA and the menu-hold pause holds across the whole hold (`work/qa_cfgwait_a`,
`flow_check` PAUSED on the hold pairs, FLOW after the route closes the menu). Riding on it, the
full v1.6.0 stack:
the timer/Haste hunk on top of the v1.5.0 CTB Wait fix, which the user's 2026-12-08 playtest
confirmed holds in real play. The user asked to port as much
of RoSoDude's "Comprehensive ATB Enhancement" / CTB Wait Plus as lands cleanly on SAC. Triage
(`work/atb_triage.py`) found exactly one cleanly-portable hunk: the timer/Haste hunk at BATTLE.X
0xEA04 - self-contained register arithmetic that reads only the status word and the global Battle
Speed modifier ($0x800F7DA6, read by the unchanged `lhu` at 0xE9F8), no layout tables or pointers.
It gives Haste a 1.5x (not 2x) timer speedup and scales the Death Sentence / Slow-numb timers with
Battle Speed (4x / 1.34x / 0.79x on the three settings). `tools/atb_port.py` `patch_engine` is the
single source of truth for both engine edits (the 0x1B4 Wait fix + this hunk), shared by the build
(`sac_atb.py`) and the gate (`verify_final.py`); each edit asserts the SAC base is at retail bytes
before writing, so a drifted base fails the build instead of mis-patching. The module's pause-rule
hunks, layout tables and unresolved candidates stay out by design (reasons in docs/history.md,
2026-12-09); the whole-module merge stays retired (it black-stalls on SAC's battle assets). Both
sets rebuilt, all gates green, all six deltas round-trip byte-for-byte. Disc names and image sizes
are unchanged from v1.5.0 - the hunk is an in-place 28-byte rewrite - so only the sha1s and delta
hashes move. v1.6.0 reuses the number of the withdrawn tooling-only release, as v1.5.0 was reused
for the Wait fix. Hashes, sizes, apply commands and the two expected-output tables: README
"Release". Each `.cue` names its own `.bin`.

Scope note (updated 2026-12-09 for v1.6.1): the images carry SAC's native ATB + the one-word
Wait-mode fix + Wait-by-default (boot exe) + the timer/Haste hunk + the BATINI damage cap. They
still do NOT carry the rest of
RoSoDude's module - the animation-start/full-ATB pause rule, the "CTB Wait Addon", the layout
tables - because that block black-stalls at the first battle load on SAC's battle assets and never
loaded in any shipped release; the cleanly-portable timer/Haste arithmetic is in, the stall-adjacent
pause machinery is out by design.

## Gates that stay green

- After any image build, in this order: `tools/verify_kernel.py` per disc (must print `1680/1680`),
  `tools/verify_final.py [IMAGEDIR] [DATBASE]` (defaults: set B and `work/colorfix_r07_dats`; set A:
  `archeology_ctb_chicago_color work/colorfix_dats`; also pins both engine edits (the 0x1B4 Wait
  retarget + the 0xEA04 timer/Haste hunk) and the boot exe's Wait default),
  `tools/verify_field_text.py`, `tools/fixedc`,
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
- The timer/Haste hunk is proven at runtime: the v2 QA harness (`tools/qa/hunk_exec.lua`) shows it
  LOADED, its block at 0xEA04 executing 232,960x, and its `lhu` at 0x800AE9F8 reading the Battle
  Speed modifier (0x800F7DA6) in the opening battle; disassembly confirms the arithmetic (Haste =
  1.5x the normal rate, replacing retail's 2x). It is pinned in every image (`verify_final`),
  unit-tested (`test_atb_port`, both edits + both drift rejections) and the disc-1 image boots and
  runs clean with it. Still unmeasured: the exact on-screen tick rates - a playtest casting Haste
  and a Death Sentence at two Battle Speed settings would close it empirically.

## Where the detail lives

`docs/history.md` - the whole phase log: the Chicago font swap, the R06g color port, the damage-cap
BATINI port, `psxkit` as its own submodule, the kernel wording pass, the field wording pass and its
window growth, the drafting queue, both earlier releases, the color-coverage fix, the v1.5.0 CTB
Wait section (root cause, wrong turns kept, verification chain), the v1.6.0 ATB port (what ports
of the module, what stays out and why, the verification chain) and the v1.6.1 Wait-by-default
(mechanism trace, consumer-side flip, exe patch, no-force QA).
`work/color-audit.md` - the color audit: findings F1-F10, the fix, the rebuild gates.
`docs/skill-gotchas.md` - the PS1/ff7tools/emulator traps worth remembering.
`docs/draft-brief.md` - the drafter's brief.