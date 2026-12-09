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
- The 5-digit damage rendering was never observed on screen, and a dedicated RAM-write QA
  (2026-12-09, `work/qa_dmgdisplay/NOTES.md`, probe `tools/qa/probe_dmgdisplay.lua`) proved it
  **cannot be forced via RAM writes**: the damage value is computed in registers from a strength
  input that was not identified - the attacker source struct is not read at BATINI, the `$a2`
  battle struct does not scale hits, the only HP-looking halfword (the 0x80151702 mirror) is
  re-synced every frame, and a full 2 MB diff on the hit frame found nothing else damage-related.
  The harness's mirror-delta hit detection also never captured a damage number (captures came back
  blank / pre-hit / menu), so even a normal number has never been seen on screen. Closing it needs
  an emulator-tracing RE pass on the damage formula (trace the reads from the damage-apply pc, or
  patch the formula in RAM to force a large output), or a playtest landing a naturally >9999 hit
  (e.g. a late-game limit break). The cap's BATINI half itself is still proven in all six images
  and in RAM (cap-8 QA); only the >9999 display path remains static-only.
- The timer/Haste hunk is proven at runtime: the v2 QA harness (`tools/qa/hunk_exec.lua`) shows it
  LOADED, its block at 0xEA04 executing 232,960x, and its `lhu` at 0x800AE9F8 reading the Battle
  Speed modifier (0x800F7DA6) in the opening battle. It is pinned in every image (`verify_final`),
  unit-tested (`test_atb_port`, both edits + both drift rejections) and the disc-1 image boots and
  runs clean with it. Tick-rate QA (2026-12-09, `work/qa_timerrate/NOTES.md`, probe
  `tools/qa/probe_timerrate.lua`): **Haste = 1.5x the timer rate is now confirmed empirically** -
  frame-sampled ATB-gauge increment 182->273 = 1.500x at SPD=91, replacing retail's 2x. The
  per-Battle-Speed Death Sentence / Slow-numb scaling is confirmed statically (the hunk makes the
  rate `SPD>>1` vs retail const 34 -> 4.00x / 1.32x / 0.794x at SPD 272/91/54) but NOT yet
  frame-sampled per setting: the game owns the SPD word 0x800F7DA6 via a 4-byte battle-init write
  the harness cannot win a race against, so only the default (SPD=91) was live on-screen. Closing
  the fast/slow rows needs the config->SPD map (a 4-byte watchpoint on 0x800F7DA4 + a config
  sweep) - the synthetic-RAM-forced path history flags as lower-fidelity.
- Queued improvements (user-approved 2026-12-09, order #2 then #1 then #3; levers agreed,
  approach and reasons-against in the session log):
  - **#2 Start-skip for limits/summons (in progress).** Press Start mid-animation of a limit
    break or a summon and jump the animation's step counter to its damage-apply step: the damage
    event fires, the number shows, the animation unwinds. Lever = the per-scene animation step
    counter (NOT the fill accumulator); hook = the per-frame battle update or the animation
    update routine, gated on the controller word's Start bit. RE targets (located 2026-12-09,
    discovery log below): the animation DISPLAY driver is boot-exe 0x80044AC0; the Start-stall is
    at its caller; the damage-apply step per limit/summon is in the battle logic. Fallback if the
    overlay is step-driven too: speed-up (Kx) instead of jump.
  - Discovery log (2026-12-09, probes `work/qa_skip/run1..4`, `tools/qa/probe_skip{,2}.lua`):
    the opening battle runs ~F23xxx-F24835 on the QA route (menu word 0x800F3896 = 0001 while
    the main menu is open with pause=1; ffff once a command is confirmed; mode word 0x800F7DAA = 2
    throughout). BATTLE.X primitives mapped by LE disassembly: action queue count 0x800F3944 and
    tail 0x800F3948 with entries at 0x80163798 + idx*12 (payload bytes +2/+3, next-pointer half at
    +0xA); per-entity pending-command struct 0x800F4308 + slot*4 + idx*512, 3 bytes, 0xFF = empty,
    written by 0x800A7254; current-actor register 0x800F39E0 (set/get 0x800A37F8); the Wait-mode
    pause is the 28-entry jump table on menu word < 0x1C at 0x800A3888 (guest 0x800A01B0 file).
    A 4-frame Start press leaves NO word in 0x80080000-0x80180000 that toggles with the Start bit
    (runs 2-3, windowed RAM diff every 4 frames): the engine appears not to cache a pad word in
    main RAM while the battle menu is closed, so the skip hook cannot read a cached button word -
    it must either read the pad I/O itself or hook where the engine turns button events into menu
    words. Run 4 adds write-hooks (pause word, menu word, queue table, two entity clusters) with
    the writing PC to locate the animation/queue drivers directly: during a closed-menu animation
    window nobody writes pause (0x800F7DE8), menu or the queue table; the only per-frame writers
    are boot-exe code (0x80010000; located below) to 0x800F50B0-C (five words) and 0x800965F8-0x80096700.
    Runs 5c/5d (probe_skip4, S-only, no debugger) sample the 0x800F50B0-C cluster per frame across
    the opening battle's animation: it oscillates between two states on an 8-frame period while an
    animation plays (menu word ffff, pause 0), and the control run (no press) lets it run to its
    natural end (~F24761, zeroed at F24836). A Start press at F24299 FREEZES the cluster mid-
    oscillation (one phase, constant, menu ffff, pause 0) for the rest of the battle: vanilla has
    no animation skip, and its Start/menu-request handling STALLS the animation driver instead of
    completing or jumping it. Consequence for #2: the hook must not reuse the engine's Start path;
    it needs the animation driver's own step state. BATTLE.X reads the pad from I/O directly
    (lui 0x1f80 clusters at 0x800B616C-0x800B6920 and 0x800BA370+), matching the no-cached-pad-word
    finding. The fifth cluster word 0x800F50C0 (writer 0x80044B58) was never sampled live, but its
    writer is now known statically (below), so the sample is not load-bearing. The --debugger boot
    segfaults are intermittent, NOT the alignment bug this log suspected: run7 (probe_skip6, the
    ALIGNED range run4 handled) also crashed at boot (gotchas, 2026-12-09). Located statically
    (LE disasm of the boot exe SCUS_941.63, PS-X EXE @ 0x80010000, text @ file 0x800 - the module
    tools/cfgwait.py patches): the cluster writers are EXE code, correcting the "kernel-PC" label
    above. 0x80044AC0 is the per-frame animation DISPLAY driver: dest struct $s1 = 0x800F50AC
    (cluster 0x800F50B0-C = its +4..+0x14 fields; +0x18 = a 0xE6000000 VRAM tag), source
    animation-def struct $s0, helpers 0x80044DC0/E8C/F58/D64/FA0, frame/position temporaries
    clamped vs globals 0x80062C04/06. 0x80048630/0x800486B8 are read-modify-write stores to the
    entity words 0x800965F8 (flags) and 0x80096604 (0xE1-tagged pointer). So #2's hook targets the
    boot exe, the stall is at 0x80044AC0's caller, and the damage-apply step is in the battle
    logic. VERIFICATION BLOCKER: the opening-battle route reaches no limit break or summon, so no
    limit/summon animation exists to skip or observe - #2 needs a user save state or a
    forced-limit/summon QA image to close (same class of blocker as the disc-2/3 wording).
  - **#1 Limits/counters pause the clock.** The CTB Wait Plus remainder: SAC's native rule
    queues an animation pause for normal attacks only, so limit/counter animations run with the
    clock flowing and enemies bank ATB through them. Re-implement the module's 0x32C0
    queue-rule extension on SAC's own sites: widen the native queue condition near 0x800A32CC to
    admit limit/counter move types, and refresh a pending pause when one starts (holds until the
    animation-end handler clears it). The module's bytes do not port (layout tables are a
    conflict class; the 0x3888 any-menu gate black-stalls). The module's any-menu rule and layout
    tables stay out - superseded by the 0x1B4 menu-id retarget.
  - **#3 Compressed dead time (bounded, opt-in).** While idle (no animation active, no menu open,
    no queued pause from #1), scale the ATB fill / status-timer increments by a bounded K (~4-8,
    or only while every gauge is far from full); animation step stays x1 so actions play
    back-to-back at normal speed. The animation clock is the wrong lever: it is idle during dead
    time, and scaling it speeds playback (#2's lever) or, if one master tick drives both, becomes
    a battle-speed turbo. RE target: the fill site - increment-based (`gauge += rate`) patches a
    constant; frame-counter-derived (`gauge = f(frame)`) needs the base offset rescaled - plus a
    check whether Battle Speed already multiplies it (if yes a coarse native turbo exists and #3's
    value is idle-gating and K beyond the native ceiling). Unbounded K degenerates to a fixed
    turn queue (the ATB economy disappears), so K stays bounded and the feature opt-in, default
    off.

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