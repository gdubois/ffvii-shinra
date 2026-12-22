# phase log - ffvii-shinra

The running technical log exactly as written, oldest first. `docs/status.md` is the short current
state; new phases append here, and history below is not rewritten. The TOC below lists every
section in order; a new entry adds its own line there.

<!-- toc -->
- [Done (2026-11-26)](#done-2026-11-26)
- [Chicago font (`archeology_ctb_chicago/`)](#chicago-font-archeology_ctb_chicago)
- [Font-fit audit (Chicago swap is fit-neutral)](#font-fit-audit-chicago-swap-is-fit-neutral)
- [Text styling: SAC vs R06g (speaker colors, icons) - tool `tools/textstyle.py`](#text-styling-sac-vs-r06g-speaker-colors-icons---tool-toolstextstylepy)
- [R06g text colors on SAC field text (`archeology_ctb_chicago_color/`, release folder)](#r06g-text-colors-on-sac-field-text-archeology_ctb_chicago_color-release-folder)
- [Key finding: SAC itself modifies BATTLE.X](#key-finding-sac-itself-modifies-battlex)
- [QA (PCSX-Redux, scripted route)](#qa-pcsx-redux-scripted-route)
- [Damage cap: the ARMs Damage Limit Break BATINI port](#damage-cap-the-arms-damage-limit-break-batini-port)
- [psxkit: the reusable PS1 layer, now a submodule of its own repo](#psxkit-the-reusable-ps1-layer-now-a-submodule-of-its-own-repo)
- [Gotchas](#gotchas)
- [Self-contained build (2026-11-27)](#self-contained-build-2026-11-27)
- [R07 (The Reunion 0.7.5) kernel wording on the PS1 discs](#r07-the-reunion-075-kernel-wording-on-the-ps1-discs)
- [Release v1.3.0 (2026-11-27): the wording stacked on the shipped build](#release-v130-2026-11-27-the-wording-stacked-on-the-shipped-build)
- [R07 field wording (tool + measurement + build in flight, 2026-11-28)](#r07-field-wording-tool--measurement--build-in-flight-2026-11-28)
- [Field wording with wider windows (in progress, disc 1)](#field-wording-with-wider-windows-in-progress-disc-1)
- [Handoff - field wording retranslation queue](#handoff---field-wording-retranslation-queue)
- [Draft-wording checker and the commit gate (2026-11-28)](#draft-wording-checker-and-the-commit-gate-2026-11-28)
- [Name rule: official spellings everywhere (2026-11-28, user ruling)](#name-rule-official-spellings-everywhere-2026-11-28-user-ruling)
- [Drafted-text name audit (2026-11-28)](#drafted-text-name-audit-2026-11-28)
- [Field wording merged into the build, disc 1 (2026-11-28)](#field-wording-merged-into-the-build-disc-1-2026-11-28)
- [Release rebuild with the field wording - and a kernel-member landmine (2026-11-28)](#release-rebuild-with-the-field-wording---and-a-kernel-member-landmine-2026-11-28)
- [v1.3.1 built and verified (2026-11-28)](#v131-built-and-verified-2026-11-28)
- [The wording pass was eating the color port's macros (2026-11-29)](#the-wording-pass-was-eating-the-color-ports-macros-2026-11-29)
- [v1.3.1 rebuilt with the colors carried (2026-11-29)](#v131-rebuilt-with-the-colors-carried-2026-11-29)
- [Discs 2 and 3 now carry the field wording too (2026-11-29)](#discs-2-and-3-now-carry-the-field-wording-too-2026-11-29)
- [The color-coverage fix and v1.4.0 (2026-12-06)](#the-color-coverage-fix-and-v140-2026-12-06)
- [read_extent: one read per file (2026-12-07)](#read_extent-one-read-per-file-2026-12-07)
- [Tool improvements: macro gate, merged sums, set-B script in the repo (2026-12-07)](#tool-improvements-macro-gate-merged-sums-set-b-script-in-the-repo-2026-12-07)
- [CTB Wait: the merged module never ran, and the fix is blocked (2026-12-07)](#ctb-wait-the-merged-module-never-ran-and-the-fix-is-blocked-2026-12-07)
- [v1.5.0: the pack fix is right; the rebuilt images still stall on the merged module (2026-12-08)](#v150-the-pack-fix-is-right-the-rebuilt-images-still-stall-on-the-merged-module-2026-12-08)
- [Re-deriving the CTB merge against SAC (2026-12-08)](#re-deriving-the-ctb-merge-against-sac-2026-12-08)
- [The CTB wait verdict (2026-12-08)](#the-ctb-wait-verdict-2026-12-08)
- [The wait gate is dead code; the confound was the mode byte (2026-12-08, later)](#the-wait-gate-is-dead-code-the-confound-was-the-mode-byte-2026-12-08-later)
- [The gate is called; the "dead code" verdict was an endianness artifact (2026-12-08, later)](#the-gate-is-called-the-dead-code-verdict-was-an-endianness-artifact-2026-12-08-later)
- [Correction: w39 did not reproduce the bug; the menu was closed the whole window (2026-12-08, evening)](#correction-w39-did-not-reproduce-the-bug-the-menu-was-closed-the-whole-window-2026-12-08-evening)
- [w43: the clock never freezes in any menu state; native pause-table mapped (2026-12-08, late)](#w43-the-clock-never-freezes-in-any-menu-state-native-pause-table-mapped-2026-12-08-late)
- [v1.5.0: the CTB Wait fix - root cause, verification, integration (2026-12-08, late; v1.5.0 reuses the number of a withdrawn tooling-only release)](#v150-the-ctb-wait-fix---root-cause-verification-integration-2026-12-08-late-v150-reuses-the-number-of-a-withdrawn-tooling-only-release)
- [Audit: what retiring CTBplus dropped besides ATB behaviour (2026-12-08)](#audit-what-retiring-ctbplus-dropped-besides-atb-behaviour-2026-12-08)
- [v1.6.0: the ATB port - the timer/Haste hunk (2026-12-09)](#v160-the-atb-port---the-timerhaste-hunk-2026-12-09)
- [Runtime QA harness: the hunk loads, executes and reads the speed modifier (2026-12-09)](#runtime-qa-harness-the-hunk-loads-executes-and-reads-the-speed-modifier-2026-12-09)
- [Shipped engine byte-audited: SAC + exactly 4 hunks (2026-12-09)](#shipped-engine-byte-audited-sac--exactly-4-hunks-2026-12-09)
- ["Wait by default for a new game" - mechanism traced (2026-12-09, resolved below)](#wait-by-default-for-a-new-game---mechanism-traced-2026-12-09-resolved-below)
- [Wait by default: the consumer-side flip - both mode gates (2026-12-09)](#wait-by-default-the-consumer-side-flip---both-mode-gates-2026-12-09)
- [Wait by default: shipped as v1.6.1 (2026-12-09)](#wait-by-default-shipped-as-v161-2026-12-09)
- [Start-skip #2: the animation driver is boot-exe code, not the kernel (2026-12-09)](#start-skip-2-the-animation-driver-is-boot-exe-code-not-the-kernel-2026-12-09)
- [Timer/Haste tick-rate QA: Haste 1.5x confirmed empirically (2026-12-09)](#timerhaste-tick-rate-qa-haste-15x-confirmed-empirically-2026-12-09)
- [5-digit damage QA: RAM writes cannot force a >=10000 hit (2026-12-09)](#5-digit-damage-qa-ram-writes-cannot-force-a-10000-hit-2026-12-09)
- [v1.6.2: limits and counters pause the clock - the CTB Wait Plus pause check ports (2026-12-09)](#v162-limits-and-counters-pause-the-clock---the-ctb-wait-plus-pause-check-ports-2026-12-09)
- [qa_ffwd26: the cave ran but never pumped - two hardware-semantics bugs (2026-12-10)](#qa_ffwd26-the-cave-ran-but-never-pumped---two-hardware-semantics-bugs-2026-12-10)
- [qa_ffwd27-42: the pump never observed clean; the hook is shelved (2026-12-10)](#qa_ffwd27-42-the-pump-never-observed-clean-the-hook-is-shelved-2026-12-10)
- [qa_ffwd_u: the unconditional-pump experiment, and the skip family dies (2026-12-11)](#qa_ffwd_u-the-unconditional-pump-experiment-and-the-skip-family-dies-2026-12-11)
- [qa_ffwd_rerun and qa_ffwd_nowp: the writer-trace is blocked by the harness, not the host (2026-12-11)](#qa_ffwd_rerun-and-qa_ffwd_nowp-the-writer-trace-is-blocked-by-the-harness-not-the-host-2026-12-11)
- [ffwd skip revival phase 2: static RE exhausted, RAM-mining lever tested and dead (2026-12-11)](#ffwd-skip-revival-phase-2-static-re-exhausted-ram-mining-lever-tested-and-dead-2026-12-11)
- [ffwd skip revival phase 3: the sawtooth beat-duration timer - the last RAM shape, also dead (2026-12-12)](#ffwd-skip-revival-phase-3-the-sawtooth-beat-duration-timer---the-last-ram-shape-also-dead-2026-12-12)
- [ffwd skip revival phase 4: all-module sweep - boot EXE sprite sequencer, deep RE closed (2026-12-12)](#ffwd-skip-revival-phase-4-all-module-sweep---boot-exe-sprite-sequencer-deep-re-closed-2026-12-12)
- [ffwd skip revival phase 5: the early-out lever tested - inert; the wait is not the pacer (2026-12-12)](#ffwd-skip-revival-phase-5-the-early-out-lever-tested---inert-the-wait-is-not-the-pacer-2026-12-12)
- [ffwd skip revival phase 6: the beat/callback contract mapped - the state machine and its state word (2026-12-12)](#ffwd-skip-revival-phase-6-the-beatcallback-contract-mapped---the-state-machine-and-its-state-word-2026-12-12)
- [Timer/Haste tick-rate QA closeout: config sweep, writer hunt, verdicts (2026-12-13)](#timerhaste-tick-rate-qa-closeout-config-sweep-writer-hunt-verdicts-2026-12-13)
- [ffwd skip revival phase 7: the step code resolved - display builder, not pacer; avenue closes (2026-12-13)](#ffwd-skip-revival-phase-7-the-step-code-resolved---display-builder-not-pacer-avenue-closes-2026-12-13)
- [ffwd handler decompilation: corroborates the closure - no RAM-resident step index (2026-12-13)](#ffwd-handler-decompilation-corroborates-the-closure---no-ram-resident-step-index-2026-12-13)
- [ffwd dispatcher pump: ruled out by mechanism - display-side fields, not episode steps (2026-12-13)](#ffwd-dispatcher-pump-ruled-out-by-mechanism---display-side-fields-not-episode-steps-2026-12-13)
- [ffwd restart handoff: next step documented - the cutscene script data is the one untraced layer (2026-12-13)](#ffwd-restart-handoff-next-step-documented---the-cutscene-script-data-is-the-one-untraced-layer-2026-12-13)
- [ffwd script-data avenue: decode + wait-counter pump - the script VM races, the display does not; avenue closes (2026-12-14)](#ffwd-script-data-avenue-decode--wait-counter-pump---the-script-vm-races-the-display-does-not-avenue-closes-2026-12-14)
- [ffwd accumulator pair pump: decoupled from timing and display - the last RAM lever dies (2026-12-14)](#ffwd-accumulator-pair-pump-decoupled-from-timing-and-display---the-last-ram-lever-dies-2026-12-14)
- [ffwd RE handoff: organized reference for the shelved animation-skip investigation (2026-12-14)](#ffwd-re-handoff-organized-reference-for-the-shelved-animation-skip-investigation-2026-12-14)
- [r07 release image: Dec 13 experimental overwrite, non-reproducible rebuild, delta-applied recovery (2026-12-14)](#r07-release-image-dec-13-experimental-overwrite-non-reproducible-rebuild-delta-applied-recovery-2026-12-14)
- [ffwd display-emitter map: the five unmapped builder call sites are stateless per-frame emitters; BATTLE.X half of the §7 hook target closed (2026-12-14)](#ffwd-display-emitter-map-the-five-unmapped-builder-call-sites-are-stateless-per-frame-emitters-battlex-half-of-the-7-hook-target-closed-2026-12-14)
- [PHASE-E bit-9 landing: the DS/Slow-numb rate claim lands in RAM - tick-rate QA fully closed (2026-12-14)](#phase-e-bit-9-landing-the-dsslow-numb-rate-claim-lands-in-ram---tick-rate-qa-fully-closed-2026-12-14)
- [User ruling: the animation speed-up and skip feature is not shelvable (2026-12-14)](#user-ruling-the-animation-speed-up-and-skip-feature-is-not-shelvable-2026-12-14)
- [qa_beat: the beat word is dormant in the tested episode; the pacer is BATTLE.X-side (2026-12-14)](#qa_beat-the-beat-word-is-dormant-in-the-tested-episode-the-pacer-is-battlex-side-2026-12-14)
- [qa_watch_d1: watchpoint on the state word, Disc-1 recipe - debugger tolerated; the opening battle has no episode (2026-12-14)](#qa_watch_d1-watchpoint-on-the-state-word-disc-1-recipe---debugger-tolerated-the-opening-battle-has-no-episode-2026-12-14)
- [ffwd session 2: writer census closed negative; gp struct mapped; watch recipes finished - the episode-end writer is BATRES.X `0x801B0964` (2026-12-14)](#ffwd-session-2-writer-census-closed-negative-gp-struct-mapped-watch-recipes-finished---the-episode-end-writer-is-batresx-0x801b0964-2026-12-14)
- [ffwd session 3: the caller gate is mapped statically - no RAM pointer store exists to trace (2026-12-15)](#ffwd-session-3-the-caller-gate-is-mapped-statically---no-ram-pointer-store-exists-to-trace-2026-12-15)
- [ffwd session 4: the episode-end handshake fully mapped; BROM.X owns the phase words; the EXE-side trigger is condition-driven (2026-12-15)](#ffwd-session-4-the-episode-end-handshake-fully-mapped-bromx-owns-the-phase-words-the-exe-side-trigger-is-condition-driven-2026-12-15)
- [ffwd session 5: the hook cave goes off live EXE padding; the opening is wall-clock paced on this host; state-in is stale across rebuilds (2026-12-15)](#ffwd-session-5-the-hook-cave-goes-off-live-exe-padding-the-opening-is-wall-clock-paced-on-this-host-state-in-is-stale-across-rebuilds-2026-12-15)
- [ffwd chord QA retest: the hooked dispatcher store is dormant in the resumed limit episode; the native chord path is the live lever (2026-12-15)](#ffwd-chord-qa-retest-the-hooked-dispatcher-store-is-dormant-in-the-resumed-limit-episode-the-native-chord-path-is-the-live-lever-2026-12-15)
- [ffwd hook safety closure: a 12-variant hang bisect kills every clock-preserving cave shape; edit 7 is pulled and both sets rebuild hook-free on the v1.6.2 stack (2026-12-15)](#ffwd-hook-safety-closure-a-12-variant-hang-bisect-kills-every-clock-preserving-cave-shape-edit-7-is-pulled-and-both-sets-rebuild-hook-free-on-the-v162-stack-2026-12-15)
- [Release v1.6.3 (2026-12-16): the hook-free v1.6.2 stack, published after playtest](#release-v163-2026-12-16-the-hook-free-v162-stack-published-after-playtest)
- [ffwd hook Session 8: cave-region load write-back loss pinned; the new load-free store shape is cold-boot and state-in clean; the chord is still PCSX-Redux-inert (2026-12-16)](#ffwd-hook-session-8-cave-region-load-write-back-loss-pinned-the-new-load-free-store-shape-is-cold-boot-and-state-in-clean-the-chord-is-still-pcsx-redux-inert-2026-12-16)
- [ffwd hook Session 9 (2026-12-17): write-free is not read-free - the 12-variant bisect was confounded; cave moved to 0x80062390 and per-build screening is green across credits, battle, limit, field and episode](#ffwd-hook-session-9-2026-12-17-write-free-is-not-read-free-the-12-variant-bisect-was-confounded-cave-moved-to-0x80062390-and-per-build-screening-is-green-across-credits-battle-limit-field-and-episode)
- [ffwd hook Session 10 (2026-12-17): the delay-slot nop fixes the injector-side pin; the dispatcher is proven not the episode pacer; the clk-writer census is empty; the gate module residency disagrees with session 3](#ffwd-hook-session-10-2026-12-17-the-delay-slot-nop-fixes-the-injector-side-pin-the-dispatcher-is-proven-not-the-episode-pacer-the-clk-writer-census-is-empty-the-gate-module-residency-disagrees-with-session-3)
- [Cave tool and persisted cave map file (2026-12-17)](#cave-tool-and-persisted-cave-map-file-2026-12-17)
- [Gate-hook v2 and the census endian fix (2026-12-17)](#gate-hook-v2-and-the-census-endian-fix-2026-12-17)
- [ffwd hook Session 12 (2026-12-17): the cave moves to 0x800F1E78 after runtime clobbering of 0x800D1D2C; the PCSX-Redux harness closes - credits input is blind, stale states are garbage on current repacks, the build-shape audit voids hooktest17/20; the playtest set rides DuckStation](#ffwd-hook-session-12-2026-12-17-the-cave-moves-to-0x800f1e78-after-runtime-clobbering-of-0x800d1d2c-the-pcsx-redux-harness-closes-credits-input-is-blind-stale-states-are-garbage-on-current-repacks-the-build-shape-audit-voids-hooktest1720-the-playtest-set-rides-duckstation)
- [Clean boot without a human: the title-menu route on PCSX-Redux (2026-12-17)](#clean-boot-without-a-human-the-title-menu-route-on-pcsx-redux-2026-12-17)
- [ffwd hook Session 13 (2026-12-17): per-build capture voids session 6's restore-hang; the hook is safe again but the chord never met a real cinematic; the saved zones are encounter-less](#ffwd-hook-session-13-2026-12-17-per-build-capture-voids-session-6s-restore-hang-the-hook-is-safe-again-but-the-chord-never-met-a-real-cinematic-the-saved-zones-are-encounter-less)
- [ffwd hook Session 14 (2026-12-17): counters prove the gate hook inert in the cinematic; the clock-race lever dies on every resident site](#ffwd-hook-session-14-2026-12-17-counters-prove-the-gate-hook-inert-in-the-cinematic-the-clock-race-lever-dies-on-every-resident-site)
- [ffwd hook Session 15 (2026-12-17): script-VM pump inert, st-poke silent - every named resident lever closed by evidence](#ffwd-hook-session-15-2026-12-17-script-vm-pump-inert-st-poke-silent---every-named-resident-lever-closed-by-evidence)
- [DuckStation QA harness (2026-12-18): state-resume episode path, the movie crawl, and the hook A/B move to the cold boot](#duckstation-qa-harness-2026-12-18-state-resume-episode-path-the-movie-crawl-and-the-hook-ab-move-to-the-cold-boot)
- [ffwd Session 17 (2026-12-18): the dispatcher-phase guard is blind by phase; the EP word leaks from boot; the force knob proves the hook resident](#ffwd-session-17-2026-12-18-the-dispatcher-phase-guard-is-blind-by-phase-the-ep-word-leaks-from-boot-the-force-knob-proves-the-hook-resident)
- [DuckStation MCP control plane: cold boot-to-battle in 150 s (2026-12-18)](#duckstation-mcp-control-plane-cold-boot-to-battle-in-150-s-2026-12-18)
- [ffwd Session 22 (2026-12-18): the f421 stall class is stale pre-fix images; the current toolchain flows every shape](#ffwd-session-22-2026-12-18-the-f421-stall-class-is-stale-pre-fix-images-the-current-toolchain-flows-every-shape)
- [ffwd Session 23 (2026-12-19): the guard-window clobber was the MIPS I load delay slot; the model fix lands and the emulator confirms slope +4](#ffwd-session-23-2026-12-19-the-guard-window-clobber-was-the-mips-i-load-delay-slot-the-model-fix-lands-and-the-emulator-confirms-slope-4)
- [ffwd Session 24 (2026-12-19): amplification is dead end-to-end - steps 2 and 4 hang episode termination through both write mechanisms](#ffwd-session-24-2026-12-19-amplification-is-dead-end-to-end-steps-2-and-4-hang-episode-termination-through-both-write-mechanisms)
- [ffwd Session 25 (2026-12-19): termination verdict retracted, amp shortens the episode, DS updater clobber fixed by pid-owned readiness](#ffwd-session-25-2026-12-19-termination-verdict-retracted-amp-shortens-the-episode-ds-updater-clobber-fixed-by-pid-owned-readiness)
- [ffwd Session 26 (2026-12-19): word census finds no episode-scoped RAM word; episode frames shift per run](#ffwd-session-26-2026-12-19-word-census-finds-no-episode-scoped-ram-word-episode-frames-shift-per-run)
- [ffwd Session 27 (2026-12-19): the in-hook menu-span predicate lands; the model caught five shape bugs the suite had been hiding](#ffwd-session-27-2026-12-19-the-in-hook-menu-span-predicate-lands-the-model-caught-five-shape-bugs-the-suite-had-been-hiding)
- [DuckStation harness (2026-12-19): pad taps were truncated by the immediate release; cold boot-to-battle in 111 s](#duckstation-harness-2026-12-19-pad-taps-were-truncated-by-the-immediate-release-cold-boot-to-battle-in-111-s)
- [ffwd Session 28 (2026-12-20): the hook stall was a harness false positive; the DS A/B proves +4 amplification on hardware](#ffwd-session-28-2026-12-20-the-hook-stall-was-a-harness-false-positive-the-ds-ab-proves-4-amplification-on-hardware)
- [ffwd Session 29 (2026-12-20): summon coverage reaches the field from the user save; field movement input is the new wall](#ffwd-session-29-2026-12-20-summon-coverage-reaches-the-field-from-the-user-save-field-movement-input-is-the-new-wall)
- [ffwd v1.6.4 release build (2026-12-21): the L2 hold-to-accelerate hook ships in both sets](#ffwd-v164-release-build-2026-12-21-the-l2-hold-to-accelerate-hook-ships-in-both-sets)
- [ffwd Session 31 (2026-12-21): first-battle freeze was the cave clobbering $gp, not a hang](#ffwd-session-31-2026-12-21-first-battle-freeze-was-the-cave-clobbering-gp-not-a-hang)
- [ffwd Session 32 (2026-12-21): the MODE==1 seed gate was wrong - cold-boot casts never armed](#ffwd-session-32-2026-12-21-the-mode1-seed-gate-was-wrong---cold-boot-casts-never-armed)
- [ffwd Session 33 (2026-12-22): 0x0018 EP gate + AMPLIFY 8, hardware A/B via cave injection](#ffwd-session-33-2026-12-22-0018-ep-gate--amplify-8-hardware-ab-via-cave-injection)
<!-- /toc -->

## Done (2026-11-26)
- `archeology_ctb/` = Shinra Archaeology Cut v1.0.5 Disc 1/2/3 (.bin+.cue) with the
  Comprehensive ATB Enhancement v1.01 **CTB Wait Plus (CTBplus)** battle module inserted.
  Names: `Final Fantasy 7 (Shinra Archaeology Cut v1.0.5 + CTB Wait Plus v1.01)[Disc N].bin/.cue`
  (cue FILE line rewritten to match; CRLF kept). bin sha1 (post-EDC): d1 3afdea1fd325,
  d2 590d60e33dd2, d3 27d39ecc88ea. Verified on the output images: `BATTLE/BATTLE.X`
  records point at the merged module (relocated past last file; lba 315788/309505/278996,
  size 129703, engine sha1 85f6ed0886b6), 3/3 discs.
- Insert method (mod's own `Source Files/readme.txt`): the module
  `Source Files/CTB Wait modules/CTBplus/BATTLE.X` (sha1 85fdff594041) replaces
  `Track 1\BATTLE\BATTLE.X`; PPFs are retail-absolute - **never** apply them to repacked
  images. Done via `iso_pack.pack` overlay (layout.json from `iso_pack.unpack` of the SAC
  image; pack updates records + EDC/ECC). Tool: `tools/sac_atb.py`.

## Chicago font (`archeology_ctb_chicago/`)
- Same 3 discs + the R06g "Chicago" UI font. bin sha1 (post-EDC) d1 12e167cdc62e,
  d2 2ed2155dd763, d3 bfac2bf623ab.
  Built by `tools/sac_atb.py --font` (one pack pass per disc, overlay =
  BATTLE.X + INIT/WINDOW.BIN off `work/sac/`). Output folder renamed to the correct
  spelling `archeology_ctb_chicago/` (was `arecheology_ctb_chicago/`).
- Font source: `beacause_patch/[R06g] Beacause Canon + Chicago (08-06-2021).7z`; its
  `CD{N}.xdelta` set (sha1 `dca9c214` / `a7867916` / `6549843a`) applied to retail yields an image
  that carries the font. Xdelta is retail-absolute like the PPFs - the font is taken out of that
  image as a FILE.
- `INIT/WINDOW.BIN` = 3 gzip members (u16 cmp, u16 raw, u16 dirID headers): (0,0) window
  strings 33312 B (identical retail/R06g/SAC), (0,1) font texture 32800 B = 32 B header +
  256 cells x 128 B (16x16 px, 4bpp), (1,0) per-char metrics 1302 B (width|kern<<5, cf.
  ff7tools `patchFont`). R06g redraws 123/256 cells + 183 metric bytes; SAC only has the
  ff7tools `-f` fixes on the stock glyphs (11 cells / 19 bytes).
- Merge rule (`tools/winfont.py`): R06g font + metrics; a cell R06g leaves blank while SAC
  draws keeps SAC's cell and its metric byte (only code 0x27, SAC's raised dot); member
  (0,0) stays SAC's. Merged WINDOW.BIN 13729 B (SAC 12842, R06g 13647), merged font sha1
  `4757dded24f7` on all 3 discs. Font dumps: `beacause_patch/r06g_chicago_font_16x16_4bpp.bin`
  (32800 B, sha1 e0bb993d707a) + `r06g_chicago_metrics.bin` (1302 B, de5b4afefcc4).
- QA: Disc 1, route `disc1-opening-battle.txt`, 16 shots, smoke ok (`work/qa_chicago_d1`);
  crops vs the CTB-only shots prove Chicago rendering, ungarbled (`work/font_cmp.png`,
  `work/font_cmp2.png`).
- Risk (not audited): SAC's dialog line breaks were wrapped for the stock PSX widths and
  Chicago's metrics differ, so some long lines can overflow / wrap differently.
- EDC: the repair pass (`iso_pack.py edc` then, `psxkit.iso.edc` / `tools/fixedc` now) found exactly
  4 bad sectors per SAC master disc - inherited from the SAC masters, present in the SAC sources
  too - and 0 on a re-pass of the outputs, so `pack`'s written sectors are clean.
  All six outputs + the three `work/sac` sources are code-normalized now.

## Font-fit audit (Chicago swap is fit-neutral)
- Tools then living in `tools/`: `iso_pack.py`, `psx_iso.py`, `lzss.py`, `extract_data.py`,
  `fixedc.c` + built `fixedc` (native EDC, much faster than a Python pass), and the vendored
  `ff7tools/` - since superseded by the psxkit submodule. New `tools/fontfit.py` = the pixel-width
  oracle (`WIDTH_LIMIT=296`, `px_fit`, `read/write_dump`) with `--window` to point it at any
  WINDOW.BIN.
- `extract_data.py` on each output image -> `data/WINDOW.chicago.bin` / `data/WINDOW.sac.bin`;
  `ff7tools/untrans` on the Chicago Disc 1 image -> `work/trans_chicago_d1` (~20 min: it
  re-scans the 740 MB image per file; don't pipe its stdout through `tail`, it wedges).
- Field dump, 697 files: 16 lines over 296 px with Chicago metrics, 16 with SAC's;
  the swap adds exactly **1** new line (`bugin2.txt` hdr 22) and removes 1 (`smkin_5.txt`
  hdr 108) - net 0, no re-wrap needed. Those ~16 are pre-existing SAC overflow (lists in
  `work/wide_chicago.tsv` / `work/wide_sac.tsv`); `--fit` would run bake_text's px_fit.
- Fix routes tried and rejected (probes kept as tools: `tools/fit_patch.py`,
  `tools/winfit.py`, which record their own dead ends):
  - `ff7tools trans` rewrites all 697 field maps. The raw shrink (MD1_1.DAT 16432 ->
    14121 B) is only LZSS re-compression, not loss - but its text path is lossy on SAC:
    `encodeFieldText` of the dumped string is not present verbatim in `EALIN_2`/`TIN_1`,
    so re-inserting could alter SAC's own bytes. Not shipped.
  - Byte-length-preserving word reflow + splice into the .DAT: 0/16 applied - encoded
    lengths shift (macro/space normalization: 141 -> 142) and the encoder roundtrip fails
    on the two maps above. Report kept in `work/fit_report_chicago.tsv`.
  - Widening each map's `WSIZE` operands instead (same CFG window pass `trans` uses):
    unusable, `ff7.textExtent` measures 486-800 for strings whose shipping window in the
    same map is 209-309 (it reserves the widest enterable name for {NAME}/{CHOICE}).
  - Measured per line, SAC vs Chicago metrics, same dumps (`work/wide_*.tsv`): 15 of the 16
    over-296 lines are already over under SAC's own font (299-383 px, shipped by SAC),
    only `bugin2` hdr 22 crosses (292 -> 299 px). So 296 is not a clipping limit
    [inference: SAC players see those 15 lines today] and the 3 px shift needs no edit.
- Not covered by this oracle: menu/battle/kernel/scene/world strings (the oracle is field-only).

## Text styling: SAC vs R06g (speaker colors, icons) - tool `tools/textstyle.py`
- Color codes only occur in field/world text in both builds (battle, kernel, menu, scene,
  tutorial dumps: 0). Field color codes: SAC 1046 vs R06g 17331, so SAC is far less
  colored on screen. R06g colors NPC label lines - `fship_25.txt`: R06g
  `{YELLOW}Trainee Pilot (Lv 11){WHITE}` where SAC has plain `Pilot in Training (Lv. 8)`.
  R06g-only-ish color counts (all sections): {WHITE} 8652 vs 504, {YELLOW} 7770 vs 8,
  {BLUE} 353 vs 0, {GRAY} 105 vs 41, {GREEN} 102 vs 37, {RED} 55 vs 8, {RAINBOW} 44 vs 11;
  SAC leads on {CYAN} 227 vs 142 and {PURPLE} 226 vs 184.
- Named speakers are colored by the engine in BOTH: the name codes are equally present
  (all sections {CLOUD} 2282 vs 2128, {TIFA} 1299 vs 1245, {BARRET} 1011 vs 973, ...).
- Icons are at parity (disc 1 dumps): heart 62 vs 65, square 73 vs 67, cross 40 vs 40,
  triangle 31 vs 30, 0xE6 glyph 1 vs 1 - single bytes 0x80, 0xE6, 0xF7, 0xF8, 0xF9.
  The button cells (0xE6/0xF7/0xF8/0xF9) carry no ink in SAC's font nor in the merged
  Chicago font (engine draws those as sprites), so the swap cannot lose them; only 0x80
  (heart) is a font cell (10 B ink SAC, 40 B merged). Item/potion icons in menus and
  battle are engine-drawn, never text codes - identical in both builds.

## R06g text colors on SAC field text (`archeology_ctb_chicago_color/`, release folder)
- Tool `tools/colorport.py` (tests `tools/tests/test_colorport.py`): pairs each SAC field
  string with its R06g partner by the dump action label (`(earith action 5)`) plus
  word-sequence similarity (`MIN_RATIO 0.3`, first-line label boost), then applies two
  rules: a fully colored R06g line colors the SAC line's first line (NPC/speaker label,
  cut at `{NEW}`), and each R06g inline span colors the same word in SAC when it occurs
  exactly once and is not already colored. Ambiguous / absent / already-colored spans are
  skipped and logged, never guessed.
- Counts per disc (identical field text on all three): 474 maps written, 7163 label lines
  colored, 284 inline spans, 1209 skips (694 spans with 0/2+ hits or already colored,
  515 colored R06g strings with no confident SAC partner). Report
  `work/colorport_report.tsv` (columns map/label/rule_or_skip/detail).
- Pipeline per disc: SAC `untrans` dumps -> `colorport` (`work/color_dumps_d{N}`) ->
  `ff7tools trans` into the extracted tree (`work/color_tree_d{N}`) -> collect the 474
  changed `FIELD/*.DAT` (`work/color_dats/d{N}`) -> `tools/sac_atb.py --font
  --dat work/color_dats` (one overlay per disc: BATTLE.X + INIT/WINDOW.BIN + those .DAT).
  Only the FIELD section ships: `trans` rewrites kernel/menu/exec/world too, and its field
  encoder is lossy on some SAC maps, so every other section keeps SAC's bytes.
- Output `archeology_ctb_color/` = SAC v1.0.5 + CTB Wait Plus + Chicago font + R06g text
  colors, `...)[Disc N].bin/.cue`; bin sha1 d1 71c1e940cfbc, d2 32969802a66b,
  d3 c7220dc58c18; sizes 742,919,184 / 728,141,568 / 656,384,400.
- `tools/img_diff.py` vs `archeology_ctb_chicago/` Disc 1: exactly the 474 FIELD .DAT
  differ, all other 2922 records byte-identical (merged BATTLE.X, merged WINDOW.BIN).
- `tools/fixedc` (native EDC repair) over all three: 0/315867, 0/309584, 0/279075 sectors
  needed repair, and 0 again on a repeat pass - every sector `pack` wrote is correct.
- QA: Disc 1, route `disc1-opening-battle.txt`, 16 shots, smoke ok (`work/qa_color_battle_d1`);
  crop `work/color_zoom3.png` shows the colored label line ("C'mon, merc!" cyan over white
  body) rendering in the Chicago font, ungarbled. Opening route `disc1-opening.txt` also
  smoke ok (`work/qa_color_d1`).
- Release folder `archeology_ctb_chicago_color/` (renamed from `archeology_ctb_color/`)
  holds the 3 `.bin`+`.cue` pairs plus a `README.md` (contents, sha1s, how to re-verify).
- Shipped-image review: `tools/verify_final.py` (tests `tools/tests/test_verify_final.py`)
  re-reads only the output images - BATTLE.X engine `85f6ed0886b6` on all three (SAC base
  d1/d2 `92970ea71a6b`, d3 `857e3d1c31d0`), WINDOW.BIN font `4757dded24f7` (2 B from
  R06g = SAC's kept cell), 474 colored FIELD .DAT byte-identical in-image, cue names and
  CRLF intact -> `work/verify_final.log`: `ALL VERIFIED`.
- ATB stack check (`tools/atb_modules.py`, tests `tools/tests/test_atb_modules.py`): the
  inserted module is byte-identical to the author's `CTB Wait modules/CTBplus/BATTLE.X`
  (engine `33be9a93a8a7`). Vs the author's main-hack module (`Base ATB modules/ATB`, 985
  hunks vs retail): 975 identical, 2 rewritten by CTB Wait's own pause-check code
  (`0x32d8`, `0x32fb`), and 8 not carried - the 3 in that same slot plus 5 single bytes
  (`0x22e88`/`0x22f2c`/`0x22f80`/`0x22f94`/`0x22fbc`) that stay retail in **every**
  Plus-family module (ATBplus, CTBplus, CTBplus7777) and are only patched by the non-Plus
  ones. So the main Comprehensive ATB Enhancement and the CTB Wait behavior are both
  active; the DMB-related table entries are the author's Plus-family difference, and the
  ARMs `BATINI.X` half of DMB is not redistributed by the mod, so we port it ourselves
  (next section).

## Key finding: SAC itself modifies BATTLE.X
SAC's engine sha1 `92970ea71a6b` (retail/R06g `7d9110625aa4`): ~2 KB of edits -
bugfix code block ~0x414A4, table zeros 0x527D8-0x52970, shared W-Item-style hunks,
ATB-timer tables 0x47D50+ (SAC: -0x0B) and the battle-log **string pool 0x532F4+**
("Ex-SOLDIER" names, wording retranslates). CTBplus rewrites the same tables AND pool
(+0x70 tables, retail-era wording). Wholesale module swap would revert SAC's battle text.

Merged module (sha1 of engine `85f6ed0886b6`, `tools/sac_atb.py`): base = disc's SAC
engine; CTB bytes wherever CTB differs from retail **below 0x532F4** (all ATB code hunks +
timer tables); SAC's pool kept whole (mixing pools = corrupt text). Container rebuilt:
u32 header (342188, 0x741D8) + gzip -9 member, module 129,703 B on-disc.

## QA (PCSX-Redux, scripted route)
- Patched Disc1 + route `tools/routes/disc1-opening-battle.txt`, 16 shots: full speed (no ATB
  freeze crawl), battle entered, "Ex-SOLDIER"/menus render clean, damage numbers animate.
- Unpatched SAC control on same route: same flow, same black frame at route end
  (route end state, not a regression).
- Unresolved: CTB Wait behavior itself (time-stop with menu open) not asserted from stills.
- Emulators (2026-11-27): no known behavioral difference between PCSX-Redux and DuckStation for
  these discs. Headless route QA runs on PCSX-Redux (scripted routes, screenshots, RAM probes);
  the play-tests below ran in DuckStation.
- Playtest (2026-11-27): the shipped cap-32000 discs (all three) play-tested end to end in
  DuckStation by the user - no issues reported; v1.1.0 is the release build.

## Damage cap: the ARMs Damage Limit Break BATINI port
- CTBplus carries the BATTLE.X half of DMB (ATB tables 0x2221/0x2222 = 0x01; `li $v0,9999`
  -> `li $v0,32000` at 0xc030/0xc03c) but the archive ships no matching `BATINI.X`. FF7Eth's
  "Changing damage limit" guide says the pair is required: alone it caps damage at 9999 and
  leaves the display constants 4-digit.
- Reference for the minimal edit: SymphoniC's PAL Damage Break v1.0 (not the "no limit"
  variant) diffed against a clean PAL base. Clean PAL modules from the European disc
  (`pal_rom/`, PAL exe sha1 2757759b6b73): BATINI.X sha1 85f9534041de (10164 B decomp),
  BATTLE.X 130121 B decomp. His BATINI edit = exactly two instructions,
  `ori $v0,$zero,9999` -> 32000 at 0x1994 (jump delay slot) and 0x1998 (the store into
  `0x16($a1)` - the per-entity damage limit) in the entity-setup routine at 0x1858.
- USA retail already has 5-digit display constants at 5 of SymphoniC's 6 `lbu` sites
  (0x1d44e/0x1d48b/0x1d4e3/0x1d566/0x1d5b2; 0x22fa4 operand 0x0b) and CTBplus already carries
  his `beq` 0x20 -> the only USA-side work left is the 4-byte BATINI edit.
  `tools/dmgcap.py` writes it; the container recompresses byte-for-byte (XFL=00/OS=00,
  zlib level 6), so on-disc size stays 5696 B. USA/SAC BATINI.X is identical on all three
  discs (sha1 7e0d62ce3b02) and carries the same instructions at the same offsets.
- Shipped: `tools/sac_atb.py` overlays `BATTLE/BATINI.X` (env `DMGCAP`, default 32000;
  `DMGCAP=8` builds a causal-test disc); `tools/verify_final.py` asserts the shipped
  BATINI.X is SAC's file plus exactly that edit.
- QA (PCSX-Redux, route `tools/routes/disc1-opening-battle.txt`, causal): cap-8 image vs shipped
  cap-32000 image - RAM 0x800f5e76 (the per-entity limit BATINI stores) reads 8 vs 9999 at
  frame 20000, and 0x800f5e74/0x800f5e76 hold 9999/32000 at the patched BATTLE sites
  (0xc024/0xc030): the engine really reads the BATINI-stored limit. Shots <= frame 15300 are
  byte-identical across the two builds (deterministic run); the 18000 shot differs by 3265
  engine bytes at 0x18000+ (post-battle state, not the patch). Not proven end-to-end: no hit
  above 9999 occurs in that route, so the >4-digit display path is only verified statically.
  Artifacts: `work/capqa/` (`d1_cap8.bin/.cue` test image, `ov8/` BATINI overlay,
  `ramdump.lua` probe, shots in `qa8/` and `qa9999/`); the PAL reference diff in `work/dmg/`.
- Correction to the older HardType/BATINI notes (an unrelated project's doc, kept here for the
  fact): decoding `BATINI.X` with LZSS gives 19,718 B of garbage. On-disc it is u32 size + u32 0 +
  gzip (XFL=00), so BATINI offsets must be recomputed against gzip. The PAL diff above used gzip.


## psxkit: the reusable PS1 layer, now a submodule of its own repo
- `psxkit/` = git submodule `gdubois/psxkit` (MIT, no third-party deps, 26 tests): `iso`
  (MODE2/2352 listing, unpack with `layout.json`, pack with slot extension / gap reuse /
  relocation past the last file, FF7 MINT+MOVIE_ID absolute-LBA pinning with `pin=False` opt-out,
  EDC/ECC repair); `codecs` (4096-window LZSS plus the sized gzip container - level 6 =
  XFL=00/OS=00 (FF7's own members), level 9 = XFL=02/OS=03 (mod tooling); the header reproduces,
  the deflate stream only does if the original was zlib-deflated at that level, and FF7's shipped
  members were not); `patches` (BPS/UPS/IPS apply with trailer-CRC verification, xdelta3 wrapper,
  sha256 manifests); CLI `python3 -m psxkit` (list/unpack/pack/edc/apply/manifest/check).
- The project's copies of `iso_pack.py`, `psx_iso.py`, `lzss.py` and `extract_data.py` and the
  cross-repo `sys.path` hack are deleted; tools import `psxkit` (path insert to `psxkit/`) and
  `mypy` runs with `MYPYPATH=psxkit`. `retail_ctb.layout()` shrank to `iso.layout` + json dump.
- `tools/prepare_inputs.py` builds every build input from originals, no patched image anywhere:
  retail USA `.bin` + the SAC v1.0.5 xdelta3 patch from `sac_patch/Final Fantasy VII (Shinra
  Archaeology Cut).zip` (RHD hack 9352) -> `work/sac/`; retail + `CD{N}.xdelta` from
  `beacause_patch/[R06g] Beacause Canon + Chicago (08-06-2021).7z` (thereunion.live/patch) ->
  `work/r06g/` (the Chicago font source; `work/r06g_engine.bin` is re-derived from it). sha256 of
  every input and output in `work/inputs.json`; outputs are only reused if their inputs still
  hash the same. `SACDIR` env picks which base `sac_atb.py`/its trees are built from.
- Verified (2026-11-27): `work/r06g/R06g-Disc{1,2}.bin`, built from retail + the archive's
  `CD{N}.xdelta`, are byte-identical to the R06g images this workspace was handed (`02c9be4335f1`,
  `9a746d45dc44`) - the Chicago font source is unchanged by the re-plumbing.
- The scene `.7z` SAC discs are *not* the RHD patch output: retail+SAC-patch gives
  `d7525bb78c32` / `7b8b4497554a` (d1/d2, same sizes 742,731,024 / 727,953,408 B) vs the scene
  `054160610dd8` / `59396bdc3585`; d3 also differs in size (RHD 656,196,240 B). The scene repack
  moves file slots, so images built on each base differ. v1.1.0's patches are tied to the scene
  base (kept in `work/sac_scene/`); rebuilding on the RHD base changes every disc's hashes.
- Refactor proof (2026-11-27): rebuilding from the same scene base (`SACDIR=work/sac_scene`,
  `--font --dat work/color_dats --out work/regress`) through psxkit gives sha1
  `87c8a0269f21` / `701781fc256f` / `f2e51de43bd4` - byte-identical to the shipped v1.1.0 images.
  Merged engine `85f6ed0886b6`, merged font `4757dded24f7`, 477 records rewritten per disc.
  `python3 -m psxkit` only resolves with `PYTHONPATH=psxkit` from this repo root (the outer
  submodule dir is a namespace package shadow).
- Disc *content* is identical on both SAC bases: unpacking the RHD output and `diff -rq` against
  the unpacked scene disc (d1, 3,377 files) gives **0 differing files** - the scene `.7z` only
  repacks (different record slots/sizes, d3 trailing 1,584 B of junk). So the colorport DATs,
  BATINI offsets and font members carry over unchanged, and a stack built on retail + hack 9352
  has the same files as v1.1.0 with a different on-disc layout (hence different image sha1).
- Built the stack on the legal base (`SACDIR=work/sac` = retail + hack 9352 xdelta): `verify_final`
  ALL VERIFIED; raw `pack` output sha1 `8dd46c587994` / `20519a57c7e1` / `351a7459cbd0`; then
  `tools/fixedc` repaired 4 bad-EDC sectors per disc (of 315,867 / 309,584 / 279,075) and the discs
  became **byte-identical to v1.1.0** (`87c8a0269f21` / `701781fc256f` / `f2e51de43bd4`) - so the
  scene repack and the patch output differ only in those EDC bytes (d1/d2) and d3's trailing junk.
  Run `fixedc` on `pack` output before hashing/shipping; it is not optional cosmetics.
- QA (PCSX-Redux, `disc1-opening-battle`, new-base disc 1): smoke ok, 16 shots; pixel-identical to a
  same-session control run of the v1.1.0-identical image (`work/qa_rhd_d1` vs `work/qa_regress_d1`,
  all 16 frames). Against the older `work/qa_ctb_d1` run frames 13500+ differed - the control shows
  that is run-condition noise, not the base change.
## Gotchas
- SAC images are repacked (sizes differ from retail: d1 742,731,024 B etc) - PPF-based
  mods for retail are invalid; d3 bin has 1,584 trailing junk bytes beyond whole sectors.
- pack() relocates a file that no longer fits its gap and rewrites both record copies +
  EDC; verify must re-read records from the OUTPUT image, not the source layout.json.
- BATTLE.X on-disc container = u32 inflated-size, u32 0x741D8 (loader scratch, not a limit),
  then a gzip member (XFL=02). gzip.compress level 9 with exact 10-byte header reproduces.
- emu.py --smoke flags flat final frame; a route ending in a fade-to-black is a smoke FAIL
  on the ORIGINAL too - run the control before trusting a smoke fail.

## Self-contained build (2026-11-27)
- Nothing outside this repo is read: retail discs default to `rom/` (`RETAIL_DIR`), xdelta3
  resolves `XDELTA3` -> `PATH` -> `tools/xdelta3` (`prepare_inputs.py` exits with a build hint when
  it is missing), QA binaries default to `tools/pcsx/` and `tools/bios/` (the skill's
  `fetch_emu.py pcsx psx-bios` puts them there, and `emu.py` finds `tools/bios/scph*.bin` itself),
  and the QA routes are vendored in `tools/routes/`. `retail_ctb.py` and `release_patch.py` follow
  the same defaults. On this box `rom/`, `tools/xdelta3`, `tools/pcsx`, `tools/bios` are symlinks to
  the previous locations - all gitignored. Re-running `prepare_inputs.py` on the new defaults
  rebuilt all six images with the same sizes and the same sha256 manifest semantics.

## R07 (The Reunion 0.7.5) kernel wording on the PS1 discs
- Corpus `R07_5_pc_patch/BASE/New_Translation/text/{Kernel.txt,Kernel2.txt}`: one `# section`
  block per PS1 kernel table, index-aligned with the ff7tools dumps - a wording swap, no
  recompile. Tool `tools/r07_kernel.py`; the dump/align/report half is `psxkit.text` (the
  box arithmetic `psxkit.textfit`). Worded dump tree `work/r07_veto_dumps` (copied from the
  pristine SAC dump `work/r07_probe`), report `work/r07_veto_report.tsv`.
- 874 entries replaced across 19 kernel tables (the nine party names are excluded, see the name note
  below); every string checked by the `encodeKernelText` -> `decodeKernelText` round trip
  (typography folded to ASCII, Reunion's
  bare `{ITEM}`/`{RED}` markup rewritten into the forms the decoder reads back).
- Fit gate (kernel strings carry no line breaks; the engine wraps them inside a fixed window):
  the box is bracketed from the disc's own wording - `textfit.box_for` lower bound, plus the
  width at which one of those strings would collapse onto a line fewer as the upper bound.
  Brackets: ability_help [167,168) item_help [171,174) accessory_help [166,167)
  armor_help [148,151) materia_help [178,181) weapon_help [153,187) command_help [165,186)
  battle [191,210) px; name tables only get a lower bound. 10 corpus strings fail their bracket:
  6 unbreakable status lists (Reunion joins the names with `/` and no space, so the kernel keeps the
  whole list as one token - widest 275 px against a 167 px box) and 4 that need 3 lines where the
  window has 2. `REWRITES` in the tool carries fitted wording for all ten, keyed by the corpus
  string: the corpus block and the dump table it lands in sit at different offsets, so patching by
  table index writes the neighbour's row. Each rewrite passes the same gate, which still vetoes
  anything that fails (`psxkit.text.apply_mapping` treats a `!` note as a veto, test in
  `psxkit/tests/test_text.py`). Run now: 874 replaced, 10 rewritten, 0 vetoed.
- Measurement validated against the console: the battle-result line "Gained EXP +7" measures
  84 px on screen (`work/qa_r07_desc/f039000.png`, ink x16..99) against 82 px predicted from
  `INIT/WINDOW.BIN` metrics.
- Images (wording on the SAC v1.0.5 base; CTB/BATINI/font overlays touch disjoint members and are not
  in these QA builds): current `work/r07_qa/r07w_d1.bin/.cue` (rewrites applied), superseded
  `work/r07_qa/r07v_d1.bin/.cue` (the ten vetoed, disc wording kept). Both 742,731,024 B, `psxkit
  pack` rewrote 1 file (`INIT/KERNEL.BIN`, lba 620, 21,912 / 21,916 B), `tools/fixedc` 4/315,787
  sectors. `trans` also
  re-encoded 476 FIELD .DAT and `BATTLE/SCENE.BIN` with no wording change (its own encoders are
  lossy); those keep SAC's bytes - `r07_kernel` only writes `kernel/*.txt`, and the 4 files whose
  decompressed content matched SAC's are `BATTLE/BATTLE.X`, `MINI/CHOCOBO.BIN`, `MINI/SNOBO2.BIN`,
  `WORLD/WORLD.BIN`.
- In-image check on `r07w_d1.bin`: 1680/1680 kernel entries decode to the worded dump, and 10/10
  rewritten slots hold the accepted wording (`accessory_help[23]` = "Immunity to Death, Death
  Sentence, Petrify").
- QA (PCSX-Redux, scripted routes on this image): `tools/routes/disc1-opening-battle.txt`, 28 shots,
  smoke ok - title -> intro -> field dialog -> battle, `Attack/Magic/Item` menu and "Ex-Soldier"
  render clean, damage numbers animate (`work/qa_r07v_battle/`). `tools/routes/disc1-battle-item.txt`
  (same route, then Down/Down/circle into the battle item list), 70 shots (`work/qa_r07v_bmenu/`):
  frame `f031500` shows Potion / Ether / Phoenix Tail with the count column, window rows 169..211 and
  a 283 px inner width, name column starting at x65 (counts from x185). Rendered ink: "Potion" 35 px,
  "Ether" 30 px against 37 / 32 px predicted from `WINDOW.BIN` - the model tracks the console to
  within a side bearing.
- The field Item/Magic/Material submenus are not reached on this base: the route that reached them
  (`tools/routes/disc1-menus.txt`) was tuned on an ff7tools-re-encoded image, and SAC's own field
  .DAT pace their dialogs differently, so it drifts to the title screen. The 10 vetoed strings live
  in exactly those help boxes, and there they are byte-identical to SAC's shipped wording - the
  rendering that build already proves.
- `work/qa_r07v_menu` vs `work/qa_r07_menu2` (same route, the two kernel-worded images) differ in
  146/201 frames: the older image also carries ff7tools' re-encoded FIELD/SCENE bytes, so that pair
  measures the field re-encode, not the veto. Not a control - recorded so it is not misread.
- Naming rule for the rewrites: spell effects the way the game displays them. `battle/status.txt`
  (an untouched SAC dump) says Fury, Sadness, Paralyze, Petrify, so the help lines say those, not
  Reunion's Anger, Paralysis, Petrification.
- `INIT/KERNEL.BIN` is byte-identical on all three SAC discs (lba 620, 21,457 B, sha1 `a1ccbe5cce4d`):
  one kernel overlay covers discs 1, 2 and 3.
- Party names are NOT ported (decision, 2026-11-27): `kernel/init_name.txt` keeps SAC's spellings.
  The ported forms (`Ex-Soldier`, `Barrett`, `Red`, `Cait`) contradicted the field/battle/world/scene
  dumps this build never touches, which still say Ex-SOLDIER (4x), Barret (1x), Red XIII (1x). Dropping
  the nine rows removes the only self-contradiction the port created; porting Reunion's field/battle
  corpora instead would invalidate the colorport pairing the shipped colour build depends on.
  `r07_kernel` still reads the table (the `{CHAR}`/`{TARGET}` width bounds come from it), it just never
  writes it - `tools/tests/test_r07_kernel.py` pins that.
- QA gap (shipping anyway): the ten rewrites are new text in the two-line help boxes no route has
  reached on
  this base (the menu route was tuned on an ff7tools-re-encoded image and drifts across SAC's own
  .DAT). The fit arithmetic is console-calibrated, but nothing has been *seen* in those boxes: one
  Materia and one Accessory screenshot first, by Lua inventory poke rather than route guessing.
- Wired for shipping: `tools/sac_atb.py --members DIR` mirrors an ISO-tree subtree (e.g.
  `DIR/INIT/KERNEL.BIN`) into the pack overlay, and every member it stages is verified against the
  output image's own directory records. `tools/verify_kernel.py <disc.bin> <dump tree>` then decodes
  every kernel string table out of the image and compares it with the dumps the build was fed.

## Release v1.3.0 (2026-11-27): the wording stacked on the shipped build
- `archeology_ctb_chicago_color_r07/` = the v1.2.0 stack (CTB Wait Plus merged engine, 32000 damage
  cap, Chicago font + metrics, 474 colored field maps) plus `INIT/KERNEL.BIN` carrying the R07
  wording: 478 records per disc.
- Worded kernel member sha1 `6b8ad6cee2c1` (pristine SAC `a1ccbe5cce4d`), built once from the disc-1
  dumps because `INIT/KERNEL.BIN` is byte-identical across the three SAC discs. 874 entries replaced,
  10 rewritten to fit their box, 0 vetoed, party names untouched.
- Verified out of the finished images: `tools/verify_kernel.py` reports 1680/1680 kernel entries
  matching the worded dumps on all three discs, and `tools/verify_final.py` passes on all three after
  `tools/fixedc`.
- Release deltas against the hack-9352 base (`work/sac/...`): 6,714,399 / 6,714,202 / 6,713,678 B for
  discs 1/2/3; each one round-trips byte-exact (`xdelta3 -d` + `cmp`).
- `psxkit.iso.diff_content` is what tells a re-encode from a real edit when a pass like `trans`
  rewrites every member it opens - the wording build keeps SAC's bytes for the 476 maps it merely
  re-encodes.
- QA (PCSX-Redux, `tools/routes/disc1-opening-battle.txt`, disc 1 of the release): smoke ok, 16 frames
  (`work/qa_r07_release_d1`). Against a same-session control run of the v1.2.0 disc
  (`work/qa_r07_control_d1`): f004500-f016500 byte-identical; f001500 (1,562 px, box x73-248
  y108-124) and f003000 (5,119 px, x0-184 y22-131) differ inside the field text boxes the wording
  touches; from f018000 on the runs are at different beats (4.5k-51k px) because a reworded dialog
  box holds the screen a different number of frames, so those frames are not pixel-comparable - not a
  regression signal. At the same shot index the battle name plate reads "Ex-SOLDIER" on the new disc
  where the control read "EX-SOLDIER": the party-name dump is byte-identical in both trees
  (`init_name.txt` sha1 `490ca54d9c3f`) and no kernel member in either disc holds that literal, so the
  case tracks which UI context that beat is in, not the wording change - not chased further.

## R07 field wording (tool + measurement + build in flight, 2026-11-28)
- Tool `tools/r07_field.py` (+ `tools/tests/test_r07_field.py`, 12 tests): puts The Reunion 0.7.5
  field wording (`R07_5_pc_patch/BASE/New_Translation/text/Field/NNNN_<scene>.txt`) into an ff7tools
  dump tree. `(unused)` slots keep their blanks, the slot count never changes, PC `#m`/`#cy`/`#xy`
  lines are dropped (they are PC script-instruction attributes, not colors).
- Gates, each leaving the disc's own string in place: scene alignment (strict when the used-slot and
  block counts agree, otherwise pairing on the cast sequence); speaker code on the first drawn line;
  `{CHOICE}` parity; PC residue (`ESC/CTRL/SHIFT/ALT/MOUSE/CLICK/SPACEBAR/F1-12/WASD`, `Ex-Soldier`,
  `Barrett`); fit measured with `ff7text.extent` on the disc's own `WINDOW.BIN` metrics, the disc
  string's widest line and line count being the budget. PC macros fold first (`{AERIS}`->{AERITH},
  `{C}`->〇, `{T}`->△, `{S}`->☐, `{X}`->✕). `--report` writes every decision to TSV;
  `--audit <tree>` re-reads the tree that will be encoded and exits nonzero on any PC leftover.
- R07's colors are inline PS1-compatible macros and ride along: `{WHITE}` 436, `{PURPLE}` 170,
  `{GREEN}` 83, `{CYAN}` 75, `{GRAY}` 56, `{RAINBOW}` 44, `{BLUE}` 42, `{RED}` 34, `{YELLOW}` 32
  across 189 of 697 corpus files.
- Why the count mismatch is not a text problem: a string slot is referenced by a message instruction
  in that scene's script bytecode (the dump header `(ti action 4, ti talk)` *is* that instruction), so
  a PC beat the PS1 script does not have has no instruction to display it, and pairing by position
  shifts every later line onto the wrong trigger. Classifying all 134 mismatched scenes: 98 same cast
  with extra/missing beats, 21 differ in choice structure (interaction really differs), 15 unlike cast
  order. Cast-sequence alignment ports the 1:1 lines and drops the rest; putting the extra beats in
  needs field-script bytecode editing, which ff7tools can read (`unscene`) but not write.
- Disc-1 result with alignment (`work/r07f_d1_report.tsv`): 6,647 strings replaced, 160 already equal,
  3,862 over the fit budget (of the sampled vetoes ~61% are width-only - a 32 px window growth admits
  501 of them - and ~34% need more lines than the window has, which no widening fixes), 119 speaker
  mismatch, 97 choice-count, 167 unencodable (PC-only macros), 3 PC residue, 4 scenes with no corpus.
- Settled consistency conflict: R07 field text writes **Leno** where this disc says **Reno**
  (`chrin_1a`) - same class as the rejected party-name port, settled the same way: `FOLD` rewrites
  `Leno` -> `Reno` and `RESIDUE` vetoes any miss (`docs/names.md`).
- Disc-1 build: `work/field_dumps_d1` = the v1.3.0 colored disc-1 dumps with the wording written
  (460 of 474 scenes, `--audit` clean) -> `ff7tools trans` into `work/field_tree_d1` (no "too wide"
  refusals) -> only the 460 FIELD `.DAT` whose bytes differ from the shipped disc were collected
  (`work/field_changed_d1`, 327 identical) -> `psxkit pack` reported **460 rewritten**, disc still
  315,867 sectors, `fixedc` 0/315,867 -> `work/r07f_qa/r07f_d1.bin/.cue`.
- QA (PCSX-Redux, `tools/routes/disc1-opening.txt` on that disc): exit 0, 8 shots, smoke ok
  (`work/qa_r07f_open_d1`); f009000 renders the station platform clean. **Gap:** no shot in that run
  lands inside a field dialog box, and no same-session control of the v1.3.0 disc was run, so the
  ported wording is verified structurally (member bytes, audit, trans, boot) but not yet *seen*.

## Field wording with wider windows (in progress, disc 1)
- `work/build_field_widen.sh`: FIELD members out of the r07 kernel build -> `tools/r07_field.py
  --widen 32` (8,125 strings ported, 1,478 of them accepted only because the window may grow,
  2,384 refused for needing more drawn lines) -> `ff7tools trans` -> collect -> `psxkit pack` ->
  `fixedc`. FIELD members are copied, not hard-linked: `trans` rewrites them in place.
- `trans` cannot parse 86 of 787 FIELD members (event string-offset table running past the section);
  the vendored copy now reports a skip line instead of aborting mid-build.
- `tools/widen.py` deleted: `trans` rewrites the `WSIZE` operand itself (217 -> 238 px), so a
  separate window-growth patch was redundant. The gate rule is now `growth(old, new) <= 32 px`
  with no extra drawn lines (`tools/r07_field.py:growth`).
- Upstream fixes raised: cebix/ff7tools #6 (skip unparseable field maps), #7 (lzss truncated
  stream / out-of-range references), #8 (ff7text re-encodes single-code kernel commands and 0xe6).

## Handoff - field wording retranslation queue
- Built and QA'd image (no drafted wording): `work/r07f_qa/r07f2_d1.bin` + `.cue`, 463 FIELD
  members rewritten, `fixedc` clean, opening route smoke ok and pixel-identical to the r07 control.
  8,125 strings ported; 2,384 refused for width keep the disc's existing SAC **English** wording -
  nothing left in Japanese by the veto, it only blocks adopting Reunion phrasing.
- Veto queue: `work/draft/wide_all.tsv` (2,384 `!WIDE` rows: map, id, current text, rejected
  wording, status) split into 12 chunks `work/draft/wide_a[a-l]`, 200 rows each. Drafted so far:
  only `wide_aa` -> `work/draft/out_wide_aa.tsv` (200 rows), merged into `work/overrides_d1.tsv`.
- Measured on a scratch dump tree (`work/field_dumps_ovr`, disposable): `200 used drafted
  wording`, too wide 2,384 -> 2,221, so 163 of 200 drafts clear every gate and 37 need another,
  shorter pass. Nothing has been packed with overrides yet.
- Next, in order, **never more than 2 subagents at a time**:
  1. draft the remaining 11 chunks, one chunk per worker, output `work/draft/out_<chunk>.tsv` as
     `map<TAB>id<TAB>wording` (`\n` escapes, leading draw-code line byte-identical, canonical
     names from `docs/names.md`, no helper scripts, no builds or tests in the worker);
  2. `cat work/draft/out_wide_*.tsv > work/overrides_d1.tsv` and re-measure on a fresh scratch
     tree: `cp -a work/color_dumps_d1 work/field_dumps_ovr` then
     `python3 -X utf8 tools/r07_field.py R07_5_pc_patch/BASE/New_Translation/text
     work/field_dumps_ovr --report work/ovr_report.tsv --write --windows
     work/rel_field_d1/FIELD --widen 32 --overrides work/overrides_d1.tsv`;
  3. re-draft the rows still `!WIDE` in `work/ovr_report.tsv`, shorter still;
  4. add `--overrides work/overrides_d1.tsv` to the wording step in `work/build_field_widen.sh`
     and run it, then route-QA; the opening route shows no ported dialog, so a route reaching a
     widened box (`BLIN69_1`, `4SBWY_3`, `ITOWN_I`, `FRCYO`) is still outstanding;
  5. discs 2 and 3 have no field-wording pass at all yet.
- `tools/ff7tools/` is gitignored (third-party, not redistributed): a fresh clone must fetch
  `cebix/ff7tools` at `6bf1fbc` into `tools/ff7tools/` and re-apply the local patches listed in
  its README. The field-map skip patch that the build needs is PR cebix/ff7tools#6 - until it is
  merged, take it from `gdubois/ff7tools` branch `field-map-event-section-skip` (same branch holds
  #7 lzss and #8 ff7text as `lzss-truncated-stream` and `ff7text-kernel-commands`).

## Draft-wording checker and the commit gate (2026-11-28)
- `tools/fitcheck.py` (+ `tools/tests/test_fitcheck.py`, 5 tests) predicts the build's verdict on a
  drafted override without running a build: the same speaker / `{CHOICE}`-count / PC-residue /
  encodability checks and the same growth rule (`ff7text.extent` on the disc's own metrics, the
  `--widen` px allowance only for a slot whose own WSIZE window exists). Parity proved against the
  build's own report: re-measuring `work/draft/out_wide_aa.tsv` through the tool reproduces
  `work/ovr_report.tsv` row for row - 153 accepted, 8 `SAME` (draft echoed the disc line), 37
  `!WIDE`, 2 `!ENCODE` (`{RUFUS}`, `{PRESIDENT SHINRA}`: no PS1 field code, so those two rows can
  only be reworded without the macro). The 163/37 split recorded above measured the budget off the
  queue's own disc column; the tool measures it off the dump tree the build encodes, and one row
  (`5TOWER` 211) differs between the two.
- Reason for the tool: the first chunk's drafter had no measurement loop, so 37 of its 200 drafts
  needed a second pass. A drafter's acceptance test is now that checker's exit code.
- `docs/draft-brief.md`: the drafter's rules - output `work/draft/out_<chunk>.tsv` as
  `map<TAB>id<TAB>wording` with `\n` escapes, codes and macros preserved, PS1-era spellings per
  `docs/names.md`, no PC residue, and the checker command to iterate until exit 0.
- Commit gate installed; it had never been set here. `tools/hooks/pre-commit` with
  `CHECK='PYTHONPATH=psxkit python3 -X utf8 -m pytest -q tools/tests psxkit/tests && python3 -m
  ruff check -q tools psxkit'` (112 tests, 4 s), and `git config core.hooksPath tools/hooks`. It
  also rejects staged disc images/savestates and NUL bytes in `.py`/`.lua`/`.asm` (mangled escapes).
- `{NEW}` height gotcha recorded in `docs/skill-gotchas.md`: `extent` charges a real `\n` as 0xE7
  (line break) but `{NEW}` as 0xE8 (new page, resets the line counter), so a drafted row's height
  budget is the tallest *page*, in 16 px lines, capped at 13.

## Name rule: official spellings everywhere (2026-11-28, user ruling)
- `docs/names.md` rewritten: canonical = the official English names as documented today (Wikipedia
  *Characters of the Final Fantasy VII series*; local copy `work/wiki_ff7_chars.wikitext`). Every one
  of them is already what this disc prints: `kernel/init_name.txt` and `menu/default_name.txt` give
  `Cloud, Barret, Tifa, Aerith, Red XIII, Yuffie, Cait Sith, Vincent, Cid`; the battle name plate is
  `Ex-SOLDIER`. "Use them everywhere" needed no name-table edit - it removed one.
- `tools/r07_field.py`: deleted the `Aerith`->`Aeris` fold, which had been rewriting the official
  name in every accepted override row (the docs claimed the disc printed `Aeris`; no dump does - 0
  hits for `Aeris` across `work/color_dumps_d1/`, `Aerith` in 2 files). Now folds
  `Ex-Soldier`->`Ex-SOLDIER` (previously a whole-row veto, so wording was lost) and vetoes the
  literal `Aeris` next to `Leno`/`Barrett`.
- `tools/tests/test_r07_field.py`: fold keeps `Aerith` and folds `Ex-Soldier`; new residue test that
  `Aeris` never ships. 24 tests pass.
- Drafted wording unaffected: `work/draft/wide_all.tsv` and every `out_wide_*.tsv` contain neither
  literal spelling - party names travel as `{AERITH}` codes rendered from the name table. The next
  rebuild prints `Aerith` where the r07f2 image printed `Aeris`.
- `docs/draft-brief.md` 26-27 flipped (chunks ag onward see the new rule); aa-af need no re-drafting.
- Gotcha recorded in `docs/skill-gotchas.md`: verify a name rule against the dumps and the engine's
  own tables before writing `FOLD`/`RESIDUE`.
- Queue: aa (161/200, 39 left in `wide_aa_fix`), ab, ac, ad, ae, af, ag, ah finished - re-gated after
  the flip, all still `all 200 accepted`. Running: ai, aj. Left: ak, al (200 each) + aa_fix (39).
- Place names: the disc says `Sector N` (58 hits) and `Sector 5 Gate Key` (`kernel/key_item.txt`);
  Reunion writes `District N` (23 queue rows, 0 disc hits). `FOLD` now maps `District`->`Sector`, so
  text and the item/label tables agree. The 22 Midgar signpost rows a worker left `SAME` are the
  disc's own labels either way - no wording lost. If Remake-style `District N` is ever wanted, the 58
  label slots have to be rewritten instead, which is a much bigger job.

## Drafted-text name audit (2026-11-28)
- `tools/namecheck.py` (new): reports drafted tokens this disc never prints, skipping anything `FOLD`
  already rewrites, so a clean run means the drafted wording agrees with the engine's own tables.
  It is a report for a human to read, not a gate. Tests: `tools/tests/test_namecheck.py`.
- Real spelling defects found in the Reunion corpus and folded in `tools/r07_field.py`:
  `Soldier`->`SOLDIER` (disc 108 caps / 3 lowercase, and those 3 are the ability name `Toy Soldiers`),
  `Godot`->`Godo` (`scene/157_enemies.txt` name table + 51 lines), `Varvadoss`->`Varvados`
  (`astage_b` 3 lines), `colour`->`color` (disc `color` 11 / `colour` 0), `Shin-Ra`->`Shinra`
  (disc 498/0; 24 drafted rows had Reunion's hyphen), plus safety folds for corpus forms no drafted
  row uses yet: `Zeng`->`Tseng`, `Yrena`->`Elena`, `Zax`->`Zack`, `Sierra`->`Shera`, `Gusto`->`Gast`,
  `Da Zhao`->`Da-chao` (disc 16/0). All same-width or narrower except `Zeng`->`Tseng` (+1px, no row
  triggers it), so no accepted row's fit changed and no chunk needed re-gating.
- `Nanaki` stays as drafted: 44 dialogue hits on the disc, and Reunion uses it too; `Red XIII` belongs
  to the name table and the code. Not a defect either way.
- namecheck's 7 remaining hits are capitalization only (`clerk`, `Mate`, `professor`, `Board`, `Bye`,
  `awesome`): the disc's all-caps twin is a sign or menu label. Left alone on purpose.
- Chunk `wide_aj` finished: `all 200 accepted` (17 rows stayed `SAME` - the box holds one short line
  with no WSIZE window; 26 rows use the widen allowance, max +31px, which will look wider on screen;
  ~30 rows drop filler or an aside). Running: `wide_ak`, `wide_al`. Left: `wide_aa_fix` (39 rows).

## Field wording merged into the build, disc 1 (2026-11-28)
- 12 drafted chunks (`work/draft/out_wide_aa..al`, `out_wide_aa_fix`) merged by `tools/merge_drafts.py`
  into `work/overrides_d1.tsv`: 2385 rows, 0 refused, 0 queue rows left on the disc's wording. A slot
  drafted twice is printed as a `REPLACES` note; the later file wins; a row outside the queue is fatal.
- `work/build_field_widen.sh` runs the merge and passes `--overrides work/overrides_d1.tsv` to
  `tools/r07_field.py`; the wording pass reports `1 too wide` (`TRNAD_1` 35: the Reunion line is over
  the screen cap, so the disc's own line stays), `0 field strings with PC leftovers`, 469 FIELD members
  changed, packed + `fixedc` 0/315867 -> `work/r07f_qa/r07f2_d1.bin/.cue`. The encode's `too wide`
  warnings went 3 -> 2; both are the disc's own over-wide lines, byte-identical to the base image.
- Gate fix: `tools/r07_field.py:growth` now takes the `--widen` budget and caps the allowed width at
  `SCREEN_MAX = 296` px - the width `ff7tools trans` refuses a string over, whatever the window says;
  `tools/fitcheck.py` inherits it through `growth`. Before the cap the encode logged 3 `too wide`
  warnings (TRNAD_1 35/45/53): 35 now falls back to the disc's own line because the Reunion wording is
  305 px, and 45/53 are the *disc's own* over-wide strings, unchanged from the base image.
- Queue growth: a `FOLD` can make an accepted corpus string too wide, so the drafting queue has to be
  regenerated after any fold change. `delmin2 2` became a veto when `Ex-Soldier`->`Ex-SOLDIER` landed;
  it is now a row in `work/draft/wide_all.tsv`, fixed in `work/draft/fixes.tsv`.
- `work/draft/fixes.tsv` (applied last by the merge): `itown1a 2` `Lightstream`->`Lifestream`
  (`docs/names.md` canonical), `rktmin2 119` the corpus garble `'RUFUSLY' launching materia` ->
  `Rufus's launching materia`, `delmin2 2` one line shortened after the fold pushed it over.
- Not done: the wording pass has only run on disc 1. Discs 2 and 3 keep SAC's field wording until
  their queues are drafted.

## Release rebuild with the field wording - and a kernel-member landmine (2026-11-28)
- The 469 wording `.DAT`s were folded into `work/color_dats/d1` (all 474 FIELD members live there
  flat; the release build collects that folder), so the release images carry color + wording.
- First rebuild used `work/color_tree_d1/INIT/KERNEL.BIN` (22,323 B, sha `09c985a9b2dc`) as the
  `--members` kernel, because `work/r07_ov` had been cleaned. That file is a stale variant: it puts
  SAC's kernel wording back (`Regen`, `Poisona`, `Esuna` instead of `Re-gen`, `Poison Null`,
  `Status Null`) for 874 entries, and `sac_atb` does not notice - it only asserts byte equality of
  what it was handed. `tools/verify_kernel.py` caught it: **806/1680**.
- The correct member is the one the shipped v1.3.0 disc carries (21,917 B, sha `6b8ad6cee2c1`), and the
  documented step reproduces it byte-for-byte: `untrans` of the SAC disc + `r07_kernel --write` +
  `tools/ff7tools/trans` into a scratch tree gives exactly `6b8ad6cee2c1`; `verify_kernel` against the
  QA-pack image (which holds the v1.3.0 member) = **1680/1680**. Rebuild with that member runs
  `sac_atb` -> `verify_kernel` -> `verify_final` -> `fixedc` -> the three deltas + round-trip.
- Related hazard: `trans` writes members **through `cp -al` hardlinks** - encoding into
  `work/kcheck` rewrote `work/field_tree_d2/INIT/KERNEL.BIN` too. The wording build already copies
  `FIELD/` for real before `trans`; the same care applies to any tree you encode into.
- Rule recorded in README: the kernel member must come from the `trans` right after `r07_kernel`,
  never from a cached tree copy, and `verify_kernel`'s `N/1680` line is a gate, not a report.

## v1.3.1 built and verified (2026-11-28)
- Rebuilt with the correct kernel member: `verify_kernel` **1680/1680**, `verify_final` ALL VERIFIED
  (engine, font, damage cap, 474 FIELD maps per disc, from the image), `fixedc` 4 sectors per disc,
  and all three deltas round-trip byte-for-byte back to the published images.
- Disc 1 sha1 `e017d38f4d659b7463c4c495cdaa6847512f9a5e` (delta 6,664,053 B, sha256 `eafb78e3...`);
  discs 2 and 3 unchanged (`e938c2ef...`, `654d7eb6...`) - this release only moves disc 1.
- QA on the shipped disc 1: `tools/routes/disc1-reactor-dialog.txt` -> 38 shots, smoke ok; the
  reactor-approach frame is pixel-identical to the wording-QA build (`work/qa_release_d1` and
  `work/qa_r07f2_dlg`), box text renders inside the widened window, no clipping.
- `dist/release_notes.md` and the README Release table now say v1.3.1. Not published: pushing the
  release is the user's call.

## The wording pass was eating the color port's macros (2026-11-29)
- Audit of the v1.3.1 report: of the 10,398 replaced field strings, **7,039 lost at least one color
  macro** and only 68 gained one - `Obtained a {BLUE}Potion{WHITE}!` -> `Obtained Potion!`,
  `{YELLOW}Wedge{WHITE}` -> `Wedge`. Replacing a string wholesale drops whatever the R06g color port
  had wrapped, so the wording win silently undid part of the shipped color feature.
- Fixed at the write site: `tools/r07_field.py:recolor` re-wraps each span a color macro enclosed in
  the disc's string, and only when that span survives verbatim and occurs exactly once in the
  replacement; anything else stays uncolored rather than guessed. 4 new tests (24 pass in
  `tools/tests/test_r07_field.py`), and the pass summary prints `colors carried from the disc`.
- Re-ran the disc-1 wording pass: every gate count is unchanged (10,055 replaced, 1 too wide, 119
  speaker mismatch, 97 choice-count, 167 unencodable, 1,957 accepted on window growth, 2,385 drafted)
  and it now reports **6,803 colors carried**. The macros are control codes, not glyphs, so no
  measured width moved.
- Same hazard in the kernel wording (`tools/r07_kernel.py`): SAC's `{COLOR NN}` prefixes are absent
  from the shipped v1.3.0/v1.3.1 kernel text (that is why `verify_kernel`'s dumps and the corpus
  differ only in prefixes). Left as is - it predates this pass and is a separate call.

## v1.3.1 rebuilt with the colors carried (2026-11-29)
- `work/build_field_widen.sh` re-ran the wording pass (6,803 colors carried) and re-encoded: 446 of
  474 FIELD members changed against the previous disc. Folded into `work/color_dats/d1` and rebuilt
  all three discs with `--members work/r07_ov` (kernel member sha1 `6b8ad6cee2c1` checked first).
- Gates: `verify_kernel` **1680/1680**, `verify_final` ALL VERIFIED (engine, font, damage cap, 474
  colored FIELD .DAT per disc), `fixedc` 0/0/4 sectors, and all three deltas round-trip byte-for-byte
  (`d1 ok`, `d2 ok`, `d3 ok`).
- Disc 1 sha1 `fb00a019dd6235bc853f3c167698b0a72e0b73f9` (delta 6,667,536 B, sha256 `afb47b92...`).
  Discs 2 and 3 unchanged, and their delta sha256s (`b45c7e19...`, `3a1ae200...`) are byte-identical
  to the previous build, so only disc 1 moved again.
- Width-neutrality measured, not assumed: across 9,890 changed blocks (6,734 of them carrying color
  macros), `ff7text.extent(text) == extent(text with the macros stripped)` for every one.
- `trans` warns on `TRNAD_1` strings 45 and 53 (SAC's own "give the black materia" prompts): those
  strings are byte-identical to the pre-wording dump, so the warning predates the wording pass.
- QA of the shipped disc 1: reactor-dialog route 38 shots, smoke ok; its frames are byte-identical
  to the wording-QA build (39/39 frames), and identical to the pre-color build on that route because
  none of the lines shown there carry a color macro. Color rendering itself was QA'd in v1.2.0/v1.3.0.

## Discs 2 and 3 now carry the field wording too (2026-11-29)
- Measured before drafting anything: SAC ships the *same field wording* on all three discs - 471 of
  474 extracted field texts are byte-identical across `work/color_dumps_d1/d2/d3`, while 469 of 474
  FIELD `.DAT` members differ per disc (the non-text parts). So `work/overrides_d1.tsv` applies
  verbatim to discs 2 and 3 and no new drafting was needed.
- `tools/field_wording.sh` takes a disc now: `bash tools/field_wording.sh 1|2|3 [DRAFT.tsv ...]`.
  README's reproduction block runs it for all three.
- Discs 2 and 3 reproduce disc 1's counts exactly: 10,055 strings replaced, 616 already equal, 1,957
  accepted only because a window may grow, 2,385 drafted rows reused, 6,803 colors carried, and the
  same refusals (1 too wide, 119 speaker mismatch, 97 choice-count, 167 unencodable, 16 empty corpus
  blocks, 4 maps with no corpus). 469 FIELD members changed per disc, folded into
  `work/color_dats/d2` and `work/color_dats/d3`.
- `trans` on those discs warns only on `TRNAD_1` strings 45 and 53 - the SAC-owned pair that already
  fails on the un-worded disc - so the wording pass introduces no new too-wide string.
- The kernel wording was already shared (`INIT/KERNEL.BIN` is the same file on every SAC disc);
  `verify_kernel` now runs against all three finished images and reports **1680/1680** on each.

### Gates and release facts for that rebuild
- `verify_kernel` runs per disc now: **1680/1680** on each of the three finished images.
- New gate `tools/verify_field_text.py`: `untrans` each finished image, then compare the decoded FIELD
  text with the wording the build was fed (`work/field_dumps_dN`), case-insensitive, with color
  macros, curly quotes and line breaks normalized. Result: **474/474 maps on every disc, 0 missing,
  0 texts differ.** `verify_final` already pins member bytes, so this gate is specifically about the
  codec keeping the wording, which byte equality alone cannot show.
- Images after `fixedc` (4 sectors/disc re-normalized): d1 `fb00a019dd6235bc853f3c167698b0a72e0b73f9`
  (unchanged from v1.3.1's QA'd disc), d2 `db7ab819c311a37151de59a0fbb51daa311df312`,
  d3 `a927738e6ba4a2bd89bd530ccaee183ec41069be`. Deltas 6,667,536 / 6,667,336 / 6,667,090 B; each
  round-trips byte-for-byte (`d1 ok d2 ok d3 ok`).
- The new `.bin` byte sizes (742,883,904 / 728,106,288 / 656,349,120) are 15 sectors smaller than the
  v1.2.0 images (742,919,184 / 728,141,568 / 656,384,400): the pack's padding region follows the member
  sizes, and the R07 wording is shorter than what SAC carried. README's table now holds the new sizes.
- Discs 2 and 3 boot clean in PCSX-Redux (15 s, final frame has content). No scripted route reaches
  their field scenes, so their wording is proven only at the image level; on-screen QA of disc 2/3
  scenes still needs a save state or memory card from the user's playthrough.
- README's reproduce block now runs `tools/field_wording.sh` for 1, 2 and 3, `verify_kernel` for all
  three images, and the new text gate. The cross-disc fact is in `docs/skill-gotchas.md` and was
  promoted to the skill's `references/platform-ps1.md`.

## The color-coverage fix and v1.4.0 (2026-12-06)

- User playtest of the v1.3.1 set-A images: "the name of the speaker is often white". Audit
  (`work/color-audit.md`, findings F1-F10): not a build loss - the image carries every macro it was
  fed - the port itself was incomplete. Colorport pass 1 only paired strings inside one map, so any
  R06g label whose partner lived on another map never got colored.
- Fix: a second colorport pass (cross-map action-label pairs, lone color codes matched by content),
  `tools/colorport.py` + tests. Disc 1: colored first lines 5,554 -> 6,007, plain white speaker names
  374 -> 32, and those 32 are white in R06g itself (audit F5/F9), not misses. Pools:
  `work/colorfix_dats` (set A), then the wording pass re-run on the pass-2 dumps and folded into
  `work/colorfix_r07_dats` (set B, 787 FIELD members per disc) by `work/build_setB_colorfix.sh`.
- Wording pass on the fixed colors, per disc: 476 maps reworded, 10,185 strings replaced (620 already
  equal), 2,385 drafted rows reused, 6,969 color macros carried (v1.3.1 carried 6,803). The
  v1.3.1 summary's "1,957 accepted on window growth" is not reproducible from this chain - it read
  window geometry out of the then-shipped disc, this one out of the color-fix tree. What the gates
  prove is image-equals-fed (`verify_field_text`) and delta-round-trip.
- Gates after the rebuild, both sets: `verify_kernel` set B 1680/1680 on all three discs;
  `verify_final` ALL VERIFIED (set B 787 members, set A 482); `verify_field_text` 482 fed maps per
  disc, 0 differ; `fixedc` 4 sectors per set-B disc, 0 on set A (already normalized); six deltas
  rebuilt and every one round-trips byte-for-byte; `check_release` 0 mismatches against the README
  and release-notes tables; pytest 135 + ruff + mypy green.
- `tools/check_release.py` bug found by this run: the round-trip base glob wanted `[Disc N].bin`
  while `prepare_inputs.py` writes `(Disc N).bin`, so "round-trips ok" could never print for the
  bases. Fixed to accept either; the six round-trips above are the first real ones.
- Headless visual gate is empty by construction: the reactor-dialog route on the new set-A image
  (`work/color-audit/setA_fixed2`, 344 shots) contains no field dialog box - every blue frame is the
  battle menu. The name-color gate stays the user's playtest; the data-level gates above are what CI
  can hold.
- v1.4.0 published: both sets rebuilt, README and `dist/release_notes.md` carry the new tables,
  `dist/SHA256SUMS` covers the set-B deltas and images. Set A is no longer byte-identical to v1.2.0.

## read_extent: one read per file (2026-12-07)

- The d3 file-level diff that stalled `tools/img_diff.py` three times (audit F11) was not I/O:
  `psxkit.iso.read_extent` grew its result with `out += chunk`, quadratic in file size, so one large
  extent cost minutes of memcpy and a full-disc pass never finished. psxkit `c80c029` (submodule,
  pushed) reads the contiguous raw span once and slices at the 2352-byte sector stride, same
  short-read-at-EOF semantics; `patches.py` already used `bytearray`, untouched.
- Proof: `img_diff` on the disc-3 pair straight from `/mnt/d`: >1 h (three budgets) -> 27.4 s, same
  diff set (4 non-FIELD members + FIELD only, 2904 identical). pytest 135 + ruff green after the
  change; parent bumps the submodule pointer with this entry.

## Tool improvements: macro gate, merged sums, set-B script in the repo (2026-12-07)

- `verify_field_text` now compares the color macros per map as a multiset (Counter equality), on top
  of the word-token compare: v1.3.1 shipped white speaker names *past* this gate because it stripped
  macros before comparing. Measured before enabling: 0 mismatches across all 1,446 v1.4.0 maps, so
  the gate arms clean; a lost or swapped color now fails it even when every word survives.
- `release_patch` merges SHA256SUMS across runs instead of overwriting: one file can cover both
  patch sets (set A deltas previously had no checksum-file entry at all).
- `tools/build_setB_colorfix.sh`: promoted from gitignored `work/` into the repo so the set-B chain
  is reproducible from a fresh clone; the hardcoded absolute `cd` became the script's own repo root.
- README reproduce block and the AGENTS.md build line now describe the v1.4.0 chain (colorfix pools,
  set-A build line, set B via the promoted script); the old `color_dats` + `field_wording.sh` flow
  described a set no release uses any more.
- No further gate-performance work: after the read_extent fix a full `verify_final` set-A run is
  25 s (it was ~45 min before), `verify_field_text` ~3 min, `check_release` ~35 s.
- `check_release --roundtrip` compared 700 MB pairs with `filecmp.cmp`, whose small chunks are
  latency-bound on drvfs: ~9 min per delta, six would outrun any budget (an earlier run died after
  two). Replaced with a 16 MiB-block compare (`same_bytes`): the whole round-trip is 3 m 0 s and all
  six deltas round-trip ok; `--github v1.4.0` 0 mismatches against the published tag.

## CTB Wait: the merged module never ran, and the fix is blocked (2026-12-07)

The user's playtest said Wait "does not feel fully implemented" (menu open, time still flows). The
code-level audit (138 patch sites present) could not explain that, so this was answered at runtime
with `tools/skill.py` emu runs of the opening-battle route plus `work/qa_ctbwait/probe6.lua`, which
logs the gate table at 0xA3888 every frame from 16000 on. Eight boot variants (`work/qa_fixv*`):

| variant | YAMADA battle pair | member at pair lba | dir record | outcome |
| --- | --- | --- | --- | --- |
| canary | old (17586) | tree @315788 | canary @315788 | sac gate in RAM: the directory is not the load path |
| V1 | 315788 | tree | 315788 | stall before the table appears; VRAM garbage at 17900 |
| V2 | 315788 | zlib-sac | 315788 | same stall: content-independent |
| V5 | 315788 | tree + 512 raw-zero pad sectors | 315788 | same stall: the pad sectors are not valid MODE2 |
| V4b | 270000 | tree | 270000 | tree gate loads at F17876, then black screen, emulator blocked (27 s CPU in 330 s) |
| V6 | 280000 | tree | 280000 | same: load, then black stall |
| V8 | 280000 | SAC's own bytes | 280000 | loads and plays to the end in 59 s: relocation itself is harmless |

Read together:

- The engine resolves BATTLE.X by the (lba, size) pairs in `INIT/YAMADA.BIN`, absolute LBA, ignoring
  the ISO directory (canary row). Every image we ship still carries the pre-pack pair
  (17586, 123541) while the directory moved the member to 315788: **the merged CTB module has never
  been executed by any image we shipped**, which is exactly the user's symptom. The same staleness
  hits `INIT/WINDOW.BIN` (613, 12842) and `INIT/KERNEL.BIN` (620, 21457): the three stale pairs are
  exactly the three members the pack moved or resized.
- A member at the disc tail (315788, ~15 sectors from EOF) stalls the load before the table appears;
  the same bytes mid-disc load fine. Raw-zero padding does not help (V5): the pad sectors are not
  valid MODE2, so a read-ahead crossing the file end still dies. A valid-sector margin past the last
  member is untested but is the only consistent reading of V1/V2/V5 vs V4b/V6/V8.
- When the tree module does load, the game black-stalls at the first battle. V8 proves the placement
  is innocent, so **the merged module's code is broken on the SAC base** - and it never mattered
  before because nothing ever executed it. The 371-byte merge-reference risk (status.md) is a
  candidate cause; unproven.
- Consequence for the release: syncing the pairs is necessary but not sufficient - syncing BATTLE
  today would turn "Wait absent" into "battle stalls". The module merge needs re-derivation against
  the SAC base (the 371-byte sites plus whatever the black stall points at) before any image is
  rebuilt with synced pairs.

Tooling that landed with this finding (no image rebuilt):

- `psxkit.iso.yamada_sync(outpath, base_binpath)` rewrites the pairs to track the directory;
  `iso.pack` calls it, so a repack can no longer leave a stale pointer. Tests:
  `test_yamada_sync_repoints_a_relocated_member`, `test_pack_syncs_yamada_after_a_resize`.
- `tools/verify_final.py` gained `check_yamada`: every nonzero pair must match a directory member.
  Demonstrated both ways on disc 1: the shipped v1.4.0 image raises with exactly the three stale
  pairs; a copy run through `yamada_sync` passes. The published v1.4.0 images therefore fail this
  gate by design until the module fix lands and they are rebuilt.
## v1.5.0: the pack fix is right; the rebuilt images still stall on the merged module (2026-12-08)
- Tooling landed: `psxkit.iso.pack` patches the directory records the PVD-rooted walk reaches (the
  `live` map, regression `test_pack_patches_the_walk_record_not_a_stale_duplicate`), counts a
  same-size rewrite's own old extent as free (`slot_room`'s `own`,
  `test_pack_keeps_same_size_rewrites_off_the_free_runs`) and keeps the YAMADA pairs tracking the
  directory (`10c416f`). `tools/sac_atb.py` reads only `*Disc *.bin` inputs - stray tmp copies in
  the input dir had broken a build. `verify_final` gates the yamada pairs; the field-text gate
  compares color macros per map.
- Both sets rebuilt on the fixed pack; every image gate green: `verify_kernel` 1680/1680 x3,
  `verify_final` ALL VERIFIED (yamada gate included - the one v1.4.0 fails by design), FIELD TEXT
  GATE ok, `fixedc` 4 sectors per disc.
- QA verdict (`work/qa_v15a`, `work/qa_v15b`; opening-battle route, probe6 gate hook, shots every
  500 frames): on both sets' disc 1 the merged module's gate table loads at F17839 - then the
  screen goes one flat colour and the emulator stops advancing frames at all (set B: >5 min at 0%
  CPU; f016000-f017500 are dialog and walking, f018000 black). The V8 control (relocated SAC
  bytes) plays to the end in 59 s on the same harness. The stall is therefore in the merged
  module's bytes on the SAC base - not the placement, not the pairs, not the headers. The
  2026-12-07 conclusion stands, now with a reproducible signature.
- Decision: the rebuilt images are not released. `dist/` keeps the v1.4.0 deltas; v1.5.0 is a
  tooling and documentation release. No CTB Wait image ships until the merge is re-derived
  against SAC; until then the shipped images keep the merged module unloaded (stale pair), which
  is wrong but playable.
- Harness notes: the PCSX-Redux AppImage needs FUSE and exits 127 on WSL without it - QA runs use
  the extracted `tools/pcsx/squashfs-root/usr/bin/pcsx-redux`; probes run on an idle CPU (a
  concurrent rebuild chain starved the first probe to ~55 fps and its wall timeout fired
  mid-battle).
- The rebuilt images live in `work/rebuilt_v15_hold/` as stall evidence; the canonical directories
  were restored from the published deltas and match the README tables sha1-for-sha1. After
  publishing, `check_release --roundtrip` and `--github v1.5.0`: 6 images, 6 deltas, 0 mismatches.

## Re-deriving the CTB merge against SAC (2026-12-08)
- Scattered-hunk classification (mod vs retail, below the pool, outside the mod block
  0x3000-0x3A00 and the three relocated table regions): 592 hunks / 992 B. Half are no-ops -
  sac already carries the mod's bytes there (0x0da28-0x0dab2, 0x09334, 0x22f3c/4c, 0x432xx,
  0x531xx strings). The rest split into layout tables (0x47d50-0x48d70: 16-bit code-offset
  table with sac = retail-0xb and mod = retail+0x70; plus 0x13d50, 0x1b81c/0x1b86c and the
  mod-filled slots 0x48d78-0x48df5, 0x4f5a8) and six semantic candidates (0x028cc, 0x0c03c,
  0x0ea04/0x0ea14/0x0ea1a, 0x22fa4).
- Why `hooks` stalled: it stamped exactly those scattered pointer hunks with mod-layout values
  on top of sac's table layout (the three skipped regions were not the stall).
- Why a per-site rebase is infeasible: the sac-vs-mod shift is not uniform - sac = mod-0x7B does
  not hold at the 0x47d50 table targets - so mod-layout offsets cannot be translated by a
  constant, and the table targets would each need their own fixup.
- Remaining candidates: `fullmod` (the author's module as-is: self-consistent mod layout;
  documented cost = SAC's 601-byte battle-log pool reverts to retail-era wording, and SAC's
  battle bugfix block ~0x414A4 plus the table zeros 0x527D8-0x52970 are lost) vs `codeonly`
  (plays to the end, but its wait wiring and its cross-block call targets are unproven on the
  sac layout). `ctbbelow` is out: the mod's string table points at mod-layout pool offsets, so
  sac's pool above the pool would render garbled.
- Decisive test: menu-hold route (open the command menu, then 6000 frames with no input) under
  a RAM chunk-hash probe (24 x 32 KiB chunks, FNV-1a over u32 words, logged every 60 frames):
  flowing battle time keeps chunks changing, wait-on freezes them while the menu is open.
  Control = the published v1.4.0 set-A disc 1 on the same route. `fullmod` rule added to
  `work/probe_merge.py`; probe = `work/probe_wait.lua`, route = `work/route_wait_hold.txt`.

## The CTB wait verdict (2026-12-08)
- Question from the user playtest (with the in-game ATB mode set to Wait): the command menu open,
  battle time keeps flowing; only submenus pause. Provenance first: the shipped v1.4.0/v1.5.0
  images never load the CTB module (stale pair, entry above), so what the playtest saw is SAC
  native behaviour, not a module regression.
- Harness, now shipped under `tools/qa/`: `probe_merge.py` (engine rules `current`, `mirror`,
  `codeonly`, `hooks`, `fullmod`; packs disc 1 into `work/<out>.bin`), `probe_wait.lua` (FNV-1a
  over u32 words of 24 x 32 KiB RAM chunks plus the gate-table words at 0xA3888, logged every 60
  frames) and `route_menu_hold.txt` (opening, the `4000 up` and `3000 up` walks, then 6000 frames
  with no input, then a short tail).
- Battle-load stall matrix on the QA emulator (extracted PCSX-Redux AppImage on WSL2, canonical
  route `tools/routes/disc1-opening-battle.txt`): vanilla SAC base completes (54 s, final yes) and
  renders battle and menu; the merged rebuild (engine `85f6ed0886b6`) black-stalls at the first
  battle (probe log frozen at F18000, the v15a/b evidence); `fullmod` (the author's module as-is,
  engine `33be9a93a8a7`) stalls at the same point (log frozen at F18060, 900 s timeout, exit 124);
  `codeonly` (engine `8513431952cf`, pause gate present at 0x3868) completes (73 s) and renders
  the battle identically to vanilla.
- Menu-hold verdict: with the command menu open at battle start, `codeonly` and the vanilla
  control both flow through the whole 6000-frame hold - codeonly HP 261/302 at f021000, 217/302 at
  f023000, 173/302 at f025500 with enemy attacks, cursor highlight and LIMIT gauge moving under no
  input; vanilla takes a Machine Gun Fire at f023000 with the menu open. The pause gate never
  fires on the sac layout: `codeonly`'s wait wiring is inert, the 2026-12-07 suspicion now proven
  on screen.
- Route archaeology, recorded so the next probe does not repeat it: the encounter triggers on the
  post-walk `3000 up` walk, not on any circle input; the command menu auto-opens at battle start;
  a hold route that stops after the fourth or fifth post-walk input never reaches the battle at
  all (every shot is the alley), which initially read as "frozen".
- Chunk hashes alone do not decide freeze: the same ambient chunk set ({01,09,0a,0c,0e,0f,12,13})
  changes during title, field and frozen-or-flowing battle alike; the shots (HP, cursor, enemy
  poses) are the verdict.
- Decision: v1.6.0 ships no image. A CTB Wait image needs either (a) a user playtest of a
  module-loaded candidate on hardware the battle-load stall does not hit - if it stalls there too,
  `merged` and `fullmod` are dead on every machine - or (b) RE that wires the pause gate into the
  sac layout (call sites are scattered hunks; a per-site rebase is infeasible, entry above). The
  shipped images stay at the module-unloaded v1.5.0 state.
- Gap found on the way: `docs/re/atb.md` is referenced by `tools/sac_atb.py`, `tools/retail_ctb.py`
  and `tools/dmgcap.py` but is not in the repository; the sha1 pins and rule names inside those
  tools are the surviving documentation.

## The wait gate is dead code; the confound was the mode byte (2026-12-08, later)
- The harness boots with no memory card, so the ATB mode halfword at 0x800F7DAA stays 0x0000:
  every hold verdict before this day ran outside Wait mode. `tools/qa/probe_wait.lua` now forces
  mode=2 every frame after F6000; the logs show the stick (`mode=0002` for the whole battle).
- With Wait forced, `codeonly` (engine `8513431952cf`, gate present at 0x3868) still flows through
  the whole 6000-frame menu-open hold (`work/qa_w_code`), same ambient chunk set as the vanilla
  control (`work/qa_w_base`): the gate does not fire even in Wait. The earlier "inert" verdict was
  right, for a stronger reason than suspected.
- Caller scan, whole disc tree (`work/sac_tree_d1`): no `j`/`jal` word targeting [0x3800,0x3900),
  no absolute word 0x800A3868, no `ori reg,reg,0x3868` in sac, retail or the module itself. The
  pause-check subroutine is unreachable dead code on every engine, SAC layout included.
- The 21 code sites reading the menu halfword at 0x800F3896 (`lh` imm 0x3896, 0x3880..0x41108) all
  see 0x8d09 in field and battle alike: 0x3896 is not the live menu-state address on this layout.
  The live submenu-pause mechanism reads something else; RE of that mechanism is the open task.
- Withdrawn releases: the user deleted the v1.5.0 and v1.6.0 tags and releases on 2026-12-08 -
  they shipped no fix. The published assets remain v1.4.0.

## The gate is called; the "dead code" verdict was an endianness artifact (2026-12-08, later)
- Every `.X` member on these discs is a gzip container (`[8:]` gunzips to the 342,188 B engine),
  and the engine's code words are **little-endian** in both file and RAM (PS1 native). Big-endian
  tools silently produce garbage here: capstone needs `CS_MODE_LITTLE_ENDIAN`, and any word scan
  must unpack `<I`. The 2026-12-08 "the pause-check subroutine is unreachable dead code" verdict
  came from a big-endian scan and is withdrawn.
- Little-endian-aware caller scan (`j`/`jal` words into [0x3828,0x3900)): offset 0x3948 holds
  `jal 0x800A3828` in sac, retail, the CTBplus module and the merged engine alike (plus a JAL into
  0x38FC at 0x39418). The gate function runs; it is not dead.
- Caller (0x38FC): sets bit0 of the halfword at 0x800F7DE8, calls the gate, branches to the hold
  path at 0x800A3BE8 when the gate returns nonzero.
- The gate (module bytes at 0x3868, which the merge writes over SAC/retail-identical native code):
  returns 1 when mode@0x800F7DAA == 2 and the menu halfword@0x800F3896 >= 0 and not
  (submenu@0x8015248E == menu|7), or through its timer term (`0x800F39E4`, `0x801083D0&3`).
  The native code it replaced: mode==2 and menu < 28 -> jump table at 0x800A01B0[menu], 28 entries
  pointing at 0x38AC or 0x38B0 (sac == retail there, byte for byte).
- `work/qa_w2d` state labels were wrong and its log columns read the wrong offsets: f021000 is the
  menu **closed** (menu halfword 1) and f024000 the **main menu open** (0); the old probe forced
  Wait at 0x80003ED5 instead of 0x800F7DAA, so its `mode=0002` column was its own write. The
  menu halfword at 0x800F3896 is a live runtime variable (1 closed / 0 main-menu-open in those
  dumps), so the earlier "0x8d09 everywhere" reading was also offset confusion.
- Merged-engine reconstruction verified: the shipped image's engine == SAC bytes with the module
  delta below POOL 0x532F4 applied (sha1 85f6ed0886b6), loaded at 0x800A0000. The qa_w2d RAM copy
  differs from it in ~1.8 KB whose bytes equal SAC's, i.e. that run executed a gate-free build;
  verdicts drawn from qa_w2d say nothing about the shipped image.

## Correction: w39 did not reproduce the bug; the menu was closed the whole window (2026-12-08, evening)
- The earlier same-day note ("w39 reproduced: time flows with the menu open") was wrong. The menu
  halfword at 0x800F3896 reads 1 = closed and 0 = main menu open (confirmed by `work/qa_w32`, which
  logs 3896=1 at f22000 then 3896=0 at f27300). w39 logged `menu=1` for its entire f20000-f26000
  window, so the menu was CLOSED the whole time; "chunks 02/03 changing" was the battle clock
  running with no menu open, which is correct native behaviour, not the defect. The route's menu
  input (the `12 cross` hold) lands at ~f26880, after w39's sampling window ended. w39 proves
  nothing about the menu-open pause.
- What w32 does show (the one run that sampled across the menu opening): 3896 goes 1 (closed) ->
  0 (main menu open, f27300) -> 65535 (f27900) -> 1 (f28400). So 0x3896 is a live menu-state word
  on this layout, and the "constant 0x8d09 / dead address" readings were probes that never reached
  battle or read the wrong offset.
- `work/qa_w40` (the `current`/merged image, sha1 85f6ed0886b6, carrying the module's gate bytes at
  0x3868): black-stalls at the first battle load on the QA emulator - zero frames logged. The merged
  image cannot be verified here; matches the `fullmod` stall, so the cause is the module on SAC's
  battle assets, not the merge.
- Gate code comparison (little-endian, capstone): SAC and R06g retail carry byte-identical native
  gate code at 0x3868 (mode==2 and menu<28 -> jump table 0x800A01B0[menu]); the CTBplus module
  rewrites it from 0x3888 (bltz + the 0x8015248E submenu check -> return 1 on any open menu). The
  merge delivers the module's gate bytes into the image (current[0x3888] == ctb[0x3888], !=
  sac[0x3888]), so production carries the "pause on any menu" gate - but it stalls before it runs.
- Next: `work/qa_w43` samples chunks AND the menu word every 15 frames across f25000-f31500 on the
  waitfix image, to capture the menu-open period and see whether the battle clock freezes while
  3896==0. That is the actual reproduction test.

## w43: the clock never freezes in any menu state; native pause-table mapped (2026-12-08, late)
- `work/qa_w43` (waitfix image, chunks + menu word every 15 frames across f25000-f31500) captured
  the menu-open period for the first time: menu goes 1 -> 0 at f27180, 0 -> 65535 at f27795,
  65535 -> 1 at f28305. Across the whole run, 433 of 434 samples show chunks 01/02/03 changing
  (the one empty sample is the first, with no previous). The battle clock never freezes - not while
  the menu is open (menu=0), not in the 65535 state, not when closed. So on the waitfix image the
  table retarget produces no observable pause in any menu state.
- Native Wait-mode jump table at 0x800A01B0 (28 entries, little-endian), target 0x800A38AC = the
  pause stub (`ori $s0,1` then OR the summon result), 0x800A38B0 = the no-pause stub (`jal` the
  summon check, $s0 stays 0). PAUSE ids: 0, 4, 5, 6, 7, 8, 24, 26, 27. No-pause ids: 1, 2, 3,
  9-23, 25. The user's report (main menu flows, target-select submenu pauses) matches: the main
  command menu is a no-pause id (waitfix assumed 1) and target-select is a PAUSE id.
- Tension to resolve: menu=0 is itself a PAUSE id, yet w43's clock flowed during menu=0. Either the
  gate is not consulted on this layout, the gate's return value does not stop the clock, or the
  chunk-01/02/03 hash is not a clean battle-clock signal (it may include always-animating state).
- Decisive test running: `work/probe_gateforce.bin` patches the gate so that whenever mode==2 it
  jumps straight to the pause stub (0x387C := `j 0x800A38AC`, engine sha1 3267b5451920). `work/
  qa_w44` runs the same hold-open probe on it. If the chunks freeze, the gate does control the
  clock and the waitfix targeted the wrong menu id; if they still flow, the gate is not the pause
  mechanism on this layout and the real one must be found by RE.

## v1.5.0: the CTB Wait fix - root cause, verification, integration (2026-12-08, late; v1.5.0 reuses the number of a withdrawn tooling-only release)
- The user's playtest (2026-12-07): ATB mode = Wait, but the main command menu left the battle
  clock running (enemies kept acting); submenus paused. Root cause found in RE, and it is not in
  the CTBplus module: SAC's native Wait-mode pause is a 28-entry jump table at BATTLE.X file
  0x1B0 (guest 0x800A01B0), consulted only when ATB mode@0x800F7DAA==2 and menu-index<28.
  Entry -> 0x800A38AC = pause stub (`ori $s0,1`); entry -> 0x800A38B0 = no-pause stub. The main
  command menu is menu-index 1, which SAC points at the no-pause stub - that is the bug.
  Submenus carry pause ids, which is why target-select already paused (user-confirmed).
- Evidence (headless, shot-based, `tools/qa/`): the gateforce control (gate patched to jump
  straight to the pause stub whenever mode==2; `work/qa_gf1`) holds the clock 123/123 PAUSED with
  the menu open and a byte-identical window across f26000->f31000 - the native pause mechanism
  works, the routing was missing. The vanilla SAC control (`work/qa_van1`): 153/153 FLOW, HP
  269->92 across the menu-open window - the bug reproduces. The fix (`work/qa_wf1`, probe
  `tools/qa/probe_wait.lua`, route `tools/qa/route_menu_hold.txt`): menu-open hold f19000->f26000
  with the HP-digit band static (0 px across the window, probe `pause=0001`, the gauge's own
  label reads WAIT); the menu-closed stretch flows (label TIME); resume-on-close releases the
  latch (f26640) and re-latches on reopen (f27120).
- Wrong turns, kept so they are not retried: (1) a `menupause` rule keyed off 0x800F3894 - that
  word is not a clean menu-open indicator (the run `work/qa_mp1` diverged and froze in a
  non-menu state); (2) the w43 "clock never freezes" reading - its chunk band included the
  blinking LIMIT gauge and the menu cursor (false FLOW on a frozen clock) and its menu-halfword
  polarity was inverted; the corrected probe reads 0x800F3896 as 1 = menu open, 0/FFFF = closed.
  `tools/qa/flow_check.py` takes the HP-digit band `--band 112,174,180,194` for exactly this
  reason, and `--expect-paused/--expect-flow` turn the verdict into a gate.
- The CTBplus whole-module merge is retired: it black-stalls at the first battle load on SAC's
  battle assets (the `fullmod`/`current` lineage, `work/qa_w40`), and in the shipped v1.4.0
  images it never loaded at all (stale pair), so the playtest saw SAC native behaviour. The fix
  is one word in SAC's own engine: Wait-mode table entry 1 (file 0x1B4) 0x800A38B0 -> 0x800A38AC,
  asserted before writing. All three discs carry the same no-pause word at 0x1B4; disc 3's engine
  otherwise differs from discs 1/2 upstream in SAC itself (SAC engine sha1 857e3d1c31d0 vs
  92970ea71a6b, container 129,678 B vs 129,603 B).
- Integration: `tools/sac_atb.py` patches the engine in place - the module merge, the
  `work/atb_module` input and the ALT_GATE asserts are gone; release stems renamed
  "... + CTB Wait fix + ..." so the disc names state the fix. `tools/verify_final.py` proves the
  on-disc engine equals SAC + the retarget and prints the diff offsets. `tools/qa/flow_check.py`
  (+ `tools/tests/test_flow_check.py`) is the tested verdict tool; `tools/qa/` keeps the probes
  and routes the RE used. Old-stem images are deleted from the output folders so the `*[Disc N]`
  globs match exactly one image per disc again.
- Shipped-image QA (both sets, disc 1, on the fixedc'd release images): the menu-hold route runs
 clean (`work/qa_relb1`, `work/qa_rela1`): all 11 shot pairs PAUSED across f19200-f25800 while the
 probe reads `menu=0001 mode=0002` - command menu open, Wait mode - on every logged frame, and
 smoke ok. The fix is proven in the shipped bytes, not only the test build.
- Why the shipped engine sha1s split d1/d2 from d3: the SAC bases themselves differ there.
  d1/d2 carry a byte-identical SAC engine (92970ea71a6b); d3's SAC engine (857e3d1c31d0) is
  the same 342,188 B but differs in 75 bytes in two regions (0x48d78-0x48df5, 0x4f5a8-0x4f5ae):
  d3 fills a small battle-data table (offset/size records) that d1/d2 leave zeroed - disc-3
  content, upstream in SAC, not something our build introduces. All three SAC bases carry the
  same buggy word 0x800a38b0 at 0x1b4 and the fix is the same one word on each, so every image
  is "its own SAC + 0x1b4" and verify_final prints exactly that offset per disc.
- User playtest (2026-12-08, SAC set, disc 1): the Wait fix holds in real play - the pending
  on-screen verdict on the fix is received (disc 1; discs 2/3 remain image-level only).
- Published v1.5.0 (tag + release on the renumber commit; the v1.7.0 release/tag deleted at
  the user's request); `check_release --github v1.5.0`: 0 mismatches. Post-publish two-axis
  review (since v1.4.0) found and fixed: the repro gap (fixedc now covers set A in README
  and AGENTS.md), a work/ citation in sac_atb.py, missing flow_check docstrings, an unclosed
  handle in build_setB_colorfix.sh, check_yamada passing silently on a missing YAMADA.BIN
  (now raises; verify_final re-run: ALL VERIFIED), superseded markers on the wrong-offset
  probes and field_wording.sh, and probe_merge.py's waitfix rule no longer needs the
  retired CTBplus inputs.

## Audit: what retiring CTBplus dropped besides ATB behaviour (2026-12-08)
- The user asked whether CTBplus's non-ATB bugfixes were integrated. Its only documented
  non-ATB content is the DMB damage-cap family (this log, "Damage cap" section): the BATTLE.X
  half (`ori` 32000 at 0xc03c, feeding RAM 0x800f5e74) plus the "ATB tables 0x2221/0x2222" note
  (bytes 0x2218-0x2228 are identical across SAC/CTBplus/R06g - not a differentiator), and the
  BATINI.X half (the two-instruction per-entity limit store at 0x1994/0x1998). The battle-log
  pool rewrite it also carried was a regression (it reverted SAC's translated names); retiring
  the module with it was a gain, not a loss.
- Shipped state, re-derived from the bytes: every image carries the BATINI half (`verify_final`).
  BATTLE.X is SAC + the 0x1b4 word only, so 0xc03c stays SAC's 9999 - direct word compare:
  SAC 0x270f (9999), CTBplus 0x7d00 (32000), R06g/retail 0xfde8 (65000).
- The missing half is a non-binding default, not the cap itself: retail/R06g runs 65000 at
  0xc03c yet retails cap at 9999, so the per-entity BATINI limit (the slot the cap QA calls "the
  per-entity limit BATINI stores", RAM 0x800f5e76; read at 0x09e10/0x0a3f0/0xc024) is the
  effective limit, and the 0xc03c default (RAM 0x800f5e74; read at 0x09e1c/0xc030) never binds
  while BATINI stores one. Matches the build-time conclusion ("the only USA-side work left is
  the 4-byte BATINI edit") and the cap-8 causal QA (the engine tracks the BATINI value: 8 vs
  32000 in RAM).
- Residual, unchanged since the cap QA: no in-game hit above 9999 was ever observed, so 5-digit
  damage rendering is verified statically only (USA retail already carries 5-digit display
  constants at 5 of SymphoniC's 6 `lbu` sites). A playtest landing a >9999 hit, or a
  forced-damage QA image, would close it empirically.
- No code change: adding the BATTLE.X default word "just in case" would break the documented
  "SAC + exactly the 0x1b4 word" invariant for a value the evidence says never binds.

## v1.6.0: the ATB port - the timer/Haste hunk (2026-12-09)
- The user asked to port as much of RoSoDude's "Comprehensive ATB Enhancement" / CTB Wait Plus as
  lands cleanly on SAC, concerned the game would not be enjoyable or might break without Haste 1.5x
  + Battle-Speed timer scaling. Triage `work/atb_triage.py` (local; classifies every module hunk as
  retail/SAC/module) found exactly one cleanly-portable hunk: the timer/Haste hunk at BATTLE.X
  0xEA04.
- The hunk (28 bytes at 0xEA04; the rewritten words sit in the 0xE9F8..0xEA20 block, at
  0xEA04/14/18/1C) is self-contained register arithmetic that reads only the status word and the
  global Battle Speed modifier ($0x800F7DA6, loaded by the unchanged `lhu` at 0xE9F8) - no layout
  tables, no pointers. It gives Haste a 1.5x (not 2x) timer speedup and scales the Death Sentence /
  Slow-numb timers with Battle Speed (4x / 1.34x / 0.79x on the three settings), aligning them with
  all other battle timers. Source: the mod's ATB_enhanced.asm, "Scale Death Sentence/Slow-numb with
  Battle Speed, nerf Haste"; module work/atb_module/BATTLE.X (CTBplus, sha1 85fdff594041).
- Deliberately NOT ported: the module's pause-rule hunks (0x32C0 / 0x3868) - the stall-adjacent mod
  block whose wait wiring is inert on SAC's layout, and edit 1 (the 0x1B4 Wait fix) already gives
  the menu-hold pause this release wants; the layout tables (0x47D50+); the unresolved semantic
  candidates (0x28CC, 0x22FA4). The whole-module merge stays retired (black-stalls at the first
  battle load on SAC's battle assets, this log 2026-12-08).
- `tools/atb_port.py` `patch_engine` is now the single source of truth for BOTH engine edits - the
  0x1B4 Wait retarget and this hunk - shared by the build (`sac_atb.py`) and the gate
  (`verify_final.py`), so the two can never drift. Each edit asserts the SAC base is at the expected
  retail bytes before writing, so a drifted base fails the build instead of mis-patching. Constants:
  WAIT_ENTRY 0x1B4 (SAC ships the no-pause stub 0x800a38b0; it must become the pause stub
  0x800a38ac), TIMER_OFFSET 0xEA04, TIMER_RETAIL
  22001334409012000001223203004010440013344090120088001334, TIMER_CT
  43981200409012000001223203004010439812002190530243981200.
- Tests: `tools/tests/test_atb_port.py` covers both edits applying plus both drift rejections (a
  base drifted off retail raises ValueError instead of mis-patching); `test_verify_final.py` updated
  alongside, the gate now pins two edits.
- Rebuild + gates: both sets rebuilt; verify_kernel 1680/1680 per disc, verify_final ALL VERIFIED
  (now pins both engine edits and prints the engine diff offsets), verify_field_text, fixedc (4
  bad-EDC sectors per disc), release_patch, check_release --roundtrip - all six deltas round-trip
  byte-for-byte back to the images. The smoke QA confirms the shipped disc-1 image boots and runs
  clean with the hunk.
- Disc names and image sizes are unchanged from v1.5.0 - the hunk is an in-place 28-byte rewrite,
  not an append - so only the sha1s and delta hashes move. Set A sha1: d1
  3dee9de7c9a8ceccdd0100422f705c131a04e3c7, d2 ee5d86a26b90fbc255361624fe6f38942679d587, d3
  84aa21bded1506a8feade8bd1908fb6542a59d31. Set B sha1: d1
  5e69acad9472b19b0d6a9f0c90266b69b0551a4a, d2 847e546032475422d518e951ee152a0d3e06c6e0, d3
  26eb92155867b0ea114e63c738acb6301bbac3e9. Delta sha256s and sizes: README "Release".
- v1.6.0 reuses the number of the withdrawn tooling-only release (which shipped no image, this log
  2026-12-08), as v1.5.0 was reused for the Wait fix.
- Open: the hunk's in-game timing is not measured on screen. The 1.5x Haste and the three Battle
  Speed tick rates are register arithmetic read off the unchanged status/speed words, never timed on
  screen. A playtest casting Haste and a Death Sentence at two Battle Speed settings would close it
  empirically.

## Runtime QA harness: the hunk loads, executes and reads the speed modifier (2026-12-09)
- New harness `tools/qa/hunk_exec.lua`, run via `emu.py --debugger --script` on a set-A disc-1
  image with `tools/routes/disc1-opening-battle.txt`. It RAM-scans for the 28-byte TIMER_CT block
  to prove the hunk loads, and sets breakpoints to observe whether its code runs. Two facts make the
  scan and the addresses deterministic: PS1 engine code on these discs is little-endian in file AND
  RAM (gotchas 2026-12-08), and BATTLE.X file offset X maps to guest 0x800A0000+X (the Wait-fix
  jump table, file 0x1B0 = guest 0x800A01B0), so the hunk's runtime address is 0x800AEA04 and the
  scan matches the shipped bytes as-is.
- Run (25,200 frames): the hunk **LOADED** at RAM 0x800AEA04 - exactly 0x800A0000+0xEA04; the
  opening battle was reached, fought and **won** (final frame is the EHP/AP victory screen). But the
  1-byte read breakpoint on the Battle Speed modifier (0x800F7DA6) never fired across the whole
  battle - the hunk's unchanged `lhu` at 0xE9F8 was not observed reading it.
- The speed-modifier address is documented-correct in three places (`atb_port.py`, this log's v1.6.0
  section, `status.md`), and disassembling the decompressed engine confirms it: `0xE9F4: lui $s2,0x800f`
  + `0xE9F8: lhu $s2,0x7da6($s2)` reads 0x800F7DA6. So v1's readHits=0 was not a wrong address.
- v2 (exec bp on the block + a 2-byte read bp logging every reader PC) resolves it: **the hunk IS
  executing.** The block at 0xEA04 ran 232,960 times, and the hunk's own `lhu` at 0x800AE9F8 read the
  speed modifier (logged `pc=800AE9F8 width=2 frame=17891`). v1's 1-byte read bp simply never fired on
  the 2-byte `lhu` access - a PCSX-Redux read-bp width mismatch (see gotchas), not a dead hunk.
- The disassembly also confirms the arithmetic (`$s2` = speed modifier, `$s1` bit 0x100 = Haste): the
  normal path is `$s2 <<= 1` (2x), and under Haste `$s2 = $s2 + ($s2>>1)` is applied to the doubled
  value (3x = **1.5x the normal 2x**) - so Haste is 1.5x, replacing retail's 2x. The hunk is loaded,
  executing, and correct at the register level; what remains unmeasured is only the on-screen tick
  rates (status.md Open).
- Verification scope closed. The speed-modifier word (0x800F7DA6) is read by the unchanged retail
  `lhu` at 0xE9F8 as well (only 0xEA04/14/18/1C were rewritten, `atb_port.py:37`), so the modifier
  is the game's own Battle Speed word - valid whenever retail battles work, which they do. That is
  the ceiling of image/RAM/register proof, and it is reached: hunk loaded, executing, reading the
  real word, arithmetic confirmed (Haste 1.5x). What no cold-boot route can reach is the on-screen
  tick rate: the hunk scales the Haste / Death-Sentence / Slow-numb timers (`atb_port.py:16-19`,
  ported from ATB_enhanced.asm "Scale Death Sentence/Slow-numb with Battle Speed, nerf Haste"), and
  the opening battle has none of them active - the routine runs (above) but there is no timer to
  scale in that fight. Measuring 1.5x Haste or the 4x/1.34x/0.79x Death-Sentence rates needs a
  battle with one of those timers up: a playtest or save state (a synthetic RAM-forced timer would
  work but adds moving parts and lower fidelity). So the tick-rate item stays a playtest gate.

## Shipped engine byte-audited: SAC + exactly 4 hunks (2026-12-09)
- Diffed the decompressed BATTLE.X of both release sets' Disc 1 images against the SAC reference
  (`work/sac_tree_d1/BATTLE/BATTLE.X`): identical result in both sets, exactly 4 hunks -
  0x1B4 (1 B, `b0`->`ac`: gate-table entry 1, no-pause stub 0x800A38B0 -> pause stub 0x800A38AC,
  the Wait fix) and the timer/Haste block 0xEA04/0xEA14/0xEA1A (15 B, the ported module hunk).
- The gate at 0x3888 is byte-identical to SAC: the module's "pause on any menu" rewrite is absent
  from the shipped image, as are the 0x32C0 queue-rule extension and the 0x47D50+ layout tables
  (conflict class). The "called but inert" verdict belongs to the rejected codeonly candidate,
  not to the shipped build - the shipped build never carried the module's gate at all.
- Consequence, for the "are we losing anything without the module's extras" question: the only
  player-visible delta vs full CTB Wait Plus is that limits and counters do not queue or extend
  an animation pause (SAC's native rule queues one for normal attacks only). The flee exception
  is moot (it carves out of the module's any-menu rule, which is absent) and the timer-term
  refinement is sub-second timing of the pause the shipped set already has. Menu-hold in Wait
  mode, Haste 1.5x and battle-speed-scaled timers all ship; the user's SAC+CTB playtest passed.

## "Wait by default for a new game" - mechanism traced (2026-12-09, resolved below)
- The user asked to make Wait mode the default for a new game (patch release 1.7.1).
- Mechanism (RE of `work/sac_tree_d1/BATTLE/BATINI.X`, loaded at 0x801B0000): every battle,
  BATINI re-derives the battle ATB mode halfword `0x800F7DAA` from a 2-bit config field at
  `[0x8009D7BE]` bits 6-7 (`lhu` -> `andi 0xC0` -> `srl 6` -> `sh 0x7DAA`, file 0x1E8-0x1FC).
  Encoding confirmed from the mod's own asm (`/tmp/atb_enhanced.asm`): `0x800F7DAA` is
  **0 = unset, 1 = Recommended, 2 = Wait**; only 2 pauses. A brand-new game has the config
  field = 0, so the mode word is 0 and battles do not Wait - which is why the user had to set
  it by hand, and why the QA harness (`tools/qa/probe_wait.lua`) force-writes `0xF7DAA=2`.
- No module writes `[0x8009D7BE]` via an offset store (searched all `.X`); it is zero at boot,
  so there is no "config default write" to retarget - the default is just unset RAM.
- A second BATINI site (file 0x2E8) forces mode 0 when bit3 of `[0x800F83D0]` is set; that is
  pre-existing behaviour and orthogonal to the default.
- **Blocker for the faithful fix:** "default to Wait but keep Options -> ATB mode working" needs
  `mode = (mode==0) ? 2 : mode`, i.e. a conditional branch. BATINI's code fills the member to the
  last byte (0x27B2 of 0x27B4; the 4-byte zero runs are instruction fragments, not a cave) and the
  derivation site is dense (no nops between `srl` and `sh`). Every existing BATINI/BATTLE.X edit
  (`dmgcap`, `atb_port`) is an in-place same-size rewrite, so there is no spare room here.
- Two ways forward, user to pick: (a) keep hunting for a patch point / code cave for the faithful
  conditional, or (b) force every battle to Wait in place (one-instruction edit) at the cost of
  the Options -> ATB mode toggle becoming fixed to Wait.

## Wait by default: the consumer-side flip - both mode gates (2026-12-09)
- Resolution of the (a)/(b) choice above: a third way. No BATINI patch point needed and the
  Options -> ATB mode toggle keeps working: instead of changing what mode word battles get,
  change what BATTLE.X does with it. The mode word is read in exactly two places - exhaustive
  search of the 342,188-byte engine: the only `lhu`s with immediate 0x7DAA are 0x32C4 and
  0x386C. (A read encoded `lui 0x8010` + `0x7DA6` would also address 0x800F7DAA; all four
  0x7DA6 immediates in the engine use `lui 0x800F` and read the Battle Speed modifier, not
  the mode - checked.) Both reads gate a pause path; both gates now treat unset (0) like
  Wait (2):
  - 0x3870, the menu-hold pause gate: SAC's `bne mode, 2` (skip unless Wait) becomes
    `andi mode, 1` + `bnez` - every EVEN mode enters the pause; Recommended (1) and any odd
    "active" mode still skip. Same-size rewrite, retail bytes asserted before writing.
  - 0x32CC, the animation-pause check's gate: the function opens `lhu mode` + `beqz mode,
    skip`; the beqz is nopped, so unset mode runs SAC's own native animation-pause rule
    exactly like every other mode. The nopped branch's delay slot (`sw $ra`) still executes,
    so the frame save is intact.
- Equivalence argument: with both gates flipped, mode 0 takes exactly the code paths the
  user's 2026-12-08 playtest verified under mode 2 (menu-hold pause + the native
  animation-pause check), and nothing changes for modes 1/2/3 - the andi test passes odd
  modes through the skip they already took, and the nopped beqz only ever fired for 0.
- `tools/atb_port.py` edit 3 now covers both sites (GATE_OFFSET + ANIM_OFFSET constants,
  each asserting retail bytes; `test_atb_port` covers all four edit sites plus drift
  rejection per site). `verify_final` pins both gates in every shipped image through the same
  `patch_engine`.

## Wait by default: shipped as v1.6.1 (2026-12-09)
- Mechanism (traced above): the ATB mode is bits 6-7 of the config word 0x8009D7BE; battles derive
  the mode word 0x800F7DAA from it at battle init; a new game's config word is written once by the
  boot exe (function at 0x80026258: `ori $v0, $zero, 0x41` at 0x8002629C = Recommended, stored with
  `sh $v0, -0x2842($at)` at 0x800262B4). The RAM write watchpoint on a headless new game caught the
  store at frame 4502 with value 0x0041.
- Why an image-level gate could not deliver it: the consumer-side flip above makes mode 0 behave
  like Wait, but a new game still shows Recommended in Options and the user must toggle to get
  Wait. Wait-by-default has to change the default itself, in the exe.
- `tools/cfgwait.py`: `patch()` rewrites the ori immediate 0x41 -> 0x81 at 0x8002629C (file offset
  = 0x800 + ram - 0x80010000), asserting the retail bytes at both the ori and the sh site first;
  `find(tree)` locates the disc's boot exe - the name differs per disc (SCUS_941.63/.64/.65), the
  bytes at both sites are retail on all three. 4 bytes per exe, same size.
- Wiring: `sac_atb.py` applies it to each disc's tree overlay and re-verifies inside the build;
  `verify_final.check_exe` pins it from every shipped image (prints `SCUS_941.NN Wait-default OK`);
  `tools/tests/test_cfgwait.py` covers the offset math and both drift rejections.
- Rebuild + gates: both sets rebuilt; `verify_kernel` 1680/1680 x3; `verify_final` ALL VERIFIED on
  both sets; `verify_field_text` FIELD TEXT GATE ok; `fixedc` 4 sectors per disc; deltas rebuilt
  (set B 6,806,255/6,806,074/6,806,039 B; set A 6,839,510/6,839,464/6,839,166 B);
  `check_release --roundtrip` green; README tables updated to the new sha1s (sizes unchanged).
- Runtime QA, no force and no options change (`work/qa_cfgwait_a`, set A disc 1,
  `route_menu_hold.txt`, probe `work/qa_cfgmode.lua` = probe_wait.lua without its force line): the
  harness boots with no memory card, so this is a pure new game. The probe logs every 60 frames:
  the first battle frames read mode=0002 - the mode word derived from the exe default 0x81 - and
  pause=0001 from battle init; menu=0001 with pause=0001 across the whole menu-open hold
  (f18360-f26400). `flow_check --band 112,174,180,194 --expect-paused 12-15 --expect-flow 16-17`
  is green: the HP digits are static across the hold and move again after the route's final
  `circle` closes the menu (clock resume by design). The single pause=0000 sample at f18300 is the
  animation-pause window between battle init and menu open - the enemies' queued attacks, exactly
  the user's 2026-12-07 description. The earlier `work/qa_v161*` runs predate the exe patch
  (cfg=0041) and are superseded.

## Start-skip #2: the animation driver is boot-exe code, not the kernel (2026-12-09)

Continuing #2 (Start-skip for limits/summons). run4's write-hooks named the per-frame writers of
the animation cluster (0x800F50B0-C) and the entity words (0x800965F8-0x80096604): PCs
0x80044AE8/0x80044B58 and 0x80048630/0x800486B8. The status log labelled these "kernel-PC", but
LE-disassembling the boot exe (SCUS_941.63, PS-X EXE loaded at 0x80010000, text at file offset
0x800 - the same module and convention tools/cfgwait.py patches) shows they are EXE code:

- 0x80044AC0 is a per-frame animation DISPLAY driver. It takes a destination struct ($s1) and a
  source animation-definition struct ($s0), calls five helpers (0x80044DC0/E8C/F58/D64/FA0) and
  stores the results into the destination's +4, +8, +0xC, +0x10, +0x14, +0x18. With the cluster at
  0x800F50B0-C the destination struct base is 0x800F50AC: cluster word 0x800F50B0 = +4 (the
  0x80044AE8 `sw $v0, 4($s1)`), 0x800F50C0 = +0x14 (the 0x80044B58 `sw $v0, 0x14($s1)`), and +0x18
  (0x800F50C4) gets a 0xE6000000 VRAM tag. From 0x80044B64 the body advances per-frame frame/
  position temporaries on the stack and clamps them against globals 0x80062C04/0x80062C06. This is
  the sprite/animation frame+position update for one entity - the "oscillation" runs 5c/5d sampled.
- 0x80048630/0x800486B8 are two read-modify-write stores to the entity words 0x800965F8 (flags:
  `and`+`or`) and 0x80096604 (a 0xE1......-tagged pointer: `andi 0x7ff` + `or 0xE1......`).

Consequences for #2: the animation driver lives in the boot exe, so the skip hook targets EXE code,
not BATTLE.X. The Start-stall (runs 5c/5d: a Start press freezes the cluster mid-oscillation) is at
the driver's CALLER, which stops advancing the source struct; the damage-apply step for a
limit/summon is in the battle logic, not in this display driver. Next RE step: find the caller of
0x80044AC0 and the limit/summon damage-apply site.

Two blockers keep #2 from being implemented and verified this session:

1. The --debugger boot segfaults are intermittent, not the alignment bug the log suspected: run7
   (probe_skip6, the ALIGNED 0x800F50B0-0x800F50C0 range run4 handled) also crashed at boot with an
   empty log (gotchas, 2026-12-09). The fifth cluster word 0x800F50C0's writer (0x80044B58) is now
   known statically, so the missing sample is no longer load-bearing.
2. The opening-battle QA route reaches no limit break or summon, so there is no limit/summon
   animation to skip or to observe - the same class of blocker as the disc-2/3 field wording (needs
   a user save state, or a forced-limit/summon QA image, to close). #2 stays a mapped-but-unbuilt
   lever, not a shippable patch, until one of those exists.

## Timer/Haste tick-rate QA: Haste 1.5x confirmed empirically (2026-12-09)

The background timer-rate QA (`work/qa_timerrate/`, probe `tools/qa/probe_timerrate.lua`, PCSX-Redux
Lua RAM probes on the disc-1 opening battle, no disc rebuild) closes part of the status open item
("the exact on-screen tick rates ... would close it empirically").

- Mechanism decoded from the verified hunk bytes (`TIMER_CT`, file 0xEA04; byte-swap each 4-byte
  group to MIPS BE). Hunk fn 0x800AE954 reads the per-entity status word (0x800F83E0 + 104*e) and
  the global Battle Speed modifier SPD = lhu 0x800F7DA6. No Haste: ATB-gauge increment $s2 = 2*SPD,
  DS/Slow-numb rate $s3 = SPD>>1. Haste (status bit 8): $s2 = 3*SPD, $s3 = 1.5*SPD. Retail's 0xEA04
  was `ori $s3, $zero, 0x22` (a constant 34); the patch replaces it with SPD>>1, so the
  Death Sentence / Slow-numb tick becomes proportional to Battle Speed.
- **Haste = 1.5x the timer rate, confirmed empirically.** Frame-sampled the hunk's per-frame output
  (triple T+0 = $s2) every frame, enemy e0, SPD=91, Haste bit forced on the status word for a
  window then cleared: base 182 = 2*91, Haste 273 = 3*91, 273/182 = **1.500 exactly**. T+0xA also
  moved 91 -> 136 (~1.5*SPD) across the window, consistent with the $s3 Haste path. This replaces
  retail's 2x at runtime, not just in disassembly.
- Per-Battle-Speed DS/Slow-numb scaling: **confirmed statically, not yet frame-sampled per
  setting.** The hunk's rate (SPD>>1) over retail's 34 gives 4.00x / 1.32x / 0.794x at SPD
  272/91/54 (fastest/default/slowest), matching the module's claimed 4x / 1.34x / 0.79x (the 1.32
  vs 1.34 is rounding: 45/34 = 1.3235). But the three settings were never exercised on-screen.
- Blocker: **the game owns the SPD word.** BATTLE.X has no writer for 0x800F7DA6 (all four refs are
  reads); the writer is in the boot exe and is a 4-byte access at battle init, so a 2-byte write
  watchpoint never fires on it. PHASE=B re-asserted SPD every frame across {45..364}; the boundary
  readback shows the poke but the triple stays frozen at the SPD=91 values for every step - the
  harness loses the race against the game's own write within the frame. Config word at battle start
  was 0x0081 (bits 6-7 = ATB mode 2/Wait); the candidate Battle-Speed bits were not varied and the
  config->SPD map was not established (exe disasm misaligned in the relevant regions).
- To fully close the fast/slow rows: a 4-byte write watchpoint on 0x800F7DA4 during battle + a
  config-word sweep to pin the config->SPD map, then force a Death Sentence / Slow-numb status bit,
  locate its countdown word, and sample it per frame at each now-reachable SPD. That is the
  synthetic-RAM-forced path history flags as lower-fidelity; it needs more discovery runs than this
  one budgeted. The Haste 1.5x result stands regardless.

## 5-digit damage QA: RAM writes cannot force a >=10000 hit (2026-12-09)

The background damage-display QA (`work/qa_dmgdisplay/`, probe `tools/qa/probe_dmgdisplay.lua`,
runs run2-run11 on the disc-1 opening battle) set out to put a >=10000 damage number on screen to
retire the >9999 display-path open item. It could not, and the blocker is now pinned with evidence:

- The damage value is **computed in registers from a strength input that was not identified**, and
  it is never persisted to a writable RAM halfword. Every stat-write lever was disproven with run
  evidence: the enemy HP mirror 0x80151702 is re-synced every frame (a written 60000 snaps back to
  120); the attacker source struct 0x8009D854-5A is not read at all by BATINI (held src=32767
  through init, hit was still delta 21, post-init `$a2` held the original 24/17); the `$a2` battle
  struct 0x800F83E0 does not scale hits (+0x0d/+0x0e/+0x20/+0x22 boosts left the hit at 21; run3's
  "`$a2` scales every hit" was a false hypothesis); the cap word 0x800F5E76 is never read during
  battle (width-matched watchpoint, run7); a full 2 MB RAM diff pre-hit vs hit (run11) found the
  only 120->99 halfword to be the mirror, and the three halfwords that became 21
  (0x8016F8E6/92E/94A) are per-frame animation churn, with the sync source 0x800E7D08 reading 0 and
  its region unchanged on the hit frame. So **no RAM write can inject a >=10000 value into the
  event.**
- Secondary finding: the harness's mirror-delta hit detection never captured a damage number at
  all - run2's captures are blank, run3_watch's are pre-hit (the "60000->120" was the probe's own
  mirror-write being re-synced, not a combat event), run9's show the command menu. The trigger
  fires on menu-phase / non-visible events, not the visible attack that draws the number, so even a
  *normal* damage number has never been observed on screen, let alone a 5-digit one.
- What closing it actually requires is a fresh reverse-engineering pass on BATTLE.X, not a RAM-write
  task: (a) trace the damage formula's reads from the damage-apply pc / BATINI's decode to find the
  true strength input and boost *that*, or (b) patch the formula's code in RAM to force a large
  output. Both need runtime tracing to locate the formula - the static disassembly on hand does not
  match the runtime damage path. Alternatively a user playtest landing a naturally >9999 hit (e.g.
  a late-game limit break) retires it honestly.
- The cap's BATINI half is unaffected and still proven in all six images and in RAM (cap-8 QA);
  only the >9999 *display* path remains verified statically.

## v1.6.2: limits and counters pause the clock - the CTB Wait Plus pause check ports (2026-12-09)

- The complaint this closes is the CTB Wait Plus remainder (open item #1): SAC's native "ATB
  animation pause check" queues a pause only for normal attacks (move type 6), so limit breaks
  (type 5) and counters fall through and the battle clock keeps running through their animations -
  "limits and counters keep running for minutes." The menu-hold pause (v1.5.0) and the Wait
  default (v1.6.1) do not cover it: the animation plays with the menu closed.
- Fix - `tools/atb_port.py` edit 4: the whole function at 0x32C0 (148 bytes; PAUSE_OFFSET /
  PAUSE_LEN / PAUSE_RETAIL / PAUSE_CT) is replaced by the module's own rewrite, taken from
  `work/atb_module/BATTLE.X` (CTBplus, sha1 85fdff594041) - the same provenance as the timer hunk.
  Semantics: type 6 queues as before; type 5 (a limit) queues; any other type (a counter) queues
  unless a pause is already active - it reads the pause-state word 0x800F39E0 first. The module's
  opening `beqz mode, skip` gate (0x32CC) is nopped inside the ported bytes, so the queuing runs
  for every mode: this subsumes v1.6.1's standalone 0x32CC gate nop, and edit 3 narrows to the
  0x3870 menu-hold gate alone.
- Why this hunk ports cleanly where the module merge black-stalled: same class as the timer hunk -
  a self-contained function rewrite with no layout tables and no pointers into SAC's battle
  layout. The module's second pause hunk (menu-hold function 0x3868, the 0x3888..0x38A4 "pause on
  any menu" rewrite), the layout tables (0x47D50+) and the unresolved candidates (0x28CC, 0x22FA4)
  stay out: edits 1+3 already give the menu-hold pause with SAC's own native rules, the behavior
  the user's 2026-12-08 playtest validated.
- The shipped engine is now SAC + four edits: 0x1B4 (Wait retarget), 0xEA04 (timer/Haste hunk),
  0x3870 (menu-hold even-mode gate), 0x32C0 (limits/counters pause rewrite). `patch_engine` stays
  the single source of truth and `verify_final` pins the byte-equal engine in all six images.
- Verification: `test_atb_port` covers all four edits plus per-site drift rejection (suite: 153
  passed, ruff + mypy clean). Set-B `verify_final` ALL VERIFIED (`work/vf_setB.log`; the on-disc
  engine differs from SAC starting at 0x1b4 and through the 0x32c0 rewrite). Set A and both sets'
  `check_release --roundtrip`: `work/gates_v162.log`.
- On-screen: `work/qa_v162_a` - set A disc 1 cold-boots and runs the opening route (New Game ->
  first dialog -> up to the battle -> menu mashing) to frame 24978, clean. `work/qa_limitforce`
  (runs 1-12 + the `sacbase/` control): the forced-limit recipe (party-struct level/bar/skills +
  the entity gauge byte, re-asserted every 30 frames) makes the LIMIT row and the LIMIT LEVEL
  submenu appear in the command menu - on the patched build AND on SAC v1.0.5 - but confirming a
  limit there leaves an orphaned submenu window with no cinematic on both images: the executor
  reads something beyond the party struct (an entity limit flag or a limit-sequence table entry).
  Ship gate PASS - base and patched behave identically in every traced word and shot, so nothing
  regressed from edits 3/4. The earlier "executor stall" reading was a misread submenu idle
  (menu word 0006 = magic submenu, 0005 = item submenu; both wait for input by design). Positive
  on-screen confirmation that a limit queues a pause still needs a user save state at a
  legitimate limit point (open).
- Release: v1.6.2, both sets rebuilt 2026-12-09, deltas + SHA256SUMS regenerated, README and
  release_notes tables updated. Disc names and image sizes unchanged from v1.5.0 - the rewrite is
  in-place - so only the sha1s and delta hashes move.

## flow_check moves into the translate-retro-game skill (2026-12-10)
- The one genuinely generic QA tool - `tools/qa/flow_check.py`, the screenshot flow/pause verdict
  with a `--band` crop - moved into the skill's shared QA toolkit as `scripts/flow_check.py`, and
  its test to `scripts/tests/test_flow_check.py` (unittest, matching the skill's `test_gotchas.py`
  convention). The repo calls it via `python3 "$(python3 tools/skill.py)/scripts/flow_check.py"`
  (status.md, README). The FF7-specific probes stay in `tools/qa/`.
- The FFI-probe requirement - runtime-state verdicts (clock frozen, timer ticked, pause gate set)
  are read from the RAM control words, not from screenshots - is recorded in `docs/skill-gotchas.md`
  and in the skill's `references/emulator-qa.md`.
- Caveat: the skill is a third-party marketplace plugin
  (github.com/minhnhattonthat/translate-retro-game), so the moved files are local additions to that
  clone - not committed or pushed upstream - and a plugin update would remove them. The repo's
  QA-gate commands (status.md) depend on them being present.

## Save-state QA: the limit pause confirmed on screen, Start mid-limit documented (2026-12-10)
- Chain: the user's endgame memory card `work/qa_states/save57_fully_prepared.mcd` + state
  `d3_junon.state` (recreated from a clean boot after image changes, per the user's note) -> a
  random battle -> probe `tools/qa/probe_limitpause.lua`: forces the entity gauge bytes (the
  LIMIT-row gate) until CONFIRM, re-asserts mode 2 (Wait), logs menu/pause/mode/actor every 10
  frames. Routes `tools/qa/route_limitrun3/4/5.txt`.
- The on-screen recipe: four circle presses 150 frames apart from the command menu; the fourth
  confirms the limit (words `0003` command-menu idle -> `0001` LIMIT row selected -> `0018`/`0000`
  submenu states -> confirm -> cinematic). During a limit episode the menu word never reaches
  `ffff`: the menu overlay stays up under the cinematic, so a menu-hold verdict alone cannot
  attribute a freeze.
- `qa_limitrun3` (Wait): pause bit0 = 1 from the confirm through the on-screen damage numbers
  (9699/9699/99 - four digits) and the battle's victory. The damage cap's BATINI half stays
  proven in RAM (cap-8 QA); a >9999 number is still unobserved.
- `qa_limitrun4` (attribution): the probe writes the mode word to 1 (Active) at f3560, which
  switches the menu-hold off (edit 3 is even-mode gated), so only the edit-4 queued pause can
  freeze the clock: 90 of 91 window samples frozen; the single running frame is f3570, the
  one-frame gap between the confirm and the pause queue. Edit 4 positively confirmed.
- `qa_limitrun5` (open item #2 behaviour): a 4-frame Start press at f3700 during the cinematic
  makes the engine raise its native "Pause" badge and the episode stalls - no completion inside
  1500 frames, word pinned at `0001`, pause pinned at 1. Matches the discovery log's "Start
  stalls the animation driver": there is no skip in the shipped build, and a skip hook must not
  reuse the engine's Start path.
- Consumption stays unobservable through the forced bytes: the entity gauge bytes sit at 0xFF
  after the legitimate limit (CONSUMED false) - they gate the LIMIT row but are not the gauge the
  engine consumes. Cinematic + damage + victory prove the limit ran; nothing in the ship gate
  depends on the bytes.
- Probe vars added for these runs: `MODEAT` (flip the mode word at a frame and stop the periodic
  re-assert), `T0FIX` (fixed verdict window, independent of the menu word), `JUDGEALL` (judge
  every menu word, not just closed-menu frames), `SHOTLO`/`SHOTHI` + a `.png` suffix on `L.shot`
  names (without it the driver never converts the `.psx` frames).

## #3 dropped; #2 revised to a tick pump (2026-12-10)
- User review of the skip plan: "think again and review the plan... Forget about 3, document
  that we're not doing it." #3 (compressed dead time) is recorded as not-doing in docs/status.md;
  #2's tick pump is the mechanism that would serve it if ever revived.
- #2 revised after self-review: the "jump the animation step counter to the damage step"
  mechanism is dropped (the step field's format and width are unknown; a wrong jump desyncs the
  episode; display-step advance risks the same). The hold now pumps the per-frame battle tick K
  extra times per rendered frame: no unknown field, no desync, one hook, and it covers limits and
  summons alike.
- RE (capstone 6.0 on the inflated SAC `work/sac_tree_d3/BATTLE/BATTLE.X`): code cave of 4,100
  free bytes at guest 0x800D152C; the per-frame battle tick starts near 0x800A38F8 - prologue
  saves $ra/$s1-$s6, sets pause bit 0 at 0x800F7DE8, calls the menu-hold dispatcher at
  0x800A3948 (function 0x800A3828), then ticks the ATB accumulator 0x800F7DB4 += battle speed
  0x800F7DA6 with a 0x2000 wrap; the dispatcher's 28-word table sits at 0x800A01B0 (entries are
  the pause stub 0x800A38AC or the no-pause stub 0x800A38B0, dispatched on menu word < 0x1C);
  152 jal from BATTLE.X into boot-exe 0x80044000-0x80049000, i.e. the tick drives the display
  itself. Gate decided: L1/R1 held AND the animation cluster (0x800F50B0-C) changed since the
  last frame; the cave keeps the previous sample in its data area. Hook shape: `jal cave` over
  the tick's first instruction, depth-guarded so the pump's extra calls fall through to the body.
- Remaining for #2: confirm the tick entry address exactly, re-entrancy audit of the tick body
  (pad edge clear, vblank waits, one-shot flags), then the patcher edit + unit test + QA chain.

## v1.6.3 work: the L1+R1 hold-to-skip hook (open item #2) - implemented, QA measuring
- `tools/ffwd_port.py` (edit 5, wired into `sac_atb.py` next to `atb_port` and pinned by
  `verify_final`): holding L1+R1 in battle fast-forwards the battle clock. A `jal` over the
  per-tick increment's read at BATTLE.X 0x3934 jumps to a cave in the module's zero padding
  at 0x800D152C; while both shoulders are held (the engine's own per-entity pad words at
  0x800F83E0/0x800F83E4, active low, refreshed by the input function the tick calls at
  0x800A3928) the cave calls the tick entry 0x800A38FC `PUMP_EXTRA` = 8 extra times per frame
  behind a depth word, then redoes the hooked instruction and falls into the retail resume at
  0x800A393C. Start was rejected as the key (it opens the pause menu and stalls the animation
  driver, qa_limitrun5); L1+R1 together is a chord no menu uses. Damage numbers still show:
  the animation plays, just 9x faster. Unit tests `tools/tests/test_ffwd_port.py` (hook site,
  cave placement, drift and occupied-cave rejection).
- QA tooling traps found on the way (also in `docs/skill-gotchas.md`): the PCSX-Redux AppImage
  will not exec on this box (FUSE-less WSL kernel, exit 127) - use the extracted
  `tools/pcsx/squashfs-root/usr/bin/pcsx-redux` with an ABSOLUTE path (`emu.py` resolves a
  relative `--emu` against the skill's own directory); a route's idle line is `<frames> -`,
  the word `wait` makes the run exit 255.
- First measurement (qa_ffwd2/3, `work/qa_ffwd*`): the hook IS in RAM (site word 0x0C03454B,
  cave head 0x3C01800D) and the pad words are live (held: 0x0000/0x0008, released: bits set),
  but the clock told us nothing: the logged deltas are per 60-frame window, and ~91 counts
  per window means the engine's tick is near-idle while Wait-mode sits on an open menu -
  neither pumped nor unpumped, so the hook's state was unknown. Two measurement bugs came
  out of it: the first counter build read nothing because the probe's base was 0x800D162C
  instead of the cave's 0x800D152C (qa_ffwd4/5: ent/pump 0 no matter the hook), and the
  route's chord window ended around the battle trigger, so no run yet held the chord over a
  flowing battle. The cave carries two debug counters (D_ENT at +0x108: gated entries, D_PUMP
  at +0x10C: nested tick calls) that `tools/qa/probe_ffwd.lua` reads per 60 frames; the route
  now holds R1-only, L1-only and the chord in separate 600-frame segments over the battle, and
  qa_ffwd6 (fixed base, extended route) settles both halves.
- Root cause of the dead hook (2026-12-10, qa_ffwd6/7): the cave's data slots were addressed
  `lui $at, CAVE>>16` plus the bare slot offset (0x100..0x10C), which at runtime lands at
  0x800D01xx - inside BATTLE.X's own data tables - instead of the cave's data blob at
  0x800D162C. The depth gate therefore read table garbage, took `bnez .exec` on every entry,
  and the hook was a no-op while the site word still showed the jal. Fixed by adding
  `CAVE & 0xFFFF` to every data access; `test_cave_data_accesses_address_the_cave_not_the_module_base`
  pins it. The tick disassembly (0x800A38FC-0x800A3A20) also shows the increment block sits
  behind the dispatcher's hold branch (0x800A3950) and two word gates (0x800A3974/0x800A3988),
  i.e. pumped ticks only advance the clock when the engine would have - which is what makes a
  hold behind an open menu harmless in Wait mode.

## The ffwd hook is inert; the live per-frame clock writer is still unnamed (2026-12-10)

Open item #2 (L1+R1 fast-forward for limits/summons) ended the day with the hook proven inert
and the reason narrowed to one unknown. Measurements, in order:

- The cave's encoding was dumped word by word (depth gate, chord gate, ent++, arm, pump loop,
  tail `.exec`): correct, including the cave-relative data slots fixed in qa_ffwd6/7. The
  module-base addressing bug from qa_ffwd4/5 was real and is fixed; it was not what keeps the
  hook dead.
- RAM scan (`tools/qa/probe_ffwd_scan.lua`, qa_ffwd15): at battle exactly one copy each of the
  speed load (0x800A384C), the acc store (0x800A3864) and the dead variant's pair
  (0x800A39C8/E8). No second tick copy exists anywhere in RAM, so the tick we pump would be the
  right one if it ran.
- Pointer scan (`tools/qa/probe_ffwd_ptr.lua`, qa_ffwd17): every data word in RAM inside
  [0x800A3828, 0x800A3900) is one of the 28 menu jump-table entries at 0x800A01B0 (0x800A38AC /
  0x800A38B0 - internal to the tick function). No external pointer or table reaches the tick.
- Poke tests with the chord held over a flowing battle: jal over 0x800A3828 with the cave's
  `.exec` retargeted (qa_ffwd16, delay-slot safe: the hook goes after the prologue `addiu`), and
  jal over the accumulate gate 0x800A3840 with `.exec` redoing the `bne` (qa_ffwd18,
  `tools/qa/probe_ffwd_gate.lua`). Both give the same signature: D_ENT=1 once per battle,
  D_PUMP=0, depth=0, acc still +91/frame, battle and CTB Wait completely normal. The cave fires
  exactly once (the frame the poke lands) and never again, from any of the three sites.
- Reading: the per-frame accumulate at 0x3844-0x3864 runs every frame without passing through
  0x3828/0x382C/0x3840, so the live per-frame clock writer is not this code path at all - most
  likely a pointer-form store from boot-exe (the only writers probe_skip4 ever found per frame
  were boot-exe PCs), and the dynarec's cached blocks additionally hide raw pokes until a block
  happens to be retranslated (which is when the single D_ENT comes from).
- Consequence for the release: the hook ships inert in v1.6.2 and every later image; it is
  harmless (six QA runs with it in place: normal battles, normal CTB Wait, normal accumulator),
  and no release document claims the key works. No rebuild was cut for it: a release that only
  deletes dead code is the "released nothing" failure the user deleted 1.5.0/1.6.0 for.
- Next experiment (status.md #2): write-watch 0x800F39E4 with the writing PC
  (`tools/qa/probe_ffwd_watch.lua` harness) to name the live writer; hook there if it is
  patchable code, else fall back to adding +728 to the acc word from the cave while the chord is
  held (animations jump instead of play - weaker on "damage still shows"). Rebuild and release
  only when D_ENT/D_PUMP scale with the chord.

## The poke evidence was void; the ffwd hook moves onto the live clock store (2026-12-10)

The qa_ffwd16-18 reading - "the per-frame accumulate never runs, the live writer is elsewhere" -
does not survive scrutiny, and the fix that follows it is simpler than the write-watch plan:

- PCSX-Redux's dynarec does not invalidate cached blocks against raw RAM pokes. A poked jal
  fires only when a block happens to be retranslated (the single D_ENT of qa_ffwd16/18) while
  the original code keeps running from cached blocks. Every "site never executed" conclusion
  drawn from a poke is void; the only valid hook evidence is a hook baked in at build time.
- Disassembly of 0x800A3828-0x800A38B0 (inflate of `work/sac_tree_d1/BATTLE/BATTLE.X`): the
  tick accumulates at 0x3848-0x3860 behind the `bnez` gate at 0x3840 on 0x800F39E0 (the
  current-actor word) and stores at 0x3864 (`sw $r2, 0x39e4($r1)`), the only immediate-form
  store of the accumulator in RAM - so that store is the live per-frame writer, and it runs
  exactly in the closed-menu animation windows worth skipping. The menu jump-table dispatch
  (0x3874-0x38A4) and the input-dispatch jal at 0x38B0 sit in the same function tail: which
  also kills the re-enter-the-tick pump design - a nested call would re-run the input dispatch
  and duplicate button edges.
- Redesign (`tools/ffwd_port.py`): jal over the store itself; while L1+R1 is held the cave
  bumps $r2 - the register the redone store carries - by 8x the speed word (0x800F7DA6), then
  redoes the store and resumes at 0x386C (the jal's delay slot already ran 0x3868). 25 words,
  no loop, no depth gate, no re-entry. The first cut added to the accumulator word in RAM;
  review caught that the redone store then carries the pre-pump value and clobbers it.
- Probe traps added to skill-gotchas: a probe script's top-level `while true do ...
  emu.frameadvance() end` deadlocks the driver (nested frame advance) - qa_ffwd20 sat at 0%
  CPU with an empty log for its whole timeout; probes must log through `L.log` inside
  `L.on_frame`, and `io.open("/dev/tty")` inside emulator Lua is silently dropped.
- QA gate for the release (qa_ffwd22, cold boot, chord held in the battle windows): ent/pump
  scale with the chord, acc jumps ~9x91 per frame inside animation windows, battles otherwise
  normal. Release and tag only on that; otherwise revert and document.

## The cached pad words are frozen in battle: the hook reads SIO0 straight (2026-12-10)

The store-hook redesign (above) still gated on engine pad copies and never proved itself on
screen; qa_ffwd23-25 (cold boot, chord held in the battle windows) showed why it could not:

- The probe's held word (0x8009AC5C, the EXE's active-high held-mask) sat at a constant value
  through held chords inside closed-menu animation windows (`work/qa_ffwd25/log.txt`:
  `held=00001000` unchanged across the chord segments while `padL` shows L1). The kernel's pad
  read refreshes it in the field but not inside battle's animation windows, and BATTLE.X's
  per-entity words are event masks, not states. A cached word cannot gate the chord.
- So the cave bit-bangs the pad itself, psx-spx "Controllers - Communication Sequence": one
  SIO0 transaction per entry (command bytes 01 42 00 00, then four 8-bit DR reads; the last two
  bytes are the button halfword, active low, L1 = bit 10, R1 = bit 11), RXRDY spun on with a
  bounded counter (~11 byte-times) and a timeout that treats the chord as released. The game
  driver has configured SIO0 at boot; the cave only sets CR (TXEN|DTR, port 1) and saves and
  restores it around the transaction. The pumped value goes on $t0, the store is redone from
  $t0, and every scratch register is pushed below a moved $sp before the transaction and popped
  before the store: the cave never writes game memory and never touches $v0/$r2.
- A unit interpreter of the emitted cave (`tools/tests/test_ffwd_port.py::_Machine`: sparse RAM,
  the emitted opcodes, delay slots, a fake SIO0 device) became the second gate. It caught four
  real defects before any emulator run: the branch resolver masked the rs field off beqz/bnez
  (every gate read $r0); the saved CR never reached the stack (the prologue pushes the caller's
  $t8 into slot 16 and only then loads CR - it now parks in its own slot 28, and the restore
  reads that slot instead of read-modify-writing the live CR); the test's fake SIO mapped the
  button halfword onto pad bits 16-31 (the halfword is 16-bit: writes 3/4 carry bits 0-7/8-15,
  so every chord read back zero); and the redone store ran after the pops had restored $t0.
  9/9 green; the cave is 91 words (364 B) and still fits the 512 B of asserted-zero padding at
  0x800D152C.
- QA gate unchanged: qa_ffwd26, cold boot on the rebuilt set-A disc 1, chord held in the battle
  windows - acc jumps ~9x the un-held rate inside animation windows, no hang, battles otherwise
  normal. Release and tag only on that; otherwise revert and document.

## qa_ffwd26: the cave ran but never pumped - two hardware-semantics bugs (2026-12-10)
- Cold boot on the rebuilt disc, chord held in the battle windows (`work/qa_ffwd26/log.txt` +
  `tools/qa/analyze_ffwd.py`): the hook site is live - the animation-clock store still advances
  at exactly the game's own 91 acc/frame - but inside held chords the rate is the same 91/frame
  as un-held (l1+r1 intervals mean 90.9, n=75). No pump, no hang: every cave entry left through
  the timeout path, as if the pad transaction never started.
- Bug 1 - wide store to an 8-bit register: the cave wrote each pad command byte with `sw`
  (32-bit) to SIO0 DR. psx-spx defines DR as 8-bit access; PCSX-Redux's register model ignores
  the wide store, no command goes out, RXRDY never sets, the bounded spin expires and the chord
  reads as released. Fixed: the command bytes go through `sb` (`_SB`, opcode 0x28).
- Bug 2 - branch offsets one word off on hardware: the resolver encoded `off = tgt - i - 1`,
  but a MIPS branch targets `(PC+8) + off*4` with PC the branch word, i.e. `off = tgt - i - 2`.
  On real hardware every `bnez` landed one word past its label. The unit interpreter computed
  `target = pc + off*4` with `pc` already past the delay slot, so it agreed with the wrong
  convention and 9/9 tests stayed green - a self-consistent pair of mistakes. Fixed both sides
  to the hardware formula (resolver `tgt - i - 2`, interpreter `pc + 4 + off*4`); the tests now
  pin hardware semantics, not house semantics.
- Why bug 2 stayed invisible: the timeout path uses only absolute `j` (correct by construction)
  and the RXRDY spin loop tolerates the misalignment (it re-executes an `andi` on a stale
  register, still zero), so the run stayed clean while pumping nothing.
- Gate unchanged: qa_ffwd27 cold boot on the rebuilt discs, chord held - acc must jump ~9x the
  un-held rate inside animation windows, no hang, battles otherwise normal.

## qa_ffwd27-42: the pump never observed clean; the hook is shelved (2026-12-10)
- After the two semantics fixes (above), the hook built clean and QA'd: `qa_ffwd36`/`qa_ffwd39`
  (rel path only, no code over a battle) - battle normal, clock ticking (live rate 141, matches
  the un-held baseline): the re-emitted retail store is neutral by construction, as designed.
- The pump path (code held over a live battle) never produced a clean observation across six
  runs (`qa_ffwd37/38/40/41/42` + the earlier chord runs): every run with a code window over
  the battle either never triggered the battle or showed a dead post-trigger clock, and the
  held-word forensics never reconciled with the route's own frame counters (held observed
  17460 vs route window 19987, a 2527-frame gap with no explanation the route machinery gave).
- Root of the QA dead end, not of the hook: the code window replaces the walk input, and the
  opening battle's trigger frame is non-deterministic across runs; `work/qa_limitforce/
  route_ext.txt` (deterministic battle F17880-25608) also failed to trigger on the hook build
  with the chord over the walk (`qa_ffwd42`: actor 0000 through the whole window). A hold that
  starts after the trigger was never isolated from a hold that overlaps the walk.
- Counter experiments (`qa_ffwd35/36`): entry counters in the cave padding proved the cave was
  entered but never completed on the pad path; the counters themselves then came back corrupted
  (0x800D170C) - the "intact" padding past the cave is game scratch at runtime in some scenes.
  Counters removed; the padding lesson went to gotchas.
- Decision: shelve. `sac_atb.py` and `verify_final.py` drop edit 5; the module, its unit tests,
  the probes and all routes stay committed for future work. Rebuild + full gate chain returned
  both sets to the released v1.6.2 bytes (hashes unchanged - the hook was never in the shipped
  image anyway; it entered the build tree after the tag).
- What resuming needs, in order: (1) a hold that starts strictly after the battle trigger,
  isolated from the walk (memory-card save loaded into a live battle, or an encounter route
  where the chord is pressed only after the actor word flips); (2) then a pump-rate measurement
  (acc jump ~9x the un-held rate inside animation windows); (3) only then re-apply edit 5.
## qa_ffwd_u: the unconditional-pump experiment, and the skip family dies (2026-12-11)
- The resumption recipe's blocker was the pad chord overlapping the walk (qa_ffwd37-42). The
  experiment removed the pad from the equation entirely: `tools/ffwd_port.py` gained
  `assemble_cave("uncond")` and `patch_engine(sac, mode)` - the same 91-word cave with the
  SIO/chord gate deleted, so every entry into the hooked store redoes it with
  `$v0 + 8*speed`. Unit gate first: `tools/tests/test_ffwd_port.py` grew
  `test_uncond_cave_pumps_with_no_pad_transaction` (store carries the pump, zero SIO0 writes,
  CR untouched, every saved register restored): 10/10.
- Build: the temporary `sac_atb.py` line chained `ffwd_port.patch_engine(atb_port.patch_engine(sac),
  "uncond")` and built `work/hooktest_u/` (all three discs, gates' verify lines OK). Runs on
  `work/qa_limitforce/route_ext.txt` with the new `tools/qa/probe_ffwd_uncond.lua` (FFI reads,
  the gotchas' rule): acc + menu/pause/mode/actor every 30 frames over F17000-26000, shots every
  240 over F18000-25200. Control: the released set-A disc 1, same route and probe.
- First launch of both runs died before boot: the PCSX-Redux AppImage exits 127 with the FUSE
  warning on this WSL2 (no FUSE mount). The extracted tree beside it runs:
  `tools/pcsx/squashfs-root/usr/bin/pcsx-redux`. Gotchas entry added.
- Control (`work/qa_ffwd_u_ctrl/`): battle triggers at F20550 (`mode=0002`), the clock ticks
  91 acc/frame while live (0x1554 per 60-frame sample), then the Wait menu-hold pause engages
  (`menu=0001 pause=00000001`) and the battle is still open at the window's end - the shipped
  behaviour, reproduced headless for the first time with the state words named.
- Experiment (`work/qa_ffwd_u/`): the same battle ticks ~107 acc/frame for ~120 frames - not
  9x - then the clock word stops advancing, the party's menu never reopens, and the battle ends
  in victory: `ffwd_u_22560.png` is the "Earned EXP and AP" screen while the control at the same
  frame is mid-battle with the command menu open (`ffwd_u_22560.png` in the control dir). The
  pre-registered gate - acc ~9x AND animations progressing - fails on both halves.
- Reading: the redone store is not the clock's only tick path, and inflating what it carries
  desyncs the battle (actions resolve against a clock the rest of the battle no longer reads)
  instead of speeding it. That kills every variant that pumps this store: hold-to-skip,
  limits/summons key-skip, any "always accelerate" clock multiplier.
- Verdict: the skip family stays shelved for good. The `sac_atb.py` line is reverted and the
  tree is back to the released v1.6.2 bytes; the uncond mode, its test and the probe stay
  committed as the experiment's record. The live levers for dead time remain the battle-speed
  dial, the shipped Haste 1.5x, and - untested - a battle-init override of the speed word
  beyond the menu's max.

## qa_ffwd_rerun and qa_ffwd_nowp: the writer-trace is blocked by the harness, not the host (2026-12-11)
- The skip-revival RE (`docs/ffwd-re-findings.md`) left one concrete lever: trace the writer of
  the cutscene display records (`0x800782F4`) with a `--debugger` hardware watchpoint during a
  forced limit episode (~f3568). Its feasibility hinged on a past-f1200 slowdown seen in one run
  (`qa_ffwd_wp_ep`) with attribution open - the operator saw the host busy, a snapshot showed it
  idle. This session settled the attribution and closed the lever.
- Two controlled runs on the idle host - `qa_ffwd_rerun` (1 rare watchpoint) and `qa_ffwd_nowp`
  (0 watchpoints), both `route_ffwd_clock` + gauge top-up on d3_junon - each hard-freeze by frame
  2200 (past the ~f1200 deceleration point `qa_ffwd_wp_ep` showed): the checkpoint log stops at
  `F 2200`, zero frames progress until the wall timeout (exit 124). `qa_ffwd_rerun`'s watchpoint
  on `0x800782F4` stays `wp=0` throughout - the freeze precedes the ~f3568 episode. The 0-wp
  freeze rules out watchpoint cost; the idle host (load 0.43, 32 cores) rules out contention.
- The contrast settles it: the JIT/dynarec run `qa_ffwd_clock` - same route, same state, same
  top-up - passes f2200 and reaches f6600 (`END consumed=true`, the wide-diff window). The game
  state is fine; the `--debugger` interpreter hangs on this battle region at ~f2200. That is the
  signature of the existing gotcha: the watchpoint-probe route from a battle state is unusable on
  this build; the dynarec cold route is the working harness (2026-12-10).
- Consequence: the writer trace is blocked by the tooling, not by analysis. It needs a `--debugger`
  watchpoint to fire during the episode, but `--debugger` freezes at ~f2200 (before the episode)
  and JIT - the only mode that reaches the episode - cannot hardware-watchpoint; the two
  requirements are mutually exclusive in PCSX-Redux. Remaining avenues (a cold-boot `--debugger`
  scripted to battle, high-rate JIT RAM sampling, static RE of the cutscene renderer) are
  open-ended and uncertain - no known-safe counter pump. Verdict in `docs/ffwd-re-findings.md`;
  the feature stays shelved.

## ffwd skip revival phase 2: static RE exhausted, RAM-mining lever tested and dead (2026-12-11)
- With the writer-trace blocked (previous entry), the user greenlit static RE of the cutscene
  renderer (`docs/ffwd-re-findings.md`). New tooling: `tools/psx_disasm.py` (capstone-based PS-X
  EXE disassembler, unit-tested) plus Ghidra 12.2 (Windows headless via `cmd.exe`; no WSL JRE).
- Static RE ran to a negative result: Findings 1-3 plus an exhaustive container sweep prove the
  sprite-record writer (`0x800782F4`) is **runtime-computed** - no built immediate in any of the
  disc's 332 modules, no static or aligned base pointer anywhere. Every address- and
  signature-based static scan is exhausted; only deep Ghidra pointer-provenance RE remains.
- A RAM-mining reopen (full-RAM episode-locked sweep of the `qa_ffwd_clock` wide diff - the one
  angle the four-counter dismissal did not cover) then found per-episode progression counters:
  the `0x800F7F50-FA4` cluster spanning the main animation and a `0x800F49D0-EC`/`0x8009DCA4`
  climax ramp. Offline characterization: the cluster is paired up/down halves (sum invariant)
  ramping in beats separated by long holds; hypothesis - a "partial lever" that would speed the
  ~27% of the episode made of ramps.
- The empirical pump test refuted it. `qa_pump` vs `qa_pump_ctrl` (ramp-gated pump, `dn.low >=
  DELTA+1`, so no borrow corruption): the pump races the beat ramps ~40-80 frames ahead of the
  control (peak 24/1 at frame 3760 vs the control's 6/19), yet every scene boundary - cutscene
  3576, climax 4533, battle resume 4862 - is byte-identical. The ramps run **parallel** to the
  script-gated critical path, not on it: ramp speedup contributes ~0% to episode duration. The
  cluster counters drive sprite position, not the scene clock.
- Verdict: every cheap lever is now dead with evidence (tick pump desyncs; the four battle
  counters are not per-episode clocks; no static writer; the per-episode cluster does not gate the
  timeline). The episode runtime lives in the cutscene script's internal timing - no single RAM
  injection point. The feature stays shelved; reviving it needs deep RE of the script interpreter
  (uncertain payoff) or a risky skip-to-end-state. Evidence: `docs/ffwd-re-findings.md`.

## ffwd skip revival phase 3: the sawtooth beat-duration timer - the last RAM shape, also dead (2026-12-12)
- The countdown sweep had bucketed 95 episode-locked words into up / down / mixed / flat but reasoned
  statically only about the DOWN bucket. Its 61-word **mixed** bucket was never pump-tested. The
  cleanest member is the sawtooth beat-duration timer at `0x800F7F04/F1C/F2C/F44`: per-beat duration
  timers where `remaining` (`F04.low`/`F2C.low`) counts down and `elapsed` (`F1C.high`/`F44.high`)
  counts up in lockstep - the sum is constant inside a beat but the duration varies per beat
  (60/7/30/90/45 units in the reference run, not a uniform `0x3c`) - ticking at ~4 frames/unit
  (15 Hz). Hypothesis: if the cutscene script waits on this timer, driving the countdown faster
  shortens the episode.
- `tools/qa/probe_ffwd_saw.lua` tests it on the d3_junon forced-limit scenario: `qa_saw_ctrl`
  (PUMP=0) vs `qa_saw_pump` (PUMP=1, DELTA=4, window 3600-4900). The pump is gated: `remaining` is
  decremented only while `>= DELTA+1` (no borrow, floor stays 1) and `elapsed` gets the matching
  `+DELTA` so the per-beat sum holds.
- **The pump fires hard and the episode does not move.** Control: `remaining` counts down beat by
  beat (`58->1` over 232 frames, then `5`/`28`/`88`/`44->1`, reloading at 3624/3960/4000/4120/4560).
  Pump: copy-0 `remaining` pins to its floor of 1 (149 of 161 samples), `elapsed` races to 1757;
  copy 1's elapsed races higher (2973) - the game reloads the two word pairs on slightly different
  schedules. The game still reloads beats under the pump (it reads the mutated state), so a
  mid-episode reload lands at 3744 vs the control's 3960 - but every scene boundary (cutscene 3576,
  climax 4533, resume 4862) is byte-identical. The timer is **parallel** to the script-gated
  critical path: it feeds the intra-episode beat-reload schedule, not the episode duration.
- Probe artifacts found and fixed this pass: the `EPEND` marker misfired at 3569 (the menu word is
  also `0000` before the cutscene starts) - fixed to require the episode to have started first,
  verified by trace against the logged menu sequence (old logic reproduces the 3569 false-fire, the
  fixed logic fires exactly once at 4862); and the pump window overshoots the episode end by 38
  frames, leaving a harmless elapsed residue (12 -> 156, then frozen) the control does not have. The
  header/pump comments claimed a uniform `0x3c` sum; corrected to the per-beat durations.
- **RAM CLOSURE: every RAM timer shape is now pump-tested and dead** - ramps (passive `0x800F1998` /
  game-owned `0x80062D18`), countdowns (display-only `0x800785D8`), cluster beats (parallel),
  sawtooth durations (parallel) - plus the tick accumulator (desync). The cutscene timeline has no
  RAM injection point in any direction. The feature stays shelved; reviving it needs deep RE of the
  cutscene script interpreter (uncertain payoff) or a risky skip-to-end-state. Evidence:
  `docs/ffwd-re-findings.md`.

## ffwd skip revival phase 4: all-module sweep - boot EXE sprite sequencer, deep RE closed (2026-12-12)
- The user greenlit deep RE (option b), the last untested static angle. Findings 1-3 and the
  container sweep had swept every module for *display-array* refs (`0x800782F4`) only; the
  episode-counter / D18 / sawtooth / tick ranges had never been swept across all modules.
- Swept every disc-1 code module (boot EXE `SCUS_941.63` + all six `.X` overlays) with a
  lui-derived reference scanner (reuses `recon_ffwd_scan.py`'s proven lui-base + ori/addiu +
  load/store tracking). Result: `BATTLE.X` 9 refs (all tick/pause battle-clock words
  `0x800F39E0/E4` - already ported in v1.6.x); `BATINI.X` / `BATRES.X` / `BROM.X` / `DSCHANGE.X`
  zero; boot EXE 81, all to the `0x80062D00-40` struct.
- Decoded the boot EXE cluster (VA `0x80045A74`-`0x80048954`, right after the display driver at
  `0x80044AC0`) into a **sprite-frame sequencer**: `[0x80062D04]` slot counter (`+1`, `andi 0x3f`
  mod 64), `[0x80062D08]` threshold (event fires when `(counter+1)&0x3f == threshold`, handler
  `0x80045A58`), indexing stride-96 slots around `0x8009AD40` (`counter*96` = `sll 1; addu;
  sll 5`) and writing per-slot sprite data; D18 (`0x80062D18`) is stored by the per-frame callee at
  `0x800462C8` - the "game rewrites it every frame" section 3's mining measured. Struct access map
  in `0x80045000`-`0x80048A00`: 13 stores / 67 loads; the slot counter and threshold are written
  *within* this function family, so this is boot-EXE-display-managed state, not an external
  per-frame rewrite.
- Verdict: the sequencer is display-side (which of 64 slots to render), consistent with the
  script-gated-timeline verdict - the hold stays script-owned, the same shape as the dead
  `qa_pump`/`qa_saw`. `[0x80062D04]` is the one episode-adjacent counter never pump-tested, but its
  prior is low. The sweep's real value is negative-and-mechanistic: it confirms from the other
  direction that **no module statically references the display array, episode counters, sawtooth or
  tick neighbours - the writers are runtime-computed**, and it names the boot-EXE sprite sequencer
  for the record. Deep RE is exhausted: no static injection point remains to find. The feature stays
  shelved. Evidence: `docs/ffwd-re-findings.md` ("Deep-RE sweep closure").

## ffwd skip revival phase 5: the early-out lever tested - inert; the wait is not the pacer (2026-12-12)
- The mechanism map left one lever untested: force the boot-EXE delay helper (`0x8003D024`) to
  return on every call. Patch `slt $v0,$v0,$a0` at `0x8003D03C` -> `addiu $v0,$zero,0`, so the
  `beqz @0x8003D040` always exits - the wait-on-clock and the timeout callbacks are skipped.
  Probe `tools/qa/probe_earlyout.lua` + `route_earlyout.txt` (d3_junon, walk right, confirm
  through the Junon cutscene beats), three dynarec arms: ctrl (EA=0), write at f1, write at f10.
- Region-load window mapped: the patch address reads `00000000` at f1, the f1 write is wiped by
  f3200, the f10 write persists (STICK f100/f1000, READBACK f3200) - the code region (re)loads
  between f1 and f10. JIT staleness excluded empirically: the EA=1 gauges diverge from control
  inside the episode window, so the patched bytes ran. Interpreter confirmation blocked by the
  known `--debugger` freeze (i0 at F2260, i1 at F2030, clock still advancing).
- Result: all three verdicts byte-identical (`t0=3414 consumed=true clk_end=0000453c
  menu=0000 pause=0000`); the clk column (`0x80051568`) identical on all 472 sampled F-lines.
  The battle gauges diverge F2600-F4730 and reconverge - the early-out shifts state (it skips
  the wait and callbacks) but changes neither the duration nor the end state. The wait is not
  what paces the episode; each beat's duration is imposed elsewhere.
- Verdict: the early-out lever is inert for its purpose; every lever named in
  `docs/ffwd-re-findings.md` is now tested and dead or inert. The skip family stays shelved.
  The only remaining avenue: what actually gates beat advancement (script step work vs display
  work vs clock threshold) - open-ended, uncertain payoff. Evidence: `docs/ffwd-re-findings.md`
  ("Early-out lever test").

## ffwd skip revival phase 6: the beat/callback contract mapped - the state machine and its state word (2026-12-12)
- Phase 5 named the remaining avenue: what gates beat advancement. This phase maps the
  beat/callback contract from the battle-state RAM dump (`work/qa_ffwd_ramdump/ram.bin`, d3 @ f10),
  closing the "identify the overlay module / helper's caller" RE target.
- Overlay module = BATTLE.X (module region 0x800A0000+). The helper's caller is the wait wrapper
  `0x8003CF2C` (boot EXE): it computes the threshold and calls the delay helper `0x8003D024`.
- Registration is a vmethod, not a direct call: `set_callback(index $a0, fn $a1)` at `0x8003D8A0`
  builds `&table[index]` and stores only on change; no `jal` reaches it. The controller object
  `[0x80051534] -> 0x80051514` is a vtable object whose slot +0x14 holds `0x8003D8A0`, so cutscene
  code registers callbacks through a vtable `jalr` - which is why an immediate-offset store scan
  for the table fills (`0x80051548..64`) finds nothing.
- The one live callback `0x8001155C` (only slot0 filled in this state) is a state machine: it reads
  halfword phase state `[0x80095DD4]` (values 0..4), bounds-checks `< 5`, and jump-table-dispatches
  (`jr $v0` over a table at `0x80010000`) to per-phase handlers - one case calls BATTLE.X
  `0x800D8D78`. Readers of the state word: `0x80011560` (this callback), `0x80012154`, `0x8001222C`,
  `0x800B3194`. Writers: zeroed by seven init/reset sites (`0x80011750 / 0x8001385C / 0x800138BC /
  0x80013B34 / 0x80013DEC / 0x80014124 / 0x80022C34`); set non-zero at `0x800144A0` and `0x800B3828`.
- Live state at dump time: clock `[0x80051568] = 0x5027`, threshold `[0x800504A8] = 0x5025` - the
  clock is already past the threshold, so the cutscene wait is not blocking at this instant.
- Gating answer: beat progression is gated by the dispatcher's (`0x8003D828`) per-tick cadence
  (clock +1 and callback fire); the phase machine advances on the same cadence. The wait helper is
  downstream (early-out proved it is not the pacer). `[0x80095DD4]` is the concrete per-beat state
  lead the prior sweep could not name.
- Still untraced: the full episode step index is not `[0x80095DD4]` (a 5-state sub-phase machine);
  the step-index layout and the handlers' phase-advance logic are register-resident, so skip-to-end
  still lacks a write target.
- Verdict (unchanged): the contract is mapped but surfaces no safe lever - the cadence is the frame
  loop's, and running dispatcher/callbacks faster than real time is the same desync class as the tick
  pump. The state word is recorded as a lead for any future skip-to-end attempt, not a shippable
  mechanism. The skip family stays shelved. Evidence: `docs/ffwd-re-findings.md` ("Beat/callback
  contract: mapping").

## Timer/Haste tick-rate QA closeout: config sweep, writer hunt, verdicts (2026-12-13)
- Closes the per-setting tick-rate question the 2026-12-09 hunk QA left open
  (`work/qa_timerrate/NOTES.md`, probe `tools/qa/probe_timerrate.lua`, sweep
  `tools/qa/run_spdsweep.sh`). PHASE-C runs C0/C128/C254 + the PHASE-D watchpoint runs (runD4 is
  the decisive one), disc-1 cold boot.
- **PHASE-C (config->SPD map):** the old blocker ("the game owns the SPD word 0x800F7DA6; the
  harness cannot win the race") dissolves once the poke target moves: the Battle Speed config
  input byte `0x8009D7BC` is poked every frame (route-reachable); the boot exe computes SPD from
  it at battle init. All three settings live on-screen: SPD 273/91/54 for X=0/128/254, formula
  `floor(65536 / (2*(floor(X*480/256)+120)))` confirmed (the old "272" was off-by-one); T0 =
  2*SPD exactly (546/182/108), CLK advances SPD/frame, the gauge fills in T0 units. The hunk's
  gauge side works as shipped at every setting.
- **PHASE-D (who writes the sustained triple):** run 2 arms watchpoints at f=17500 with a TC
  canary (0x800F49A0). The canary fires 456x; the hunk runs exactly once for e0 (battle init,
  dead path, writes 0); then T0=182/TA=91 appear between samples with zero CPU writes - sh and
  sw stores to the same addresses were caught earlier, so not a width blind spot. The sustained
  values come from the engine's own init (a non-CPU writer). The hunk's real role: the
  status-change recalculation path (re-runs via the 0x800AA434 caller).
- **Haste lands exactly; the base TA does not:** runB's windows - onset T0 182->273, TA 91->136
  (both 1.5x, the hunk's haste pair); clear returns T0->182 but TA->91 (=SPD, the engine value),
  never the hunk base 45 (=SPD>>1). So the DS/Slow-numb ratio claim (`SPD>>1` vs retail const 34
  -> 4.00x/1.32x/0.79x) stays arithmetic-only: the base-path TA landing has never been observed,
  and whether the countdown consumes TA at all is un-RE'd. The one observed base re-run (clear)
  lands the engine value - either the clear bypasses the hunk or the party-entity helper call
  clobbers `$s3` before the store; indistinguishable from logs alone.
- Docs: `docs/status.md` bullet + release-table row updated to the closeout wording (gauge side
  empirical per setting; DS-rate side static-only, Open); NOTES.md result summary + ratio table
  refreshed (273 not 272; blocker section marked resolved, kept as history).

## ffwd skip revival phase 7: the step code resolved - display builder, not pacer; avenue closes (2026-12-13)

- Scoped RE session closing the last open avenue phase 6 named ("deep RE of the script
  interpreter"). The `0x800Dxxxx` step PCs resolve to **BATTLE.X** (load base `0x800A0000`,
  gunzipped `0x538AC`, range to `0x800F38AB`; raw pull `work/ffwd_re_battle.bin`, decoded with
  `tools/psx_disasm.py --base 0x800A0000`).
- The trace region `0x800D29D4`-`0x800D32B0` is one function: the cutscene's **per-frame
  display-list builder**. Prologue loads a persistent halfword pair at `0x800D3544/46` (`lhu
  $s7/$fp` @ `0x2A04/08`); the body walks stream records (repeat counter `$t8`, back-edge
  `bnez $t8, 0x800D30D8`), emits GPU packets (LWC2/MTC2), accumulates `$s7` from the record count
  and `$fp` +2 per record (`addiu $fp,$fp,2` @ `0x3268`); the epilogue stores the pair back
  (`sh` @ `0x3274`+) and returns the advanced output pointer (`move $v0,$a3`). A range-checked
  record-type dispatch (`jr $at` default) sits at `0x32B4`+. An exhaustive `lui`+`ori` scan finds
  exactly two references to `0x800D3544/46` module-wide: that load and that store.
- Callers (`jal` scan - call targets were outside the Findings 1-3 data-reference scans): six
  in-module update sites call the builder (`0x800BA3EC/BA9C4/BAC9C/BB240/C149C/D63E4`); a wrapper
  (`0x800D2980`, five sites) delegates to sub-builders `0x800D2710/2828`; the phase handler
  `0x800D8D78` is reached by `jal` from boot EXE `0x800115AC`, confirming the phase-6 callback
  case. No data-pointer table references any of these (direct `jal` only).
- **Verdict: shelve, scope narrowed.** The builder pair is display-side state - the class the
  cluster-pump refutation already condemned (display counters run parallel to the critical path) -
  and the beat machine never reads it (phase state is `0x80095DD4`). The episode step index is
  register-resident (stream pointer + repeat counter + caller struct walk): no RAM-resident
  skip-to-end write target exists on this path. Every avenue in `docs/ffwd-re-findings.md` has now
  been tested or characterized negative - tick pump (desync), RAM timer shapes (parallel), static
  injection (none), writer trace (harness-blocked), early-out (inert), display accumulation (this
  section). The skip family stays shelved. Evidence: `docs/ffwd-re-findings.md` ("Phase 7").

## ffwd handler decompilation: corroborates the closure - no RAM-resident step index (2026-12-13)

Phase 6's one open item - "the phase-advance logic inside the handlers remain
register-resident/untraced" - is closed by decompiling the boot EXE's phase handlers, dispatcher,
jump table and state writer (Ghidra headless; `work/qa_ffwd_clock/ffwd_phase2.java`, output
`ffwd_phase2_out.txt`). The dispatcher (`0x8001155C`) reads state word `0x80095DD4`, bounds-checks it
to 0-4 and dispatches through the jump table at `0x80010000`; the state writer (`FUN_000044A0`) is a
halfword store thunk to `0x80095DD4`. The handlers carry no episode step index: a frame-tick counter,
the phase-machine core (reads `gp+0x94`, resets `0x80095DD4` to 0 at phase 5, increments `gp+0x2A8`),
a bounded 21-step display-packet builder (counter `0x80071A60`) and a sprite/palette record builder.
Episode progression is the resettable five-value sub-phase word plus GP-relative struct fields and
bounded display counters - the display-side class the cluster-pump refutation condemned. **Verdict
unchanged: the skip family stays shelved.** Detail: `docs/ffwd-re-findings.md` ("Closing note").

## ffwd dispatcher pump: ruled out by mechanism - display-side fields, not episode steps (2026-12-13)

The dispatcher pump (calling the beat dispatcher `0x8003D828` / state machine `0x8001155C` K times
per frame) was the last lever ruled out only by *analogy* - "the same desync class that killed the
battle-tick pump (`qa_ffwd_u`)." Direct disassembly of the phase core's advance logic
(`0x80022BF0-0x80022DE0`, boot exe) pins what it would actually advance: with `gp = 0x80095D40`
(gp+0x94 lands exactly on the state word `0x80095DD4`), `gp+0x214` is a 0/1 toggle (`xori
$v0,$v0,1`) feeding a two-buffer ping-pong (the buffer pointer is recomputed `gp+0x160 =
0x8006974C + beat*80`), the state word `gp+0x94` is a five-value sub-phase cycle (driven to 5 on the
beat-complete path, zeroed by the `==5` cleanup `0x80022FE0`), and `gp+0x2A8` is a wrapping byte
tally. All display-side; none is the episode's beat position - register-resident per Phase 7. The
pump advances display machinery, not the script-gated critical path: dead by mechanism, not just by
analogy. The skip family stays closed; v1.6.2 (limits/counters pause the battle clock) is the
shipped answer. Evidence: `docs/ffwd-re-findings.md` ("Dispatcher pump - ruled out by mechanism").

## ffwd restart handoff: next step documented - the cutscene script data is the one untraced layer (2026-12-13)

The deep-RE push closed with the verdict "no safe lever" (every mapped path tested or characterized
negative; the skip family stays shelved, v1.6.2 ships without it). For a fresh start, this records
the restart handoff in `docs/ffwd-re-findings.md` ("Next step (fresh start)"): the dead ends not to
re-walk, and the one genuinely untraced layer - the cutscene episode's script DATA (the beat
schedule blob in the disc containers), which no runtime avenue ever examined. First action: locate +
decode the script data; if data-driven, prototype a compressed schedule and QA against a legitimate
limit; if compiled, shelve for good. Exploratory, uncertain payoff - the verdict stands until the
script data is examined.

## ffwd script-data avenue: decode + wait-counter pump - the script VM races, the display does not; avenue closes (2026-12-14)

The restart handoff named the cutscene script DATA as the one genuinely untraced layer. Two decode
phases (`qa_ffwd_script`, 2026-12-13/14) characterized it, and the empirical pump test closed it.

**Decode.** The boot-EXE script-step player (`0x800BCB1C`; driver `0x800BC81C` loops idx 0-2, one VM
call per slot) is live during the episode with a RAM-resident slot-0 cursor (`0x8015184C`) and wait
counter (`0x8015184E`); the blob base reads from the `0x1F800024` control block. The blob
(`0x801a0010+`) is a coherent cutscene script of `f5 NN f4` wait pairs - op `f5` (`0x800BD248`) loads
one blob byte (the hold length) into the wait counter, op `f4` (`0x800BD29C`) burns it down and moves
the cursor only at zero. The durations are data-driven single bytes, not compiled. This corrects the
`qa_saw` verdict: `0x800F7F04` is the beat machine's *parallel* timer; the wait counter is a
different timer that had never been pump-tested.

**Pump test (`qa_waitpump`).** The wait counter is the extreme case of duration compression (every
hold -> 0), so pumping it tests the pump lever and the blob-patch lever at once. Control vs. pump
(four-circle recipe on d3_junon, identical state/route/disc, `route_ffwd_clock`): with `PUMP=1` the
wait counter pins at 0 (`pumped=1501`) and the cursor races ~18x (0x0c->0x5e in ~50 frames vs ~900
control) - but the episode window is unchanged (actor=3, F3580->F4510) and 33 of 34 episode
screenshots (`ep_f3570`..`ep_f4560`) are byte-identical between the two runs (md5; only the
post-episode frame differs, by idle-animation phase). The script VM reaches its end marker early and
sits there while the display keeps playing.

**Verdict.** The script VM paces a parallel setup path, not the episode wall-clock; the display is
frame-locked, paced by the beat/display machine's register-resident step index (Phase 7). holds=0 is
the extreme of compression, so patching the blob's `NN` bytes smaller cannot help either. The "one
genuinely untraced layer" is now traced and negative. With the battle-tick desync (`qa_ffwd_u`),
every parallel RAM timer (`qa_pump*`, `qa_saw`), the runtime-computed display writer (zero static
injection points), the harness-blocked writer trace, and the register-resident step index all
closed, **no safe RAM-resident lever exists.** The only remaining path is a code hook into the
beat/display machine or the display-rebuild writer to advance its frame state faster - deep,
open-ended Ghidra RE with residual desync risk. Verdict stands: shelve; v1.6.2 ships without the
skip family. Detail: `docs/ffwd-re-findings.md` ("Wait-counter pump test").

## ffwd accumulator pair pump: decoupled from timing and display - the last RAM lever dies (2026-12-14)

Phase 7's display-builder accumulator pair (`0x800D3544/46`, read at entry / written at exit of every
`0x800D29D4` call) was the one RAM-resident injection point the findings had characterized but never
pump-tested; its "output-side counter" verdict was reasoned from an exhaustive two-reference scan
(two module-wide refs, no boot-EXE reader). `qa_ffwd_acc` tests it on hardware.

**Setup.** `tools/qa/probe_ffwd_acc.lua`; four-circle recipe on d3_junon (r07 Disc 3,
`route_ffwd_clock`), fresh control + pump pair (identical state/route/disc, both exit 0). The control
reproduced the recorded baseline: cutscene F3576, climax F4535, resume F4864. Measured the pair's
natural climb inside the episode: `s7` ~1500/frame, `fp` ~630/frame (the builder's own per-frame
accumulation). The pump arm adds rate-matched increments per frame in the episode window (`+1500` to
`s7`, `+630` to `fp` - doubling the builder's climb), stopping at episode end so the resumed battle
stays clean.

**Result: the pump lands, and nothing consumes it.** EPEND F4864 in both runs - every MENU/PAUSE
transition identical frame-for-frame; doubling the climb rate moves the episode window zero frames.
All 44 episode screenshots (`ep_f3570`..`ep_f4860`, every 30 frames) are byte-identical between the
runs (md5), and they show real cutscene content (the limit energy-sphere over the battle HUD), so the
comparison is not vacuous. Yet the pump arm's `s7` climbs ~2600/frame vs the control's ~1500 and
matched-frame values differ - the write lands and the builder reads it back (the carry is real).
Post-episode the pair freezes at the pump's last value (`00bb8/004ec`) vs the control's game-zeroed
`00000/00000`: the pair is per-episode, reset at the episode boundary.

**Verdict.** The accumulator is the display builder's record tally - loaded, accumulated and stored
every frame, but consumed by neither the episode's pacing nor its rendered output. Not even
display-side in the sense of driving pixels; a dead-end counter. This corroborates Phase 7's reasoned
verdict ("display-side state the beat machine never reads") with hardware evidence and closes the last
untested RAM lever. With `qa_waitpump` (script VM races, does not pace), `qa_saw` (parallel sawtooth),
`qa_pump*` (parallel ramps), `qa_ffwd_u` (tick pump desyncs) and the zero-static-injection-point
sweep, **every RAM-resident lever is now empirically dead on hardware.** Verdict stands: shelve; the
only remaining path is a code hook into the beat/display machine (open-ended Ghidra RE, residual
desync risk). Detail: `docs/ffwd-re-findings.md` ("Accumulator pair pump test").

## ffwd RE handoff: organized reference for the shelved animation-skip investigation (2026-12-14)

The deep-RE push closed 2026-12-14 with every RAM-resident lever empirically dead; the user asked
for full documentation ahead of launching a fresh session. `docs/ffwd-re-handoff.md` is that
document: the organized fresh-session reference that synthesizes the chronological evidence in
`docs/ffwd-re-findings.md`. Sections: the verdict and the pacing mental model (what actually paces
the episode - the frame-locked beat/display machine with its register-resident step index, plus the
critical-path-vs-parallel diagram); the complete dead-end table (15 levers, address, probe, verdict,
why - the do-not-re-investigate map); the RAM and code address/structure maps; the harness
constraints (what can and cannot be observed: the `--debugger` Junon freeze, the JIT watchpoint
block, the dynarec poke-void, the crawl); the toolchain and reproduction (committed vs ephemeral
artifacts - `work/` is gitignored - plus regenerating the boot exe, BATTLE.X pull, RAM dump, QA
states, PCSX-Redux; `psx_disasm.py`, Ghidra-via-cmd.exe, the emu.py harness, the four-circle
recipe, build/gate commands); the one remaining path (register-resident step-index code hook) with
its risk and the verification bar any build must clear; and the artifact index.

Pointer wiring: `AGENTS.md` Pointers gains the handoff line; `docs/ffwd-re-findings.md` gains a
banner cross-reference. Docs-only change; no code, probes or build inputs touched.

## r07 release image: Dec 13 experimental overwrite, non-reproducible rebuild, delta-applied recovery (2026-12-14)

The ffwd docs commit was blocked at the release gate: `check_release` flagged all three r07 image
sha1s against the table. Diagnosis: the r07 folder had been overwritten on Dec 13 13:22 by an
experimental build (`work/sac_atb_tree_d*` 13:21-13:23, no log kept) - `verify_final` caught it:
BATTLE.X/font/DAT canonical but SCUS_941.63 not the Wait-default edit (381-byte diff; instructions
written into the exe's zero padding at file offset 0x3c17c+, an exe-level hook cave). A clean
rebuild (the AGENTS.md command; `verify_final` 15/15 OK) still missed the table sha1s: two
consecutive same-day rebuilds produced different image bytes (d1 pre-fixedc `0d96c0fb...` vs
`4cba822c...`) - the build is not byte-reproducible, so a table sha1 can only be met by the
original bytes, which the published deltas encode. Recovery: built xdelta3 (jmacd/xdelta +
liblzma dev headers extracted without sudo; LZMA secondary is required to decode - a plain build
fails with "unavailable secondary compressor"), installed at the gitignored `tools/xdelta3`,
applied each `dist/sac-ctb-chicago-color-r07-discN.xdelta` to its `work/sac` base over the
release folder. Gates after: `verify_final` 15 OK, `check_release` 0 mismatches, `--roundtrip`
6/6 round-trips ok (under WSL python3 - the ELF xdelta3 does not run from Windows Python). The
scratch rebuild was removed; the Dec 13 experimental image is gone (its hook family is documented
dead end territory - `docs/ffwd-re-handoff.md`).

## ffwd display-emitter map: the five unmapped builder call sites are stateless per-frame emitters; BATTLE.X half of the §7 hook target closed (2026-12-14)

The handoff named "the BATTLE.X display builder (`0x800D29D4`) and its callers" as the last untraced
surface, and five of its builder call sites had never been characterized (`0x800BA3EC`,
`0x800BA9C4`, `0x800BAC9C`, `0x800BB240`, `0x800C149C`). This session mapped all five plus the
caller chain above them, statically (capstone: backward `jr $ra` boundary scan, whole-module `jal`
xref + word-ref scan, per-function disassembly). No emulator run was needed - the question was
structural, and the answer closes the BATTLE.X half of the §7 hook target.

**Result.** Every one of the five is a stateless per-frame display emitter: `0x800BA360` (generic
record emitter, called from ~48 sites in the sprite-record type dispatcher `0x800B9568`),
`0x800BA598` (per-member renderer, two builder calls), `0x800BB030` (per-member second layer),
`0x800C1394` (texture/palette record emitter, called from `0x800C14C0`). They read current
battle/member/sprite state - the party-member walks (stride `0x74` over `0x8015120C`, stride `0xB9C`
over `0x80151909`, gated by per-member flag bits) and the sprite-record type dispatch - and write
display records into the list at `[0x801517C0]+0x70`, chained through `[0x80163C74]`. Above them:
the party-HUD gate `0x800B83C4`, the display-mode dispatcher `0x800B8438` (mode word
`[0x80163C7C]`, jump table `0x800A0614`), the display driver `0x800B7FDC` (17 sites from scene
functions `0x800B30E4`/`0x800B33A4`/`0x800B6D6C`), the last reached from the battle-main-loop
region (`0x800A3404`/`0x800A4B0C`).

**No episode step, beat position, or frame counter exists anywhere in this chain.** The "caller
struct walk" the handoff attributed to the display builder is member-by-member iteration, not
beat-by-beat. This corroborates dead-end #11 (the accumulator tally), the handler decompilation and
the script-VM decode from a fourth angle.

**Consequence.** There is no frame-advance site on the display side to hook, and the display output
path is now fully mapped (base `[0x801517C0]+0x70`, chain `[0x80163C74]`). The remaining path is
unchanged and unchanged in kind - the boot-EXE phase machine's register-resident beat position -
deep, open-ended Ghidra RE, coarse verification only, residual desync risk. Verdict stands: shelve.
Detail: `docs/ffwd-re-findings.md` ("Display-emitter map"); handoff §2.1/§3 #16/§4/§7 updated.

## PHASE-E bit-9 landing: the DS/Slow-numb rate claim lands in RAM - tick-rate QA fully closed (2026-12-14)

The last open item of the timer-rate QA: the hunk's Death Sentence / Slow-numb branch (`$s3 =
SPD>>1` at 0xEA04) had never been observed landing - sustained and haste-off TA both read the
engine's SPD, never SPD>>1 (NOTES addendum 2). PHASE-E (`tools/qa/probe_timerrate.lua` PHASE=E;
runner `tools/qa/run_bit9sweep.sh`; analyzer `work/qa_timerrate/analyze_bit9.py`) forces
status-word bit 9 (0x200 - the hunk's DS/Slow-numb gate, decoded from the patched image: the dead
gate is `(SW | state-forced) & 0x401`, bit 9 selects `(SPD, delta, SPD>>1)`) on e0 every frame and
samples the triple through the recompute events. Three runs (SPD_X 0/128/254 -> SPD 273/91/54),
disc-1 opening-battle route, all exit 0, ~135 s each (first runs on the Windows-native
`tools/pcsx/pcsx-redux.exe` harness path; the runner falls back to it when the WSL extraction is
absent).

**Result.** Landing prediction HIT at every setting, on the identical frame (f=18264 - the first
SIDE flip after the battle clock starts; the clock is frozen through the intro, then advances
+SPD/frame and flips SIDE every 4 frames): base pairs (546,273)/(182,91)/(108,54) = (2*SPD, SPD)
exact; landings (273,136)/(91,45)/(54,27) = (SPD, SPD>>1) exact. The rate claim lands as gauge
accumulation, live: the acting side's gauge word (0x800F49F8+40*SIDE+4*e) adds TA per running
frame and resets on the flip - E0 raw 273/frame before landing, 136/frame after (f=18261-63:
111/222/333; f=18265+: 88/110/198); E128 91 -> 45/frame. TA vs the retail $s3 constant 34:
4.00x / 1.32x / 0.79x - the module's claimed 4x / 1.34x / 0.79x (1.34 = 91/68 untruncated; the
measured TA is the truncated 45). Forcing the bit during the intro changes nothing (NOLAND 121 f,
bit verifiably set): recompute is event-driven only. Clearing does not instantly restore: E0/E254
returned to the engine base pair on the next flip (546/273, 108/54 - engine values, never the
hunk base-path SPD>>1, consistent with addendum 2); E128's wheel entered a wait (SIDE=0 for 121 f
while TC ran and the gauge kept the latched +45/frame) and the stale (91,45) persisted. e4 (bit
never forced) stayed (182,91) through e0's landing - its recompute at the same flip takes the
base path and is value-identical.

**Verdict.** The v1.6.0 timer/Haste rebalance is now fully empirical: Haste 1.5x (runB),
per-speed T0=2*SPD (PHASE-C), DS/Slow-numb rate at all three settings (PHASE-E). The tick-rate QA
item closes; status.md's "DS-rate scaling static-only (Open)" row and the "Remaining open"
sentence are updated. Fidelity caveat, flagged since the start: the bit is RAM-forced, not a
natural Death Sentence / Slow-numb cast - the hunk reads the game's own bit, so the recompute path
is the game's, but no natural cast was sampled. Detail: `work/qa_timerrate/NOTES.md` (addendum 3).

## User ruling: the animation speed-up and skip feature is not shelvable (2026-12-14)

**Decision (user, 2026-12-14).** The L1+R1 animation speed-up / skip feature (queued improvement
#2; `tools/ffwd_port.py` edit 5 and its successors) is **never to be shelved**. Every prior
"shelve / INVESTIGATION CLOSED" disposition in `docs/ffwd-re-findings.md`, `docs/ffwd-re-handoff.md`
and `docs/status.md` is overridden by this ruling. The user has not given up on the feature and
wants a working solution found. The handoff's former "Honest recommendation: shelve" is withdrawn;
its §7 code-hook path is now the greenlit go-forward.

**What changes, and what does not.** The dead-end evidence stands unchanged: every RAM-resident
lever is empirically dead on hardware (battle-tick pump desyncs - `qa_ffwd_u`; the beat cluster,
sawtooth, script-VM wait counter and builder accumulator pair all pump parallel to the episode -
`qa_pump*` / `qa_saw` / `qa_waitpump` / `qa_ffwd_acc`), and the display writer is runtime-computed
with a harness-blocked trace. What changes is the **disposition**: shelving is no longer an
available outcome. The feature stays an active work item; the §7 code hook into the boot-EXE
beat/display machine's register-resident step index is greenlit rather than opt-in, and RE work
continues on it with findings documented as they are made.

**Standing constraint (unchanged).** "Not shelvable" is not "ship anything." The desync-safe
verification bar still governs any built hook: a legitimate limit episode must still trigger,
complete, and hand back to battle cleanly (damage numbers shown, menu reopens, no victory
mid-fight), with the episode visibly shorter. A hook is not shipped as a patch feature without
hardware proof it is desync-safe. That gate is an engineering requirement, not a reason to shelve.

## qa_beat: the beat word is dormant in the tested episode; the pacer is BATTLE.X-side (2026-12-14)

The beat machine decoded in the previous entry (core `0x80022B5C`, sub-handlers `SUB_21F58`/
`SUB_212A8`, inner table `0x8001032C`, word map in findings "Beat machine decode") got its hardware
verdict this session: `tools/qa/probe_beatforce.lua` ran a control plus two force arms (FORCE=1
beat=255 in state 3, FORCE=3 beat=0 in state 2) on the d3_junon four-circle recipe. All three arms
ended the episode at EPEND 4864 with 44/44 episode screenshots byte-identical; the force words
verifiably landed (ST lines show them), so the negative is real, and the harness proved
deterministic (per-frame md5 diff 0 between arms).

The trajectory shows why: state 2 dwells F2457->F4796 (the whole episode) with `delta` = 0 in every
sample - the episode-start path that arms `delta = -6` never runs in this recipe, so the beat loop
has nothing to accumulate - and the state-3 exit ignores beat in control too. The pace is
BATTLE.X-side: episode start is `0x800B37EC` (writes state 2 from BATTLE.X), the state-2 handler
`0x800D8D78` gates on `[0x800F1990] == [0x800F8368]` and does per-frame display work on the member
struct, and the episode-end state=4 write at F4796 has no known-form writer (no `jal` caller and no
data pointer to the `0x800144A0` thunk in either module; not the state==3-gated `0x8002166C`) - a
pointer-resident store, statically indistinguishable. Ranked next candidates: watchpoint on
`0x80095DD4` under `--debugger` on the Disc 1 opening-battle recipe (traces fine per handoff §5);
pump-test the member bytes `[0x801517C0]`+0x19/1A/1B; the gate handshake words. Detail: findings
"qa_beat verdict"; disassembly `work/ffwd_re_battle_pacer.txt`.

Same session, later: the two ranked follow-up candidates died pre-flight, without an emulator run.
`0x80043F6C` packs the member bytes +0x19/1A/1B into one RGB word for a virtual color setter (disasm
`0x80043FBC-0x80043FD8`) - pumping recolors, cannot pace. And `0x800F1990` is a mirror: the sync
routine `0x800D90B0-0x800D90E8` re-stores `0x800F8368` into it on mismatch (`sw` at `0x800D90E0`),
and `0x800F8368` has no direct-form writer in EXE or BATTLE.X under an aligned-word xref (lui-imm +
signed offset, base-agnostic). Address fix in this entry: the gate word is `0x800F8368`
(`lui 0x8010; lw -0x7C98`); it was first written `0x80088368`. The ranked path reduces to the
watchpoint on `0x80095DD4` under `--debugger`, Disc 1 opening-battle recipe. Commits `fc62bc7`,
`a14e8e4`.

## qa_watch_d1: watchpoint on the state word, Disc-1 recipe - debugger tolerated; the opening battle has no episode (2026-12-14)
The §7 watchpoint step ran on the Disc 1 opening-battle recipe (`work/qa_watch_d1`, `watch.lua`,
`--debugger`, window `0x80095DD4-5`): the route tolerates the interpreter (final frame 24978,
no freeze - the ~f2200 Junon freeze is recipe-specific) and the run enumerates every distinct
writer of the state word in this recipe: BIOS init (`BFC02B7C` byte, `BFC0D864` kseg1-alias
word), the boot BSS clear (`0x800110D0`, word sweep `0x80062E0C-0x8009FE94`), the zero sites
(`0x80011750`, `0x80014124`, `0x80013DEC`), the non-zero thunk (`0x800144A0`) and the battle
start (`0x800B3828`, state 2, f17995). No further write to route end: **the opening battle
contains no cutscene episode** - there is no state=4 episode-end writer to catch here, and the
episode machine is battle-cutscene-only (the opening field scenes never touch the word).
The forced-limit recipe (`work/qa_limitforce`) cannot supply one either: its own control
established the missing cinematic is a vanilla artifact (SAC v1.0.5 behaves identically -
byte-forcing the party struct gets the UI but the executor never starts the sequence). So the
watchpoint is armed but has no recipe: an episode requires a *legitimate* limit (earned level
and a filled bar), i.e. a user save state at a legit point, or progression to a battle where
one exists. Per the user ruling the feature stays open; this is the blocker, named.

## ffwd session 2: writer census closed negative; gp struct mapped; watch recipes finished - the episode-end writer is BATRES.X `0x801B0964` (2026-12-14)

Session-2 evidence (findings appendix "Session 2 (2026-12-14, continued)") and its continuation:

- **Census negative.** Full-module writer census (both discs, kseg0 + kseg1 alias, `lui`/`ori`/
  `addiu`/`move`/`addu` chains): 13 access sites to `0x80095DD4`, none stores 4; constant-
  materialization hits build `0x80095DDC` as an argument, not a store. RAM-diff pointer provenance
  (`qa_ep_ptr`): zero pointer words at the transition frames - the base is materialized through an
  untracked chain.
- **Second gp struct mapped** (`0x80062D44`, set `0x80011140-44`): 8-slot beat-event ring
  (`0x80062E10-E18`, push `0x80014B54`, wrapper `0x80014BE4` with no static callers, reset
  `0x80014C64`), episode-end countdown (`0x80062EA8`, -3/frame from 100; rate `0x80062FF4`),
  per-frame noise words. Lever deaths on this struct: early episode-end desyncs (`qa_ep_skip`:
  display frozen, battle never resumes), neighbours static across the 2->4 transition (`qa_ep_nb`),
  no pacer-shaped word during playback.
- **Watch recipes finished.** Menu-mashing tails (`qa_watch_d1b/c/d`) never win the opening battle
  - the cursor parks on the Item row and cycles the submenu; no state write past battle start. The
  proven-victory route (`work/qa_limitforce/route_ext.txt`, `qa_watch_d1e/f`) completes the
  episode lifecycle on Disc 1: `0->3->0->2` at battle start, **`2->4` at f21567**, `4->0` cleanup
  at f24443.
- **Writer identified.** `qa_watch_d1e`'s new PC `0x801B0964` is BATRES.X (load base `0x801B0000`,
  window match at file offset 0x928 - a module outside the census set): `lhu $t0, 0x10($sp)`;
  `lui $at, 0x8009`; `sh $t0, 0x5DD4($at)`; then `==4` -> `jal 0x80022DE4` (EXE episode-end
  handler), epilogue restores `$ra` from `0x84($sp)`. The write is unconditional once the block
  runs; the value arrives in a stack slot from the caller.
- **Caller wall.** No `jal` into the function-entry range from any Disc-1 `.X`; no `lui 0x801B` +
  `ori` pointer materialization in any code module; no function-pointer word in BATRES/BATINI/
  SCENE.BIN/CO.BIN/EXE. The gate that fires the writer is a runtime-built pointer - the same wall
  as the gp-struct wrapper. Next avenue: RAM-side trace of the pointer store, not a code census.
- Feature stays open per the user ruling; v1.6.2 unchanged.

## ffwd session 3: the caller gate is mapped statically - no RAM pointer store exists to trace (2026-12-15)

Session 2's open question was the writer's caller gate, believed to sit behind a runtime-built
pointer ("RAM-side trace of the pointer store, not a code census"). This session closed it with one
live capture plus a corrected static census; the census was wrong, not the game.

**Capture.** `probe_ep_caller` (on-write hook at the writer store BATRES.X `0x801B0964`, victory
route, build-dir image, cap 27500) HIT once at f26047: `$t0` = 4, `$at` base = `0x80090000` (the
static `lui` at `0x801B0960` - the store base is an immediate, not a RAM pointer), `$ra` =
`0x801B095C`, and the stack window gave the caller's continuation at `[sp+0x84]` = `0x800A1734`
plus the value slot `[sp+0x10]` = 4 and the handler word `[sp+0x00]` = `0x800A3354`. (The
root-copy image ends the route at f21567 - the image-timing divergence record stands.)

**Chain.** EXE `0x800146C4`-`0x80014730` mode-5 arm builds the gate pointer inline
(`lui`+`addiu` `0x800A1158` at `0x80014710`-`0x8001471C`), calls `0x80014658`, which runs the
segment-setup triple (`0x80014578`/`0x800145BC`/`0x80015CA0`) and `jalr`s it. The gate
(BATTLE.X `0x800A1158`-`0x800A1790`) runs the same triple with `0x801C????` args and the handler
`0x800A3354`, then `jal 0x801B0000` at `0x800A172C` into the writer function. There is no RAM
function-pointer store anywhere: the pointer is an inline immediate, so the pointer-word censuses
missed it and the RAM-trace avenue is void. A corrected LE census also found two other static
entries into `0x801B0000` (scene-dispatcher cases `0x800D0DF0`/`0x800D0E10`, per-frame member
args) and mapped the per-member BATRES entry clusters at `0x800C69xx`-`0x800C70xx` /
`0x800CBxxx`.

**Why the censuses missed.** Two formula errors, now a skill-gotcha entry: on-disk code bytes
(EXE text, `.X` gunzip streams) are little-endian while live RAM is big-endian, and `jal`/`j`
targets are kseg0-absolute (`0x80000000 | field<<2`), not module-base-relative. The session-2
"no jal into the entry range" and "no lui 0x801B materialization" claims both fall to this: three
real jals into `0x801B0000` exist, and the gate pointer is a `lui 0x800A` + `addiu` pair.

**Verdict.** Unchanged and narrower: nothing pumpable appears - forcing or early-calling the gate
is the `qa_ep_skip` desync. The open question is now exactly the EXE-side trigger timing of the
mode-5 dispatch (when the dispatch loop invokes slot 5), which is handoff §7 territory; the
greenlit deep-RE budget and the coarse verification bar stand. Docs synced: findings "Session 3
(2026-12-15)", handoff head/§1/§4.1/§4.2/§5/§7, skill-gotchas endianness entry.

## ffwd session 4: the episode-end handshake fully mapped; BROM.X owns the phase words; the EXE-side trigger is condition-driven (2026-12-15)

Session 3 left the open question as "the EXE-side trigger timing of the mode-5 dispatch". This
session traced the whole EXE-side trigger chain statically (LE decode of the Disc-1 boot-exe text
and the gunzipped disc modules; `tools/psx_disasm.py` + capstone) and closed it. Full evidence:
findings "Session 4 (2026-12-15)". Summary:

- **BROM.X (base `0x80090000`) owns the shared phase-word band** (text to `0x800906CC`, data
  `0x80094078`; BSS = `0x80095xxx` subphase/flags/beat + `0x8009C560` + `0x8009D274`-`D286`).
  Ownership is by address range; writers are cross-module (EXE director/helpers, BROM handler,
  BATTLE.X gate tail, the BATRES writer through the `0x80090000` base).
- **C560 (`0x8009C560`) is the scene-phase handshake; all ten writer sites mapped:** director A
  `0x80012170` (=1, bit14 + subphase drained) / `0x80012190` (=3), director B `0x80012200` (=2 on
  `[0x80071E28]==1`) / `0x800124FC` (=1, ==0) / tail `0x8001272C` (=1, default), helper #2
  `0x80011B08` (C560 <- `[D278]`) / `0x80011B28` (=1 if was 0), BROM handler `0x8009012C` (=2) /
  `0x8009013C` (=1), gate tail `0x800A1760` (=1, closes the handshake).
- **The EXE scene director `0x80011C1C`** (trampoline `0x80011160`, task-style entry ending
  `break 0,1`; `$s3` = `$s0`-61 = scene-status byte): block A gates on the `0x80095DDC` bits
  (bit14 spins subphase==0), block B switches on the episode-end request word `[0x80071E28]`
  (1 -> C560=2), tail dispatches on `[$s3]` (5 / 0x1a / 0xa / default -> snapshot reset or
  helper #2).
- **Helpers:** #1 `0x800119E4` (member-table snapshot -> `D27A`-`D286`, `[0x8009A05C]` clamp),
  #2 `0x80011AEC` (writeback to the `0x8009ABF8`-`0x8009AD2C` band, C560 <- `[D278]`), reset
  `0x80011BB4` (zero snapshot), companion `0x800112E8`.
- **Scene body `0x800111E4`** (64 KiB frame) runs the convergence loop `0x800146A4`: C560==2 ->
  zero subphase + episode-end gate path; ==4 -> drain + cleanup `0x800A00CC`. The gate tail sets
  C560=1, closing the handshake.
- **Verdict: unchanged.** The trigger is condition code, not a frame counter - every C560 writer
  is a condition; forcing C560=2 early is forcing episode-end = the `qa_ep_skip` desync
  (empirically demonstrated). No new pumpable lever. The static map is now complete across every
  layer (display emitters, beat machine/script VM, episode-end handshake, gate, module ownership).
  The remaining deep-RE target per the 2026-12-14 ruling is unchanged: the BATTLE.X-side per-frame
  episode pace under a legitimate recipe - blocker stands (no recipe; the opening battle hosts no
  episode). Open items recorded (non-critical): writer of `[0x80071E28]==1` (not a fixed-store
  pattern; pointer/memset suspected), caller of BROM `0x800900CC` (pointer-resident), BATINI.X
  base. Docs synced: findings "Session 4", handoff head/§1/§4.1/§4.2/§7/§8, status session-4
  bullet, TOC line above.

## ffwd session 5: the hook cave goes off live EXE padding; the opening is wall-clock paced on this host; state-in is stale across rebuilds (2026-12-15)
- **qa_nav1 killed the cave counters.** The D_ENT/D_GATE/D_TO region (`0x8004BB78`-`0x8004BB80`,
  the EXE "zero padding" the counters lived in) is live game string data at runtime: the gate word
  reads back as ASCII bytes, and the cave's per-entry bump was writing bytes into live text. The
  counters are gone from `tools/ffwd_skip.py` (`_data_word`, `_DATA_HI`, `_DATA_OFF`, the `D_*`
  constants, the bump call sites and the data-base `lui` line); the cave now touches only the SIO0
  registers (CR/DR), the clock word `0x80051568`, and reads the state word `0x80095DD4`. Tests
  followed (`tools/tests/test_ffwd_skip.py`: region test, `$at`-offset test, loader, counter tests
  removed; 11 pass, suite 17 pass, ruff + mypy clean). `tools/qa/probe_chord.lua` no longer reads
  the counter words.
- **Cold-boot `$v0` contract (same phase, earlier today):** both cave exits left the reloaded clock
  value in `$v0`, but the body's first instruction past the hook is `lw $v0, 0x1568($v0)`, which
  needs the delay slot's `0x80050000` base; the cave re-establishes it before resuming. Regression
  test `test_resume_leaves_v0_as_the_page_base` asserts the register contract on every path.
- **The opening is wall-clock paced; this host's frame scale is not comparable to 2026-12-10's.**
  `work/qa_plain_150k` (patched image, no probes) and `work/qa_base_open` (stock SAC v1.0.5 base
  image) both sit in the credits at f60000/f150000 (base at f40000): the opening consumes wall
  seconds and this uncapped host burns ~460-480 guest frames per wall second, so the Dec-10
  frame-scale numbers (menu f18254, battle f17880, the 553-vs-2339 chord spans on state-in
  `d3_junon`) describe that host, not this one. `work/qa_nav3_1`/`_2` (260k frames) died on emu.py's
  default `--timeout 300` (exit 124 at f155k); `work/qa_nav6_1`/`_0` ran 300k frames with
  `--timeout 1600` and were still in the credits at f300000 (~10.5 min wall), cards advancing
  (every shot distinct). `tools/qa/probe_opennav.lua` now taps START on even 600-frame beats and
  CIRCLE on odd ones (a circle-only tap never left the title; qa_nav1).
- **State-in QA is invalid across a rebuild.** `work/qa_states/d3_junon.state` loaded on the rebuilt
  ROM: emu.py warns it "carries the old build's code and text pointers", and both chord arms
  (`work/qa_nav4_1`, `work/qa_nav4_0`) idle - state `0000`, menu `4000000`, clock retail ~1/frame
  for 8000 frames: the state's code region replaces the hooked exe and the scene machine never
  resumes. The `work/qa_ffwd_capture` recipe is valid only on the image that captured it.
  Disc-3 boot (`work/qa_nav5_probe`) shows the same opening credits at f6000, so no disc reaches an
  episode early; `work/qa_spu8` (SPU Mute + Speed 8) does not change the opening's pacing either.
- **Deltas regenerated for both sets after the counter-removal rebuild.** `tools/xdelta3` is a
  Linux ELF, so `release_patch.py`/`check_release.py` must run under WSL python on this host
  (`wsl python3 -X utf8 tools/...`); `check_release --roundtrip` round-trips all six deltas
  (`d1..d3 sac-ctb-chicago-color{,-r07}: round-trips ok`). The 18 remaining mismatches are the
  README/release-notes tables lagging the new hashes - they update at the version decision, not
- **Forced-state mechanism proof is dead too (`work/qa_forcest_1`/`_0`).** Driving the beat
  state word to 2 by hand over the idle opening hangs the scene machine: the clock freezes on a
  garbage word, then zeroes, and both arms only end on emu.py's timeout. The game consumes the
  word and sets it only when a real episode opens - which is exactly why the hook gates on it.
  Amplification evidence therefore stands on the unit-level cave simulation
  (`tools/tests/test_ffwd_skip.py`: held chord + live state -> clock `CLOCK0 + 1 + K`) plus any
- **qa_nav7 closes the arena negative: 800k frames (~28 min wall) and still in credits.** The
  long-horizon run (`work/qa_nav7`, probes opennav+limitconfirm+chord, shots every 40000) ended
  its frame budget inside the credits - every shot distinct, cards crawling, zero battle or
  episode words ever. The opening on this host does not complete inside any sane headless
  budget, so the episode-QA bar cannot be met by playthrough here at all. What hardware proof of
  the hook still needs: a host or emulator config that paces the opening in frames (the
  2026-12-10 tuning host reached the menu at f18254), or a state captured from the image under
  test at a moment when an episode is live - and capturing that state needs one such moment
  once. The implementation, the build gates and the unit-level amplification proof are unchanged
- **Release decision 2026-12-15 (user): HOLD, version reserved as v1.7.0.** The images keep the
  hook bytes and both sets are rebuilt and gate-green, but nothing is tagged or published until the
  hardware episode proof exists (a frame-paced host, or a mid-episode state captured from the
  image under test); the user offered a manual playtest as that proof. The README/release-notes
  tables stay the published v1.6.2 record, so their hashes against the current dist artifacts are
  expected mismatches until the v1.7.0 publish rewrites them.
  by this; the ship decision is deferred, not shelved.
  real-episode run the arena allows.
  before it.

## ffwd chord QA retest: the hooked dispatcher store is dormant in the resumed limit episode; the native chord path is the live lever (2026-12-15)
- Rebuilt both sets with the L2+R2 chord (`tools/ffwd_skip.py` `RAW_CHORD 0x0300`) and deleted the
  superseded L1+R1 stems - two stems per disc is exactly the stale-image class behind the
  playtest confusion. Gates on the rebuild: verify_kernel 1680/1680 x3 (r07 set), verify_final
  ALL VERIFIED, FIELD TEXT GATE ok.
- Chord QA on the rebuilt image (`work/qa_chord_held` / `qa_chord_ctrl`; d3_junon + save57
  memstick, four-circle limit recipe, `probe_chord.lua` CHORD=1 vs 0): episode lengths identical
  (EP_START f2457, EP_END f3876 in both arms) - the hook did not amplify.
- Word trace (`work/qa_chord_held2`, probe logs gate/pad words every 10 f): gate word
  `0x8003D854` constant `0xAC221568` through the episode - the dispatcher clock store the hook
  intercepts never runs in this scene class, so the cave is never entered; pad word
  `0x80062D78` = `0x20032003` constant with bits 8/9 low - the pad override DOES reach the game's
  pad word; clk `0x80051568` advances at retail rate.
- The pre-hook baseline on the same scene (`qa_chord1`/`qa_chord0`) fast-forwards natively on the
  chord (553 vs 2339 f): the game's own chord-responsive fast-forward path is live in this scene
  class. The hook's injection point is not.
- Entry point for the next session: find the live pacer / native chord path for the resumed
  battle-limit episode (writer of clk `0x80051568` in this scene, or the game's chord read that
  shortens it) and re-target the amplification there. The §3 dead ends stand; the §7 verification
  bar and the 2026-12-14 never-shelve ruling govern.
## ffwd hook safety closure: a 12-variant hang bisect kills every clock-preserving cave shape; edit 7 is pulled and both sets rebuild hook-free on the v1.6.2 stack (2026-12-15)
The chord QA retest above was re-read against its own traces and retracted in part (handoff §8):
the "rebuilt image" it QA'd traced the retail site word `0xAC221568`, so that image carried no
hook, and "identical episode lengths" measured nothing. The remaining question was whether the
hook is safe to ship at all. It is not, on the QA emulator: twelve cave shapes run against the
mid-episode restore `work/qa_ffwd_capture/d3_cap3600.state` on PCSX-Redux (JIT, and the shipped
shape also under the interpreter) split cleanly - every shape that preserves the dispatcher's
clock semantics (store `+1`, or `+1+K` behind the gate) hangs inside the first post-restore
frame; the only survivors are degenerate shapes that clobber the clock word on purpose
(min/M2/M3) or never execute the cave (retail-site control). Stack-save shapes hang with
net-zero register clobber; branchless stackless shapes hang with `$v0` re-established at resume;
no mechanism fell within budget. A shipped hook that hangs the repo's own QA emulator on a legal
save-state load, with its amplification never observed end-to-end through the code path, fails
  the ship gate: **edit 7 is pulled** - `sac_atb.py` stops calling `ffwd_skip.patch_exe`,
  `verify_final.py` stops pinning it, the disc stem loses "+ L2+R2 accel", and both sets are
  rebuilt hook-free on the v1.6.2 stack (gates: verify_kernel 1680/1680 x3, verify_final ALL
  VERIFIED, field-text ok). The rebuild is not a byte-return to the published record:
  `sac_atb` builds are not byte-reproducible (skill gotchas), so the tables carry this
  rebuild's sha1s and the published v1.6.2 bytes stay the published deltas + SHA256SUMS.
  The clock lever itself stays proven by direct poke (`qa_clkamp_*`:
  K=2 triples the clock-gated fraction, victory frames byte-identical), so `ffwd_skip.py`, its
  unit tests and the probes stay in tree; the skip/speed-up item stays open under the
  2026-12-14 never-shelve ruling, with the one recorded door being a hook shape that survives
  a mid-episode restore on PCSX-Redux or DuckStation-side safety proof. Detail:
`docs/ffwd-re-findings.md` ("Session 6: hook safety closure").

## Release v1.6.3 (2026-12-16): the hook-free v1.6.2 stack, published after playtest

- The user playtested the 2026-12-15 hook-free rebuild (both sets, v1.6.2 stack minus the pulled
  L2+R2 candidate's bytes) and confirmed cold-boot Wait-by-default (issue 1 closed, `cd52615`).
  Ruling: publish it as a patch release - third digit - so v1.6.3 becomes the published record.
- Gates re-run on the on-disk images, all green: `verify_kernel` 1680/1680 on all three r07 discs;
  `verify_final` ALL VERIFIED (both sets); `verify_field_text` FIELD TEXT GATE ok (482 fed maps per
  disc); `fixedc` 0 sectors fixed on all six images (already normalized 2026-12-15 - the bytes on
  disk are the playtested bytes); `release_patch` regenerated both sets' deltas (set A
  6,823,760/6,823,476/6,823,537 B; set B 6,806,281/6,806,263/6,806,077 B - the same sizes as the
  2026-12-15 regeneration); `check_release --roundtrip`: all six deltas reproduce their images,
  0 mismatches.
- Docs re-pointed at v1.6.3: the README Release sentences and both hash tables, a v1.6.3 section
  atop `dist/release_notes.md` (the v1.6.2 section stays as the previous record), and the
  `docs/status.md` lead paragraph.
- Host toolchain notes: `tools/fixedc` and `tools/xdelta3` are WSL-side ELFs - `fixedc` ran via
  `wsl.exe -e sh -c`, and `release_patch`/`check_release` ran under WSL python3 per
  `docs/skill-gotchas.md`. The Windows host had no `gh`; installed GitHub.cli 2.106.1 via winget,
  authenticated with `GH_TOKEN` taken from the git credential store (no interactive login).
- `check_release --github v1.6.2` before publishing: 6 mismatches, all six deltas differing in
  size from the published v1.6.2 - dist had moved to the rebuilt record, as intended. Tag `v1.6.3`
  cut from this commit; the GitHub release carries the six deltas + SHA256SUMS;
  `check_release --github v1.6.3` after publishing: green.

## ffwd hook Session 8: cave-region load write-back loss pinned; the new load-free store shape
## is cold-boot and state-in clean; the chord is still PCSX-Redux-inert (2026-12-16)

- `tools/ffwd_skip.py` redesigned (new shape): the hook delay slot is nopped so `$v0` carries
  the dispatcher's clock+1 across the jump into the cave; both store paths store `$v0` directly
  - zero loads on the store path. Unit tests green (test_ffwd_skip + test_ffwd_port, 23).
- `work/hooktest2/` built: the full set, stem "... + ffwd-skip test" (`sac_atb --ffwd-skip`).
- Cold boot clean: `qa_hook2_cold` (menu/credits, 8584 frames) and `qa_hook2_chord` (nav +
  8000-frame hold, 18096 frames) - +1/frame, no corruption.
- State-in clean: `d3_junon_hook2.state` (new shape injected via `work/inject_hook_state.py`,
  byte-verified) runs the proven limit recipe; `qa_hook2_ep` clock clean through the 1000-frame
  hold; `qa_hook2_chk` verifies hooksite/cave live in RAM and the pad word `0003` during the
  hold. The old shape's `0x80050001` field-scene corruption is gone.
- Decisive negative: dispatcher slope +1.0 across the hold window (899/899 deltas = 1) - the
  cave's gate/pad verdict loads misread on PCSX-Redux, the same class as the old shape's
  corruption. Root cause pinned: loads executed from the cave region lose write-back there;
  not delay-slot-specific (retail's `lw` at `0x8003D82C` has an addiu delay slot and works).
- QA artifacts persisted to the tree: `tools/qa/probe_hookcheck.lua`,
  `tools/qa/route_hook2_ep.txt`, `tools/qa/route_hook2_chord.txt`.
- Open door unchanged: a DuckStation playtest of `work/hooktest2` (hold L2+R2 through a limit
  episode or summon). If DuckStation's dynarec writes loads back normally the chord fires
  there; if it also fails, the next avenue is moving the cave to a different zero region.

## ffwd hook Session 9 (2026-12-17): write-free is not read-free - the 12-variant bisect was confounded; cave moved to 0x80062390 and per-build screening is green across credits, battle, limit, field and episode
- **The pull reason dissolves.** The 2026-12-15 closure ("every clock-preserving cave shape hangs
  a mid-episode restore", Session 6) ran 12 rebuilt images against ONE state
  (`d3_cap3600.state`) captured from a single build. A PCSX-Redux save state carries all of main
  RAM - including the loaded EXE text - so restoring overrode the rebuilt image's code on 11 of
  the 12 runs: every "shape" actually executed the captured cave, and the shape-to-hang
  correlation measured nothing. The bisect is void; the safety pull it forced is dissolved.
- **Site 1 was live data.** The original cave `0x8004B97C` is not padding: the New Game intro
  overwrites its words 3 and 6 (the DuckStation black-screen freeze, `work/hooktest2/black
  screen.sav`) - the hook jumped into game data.
- **Site 2 was write-zero but read.** `0x8005238C` (the 260-byte zero run inside the loaded text)
  stayed zero in all five monitor runs, but the credits scene READS it through a neighbouring
  16-bit table overrun: `work/qa_hook3_cold` hung at f~4800 with the hook live, while the
  hook-off control passed 40k. Write-free is not read-free.
- **Site 3 (shipped in `work/hooktest4`).** `0x80062390`: the 128-byte zero run between the
  4-byte and record tables, write-zero in all five monitor runs; `CAVE_LEN` 128 (code 100 + 12
  slack). `tools/ffwd_skip.py` updated; `tools/qa/probe_inject.lua` regenerated from the module
  (hook `0x8003d854` -> `0x80062390`, 100 code bytes); unit tests 23 passed.
- **Per-build screening, all exit 0 (`work/qa_hook4_*`).** Cold credits 6k with the hook LIVE:
  the E window's code loads once at f400 and stays constant - the credits hang is gone. Battle
  20k / mid-limit 15k / field 20k (state-in): E stays zero, no crash. Injected episode run
  (`probe_inject` + `d3_junon.state` + the disc-1 opening route, 30k): cave intact every poll,
  zero rewrites, no hang.
- **Verdict path still open.** The chord-hold + live-episode amplification has never been
  observed end-to-end on a clean site: the 2026-12-15 "cave loads misread" negative was measured
  on the old clobbered site. First attempt (`work/qa_hook4_verdict`, recipe route
  `tools/qa/route_hook2_ep.txt`) timed out at f2440 - the restored-state menu scene runs ~4 fps
  on PCSX-Redux JIT; relaunched as `work/qa_hook4_verdict2` with a 2100 s deadline.
- Still owed: a DuckStation playtest (the ship target) and summon coverage, not only limits.

## ffwd hook Session 10 (2026-12-17): the delay-slot nop fixes the injector-side pin; the dispatcher is proven not the episode pacer; the clk-writer census is empty; the gate module residency disagrees with session 3
- **Injector pin root-caused and fixed.** The shipped patch nops the displaced store's delay slot at
  `HOOK+4`; `probe_inject` wrote only the hook word, so the original base-leaving delay-slot
  instruction ran as the injected `j`'s delay slot and clobbered `$v0` before the cave - the cave's
  retail store then pinned the clock word to `0x80050000` (the f2453 pin). The template now nops
  `HOOK+4` on inject; the verdict route with `FFWD_INJECT=1` passes menu and episode at the
  control's exact +1/frame rate, exit 0 (`work/qa_hook4_injfix`). Probe globals are env-driven
  (`FFWD_INJECT`/`FFWD_CHORD`), default log-only.
- **Baked hook verified live on cold boot** (j word at `0x8003D854`, cave first word at
  `0x80062390`, `work/qa_hook4_scan`); every "retail at D854" reading was a `--state-in` artifact
  (state restore replaces the loaded code image).
- **Dispatcher is not the episode pacer.** Chord-hold, no-chord and control runs share an identical
  episode clk rate with the hook live and the pad gate passing in-episode: the hook site never
  executes during the episode. Session 5's "store pacer" was a poke artifact. The clock-race lever
  through the dispatcher cannot pace episodes.
- **clk-writer census empty.** Full-RAM dumps (credits + mid-episode) scanned for every store form
  reaching `0x80051568`: only the dispatcher pair `0x8003D7F4`/`0x8003D854`. The episode's +1/frame
  advance is not a resident-code store - DMA/scratch alias suspected, open.
- **Byte-order invariant recorded:** code images are LE-serialized per word on disc and in RAM;
  disassembly must byte-swap each word before capstone.
- **Gate chain re-confirmed** (dispatcher `0x800146C4`, halfword `0x8009C560`, arms 2/4) but the
  words at `0x800A1158` disagree with session 3's recorded prologue in both dumps: residency or
  attribution moved; do not patch that address without a live re-verify.
- Full evidence: `docs/ffwd-re-findings.md` Session 10.

## Cave tool and persisted cave map file (2026-12-17)

User ruling: the cave tool must populate and update a cave map file recording where each new
function lives, so no patch can silently reuse a claimed span.

- `psxkit/psxkit/cave.py` is the shared tool (psxkit submodule, CLI `python3 -m psxkit cave
  find|check`): `find_zero_runs` for candidate spans, `census` for references into a span
  (pointer words, `lui`+offset pairs, `j`/`jal` targets, each with its six surrounding words for
  adjudication), `validate` for a candidate span, and the `CaveMap` claim registry.
- `CaveMap.allocate` now moves a same-name claim to its new span (the file records where each
  function lives now) and raises on a cross-name overlap or a span leaving the image;
  `load_registry`/`save_registry` persist the maps to JSON, one entry per module image, hex
  addresses.
- `tools/sac_atb.py` `gate_caves` runs per hooked build: it registers every active cave
  (`ffwd_amp`, `ffwd_skip`), validates each span against the patched exe bytes (all-zero padding,
  no references), and repopulates `cave_map.json` at the repo root. Smoke-tested: idempotent
  rerun, cross-name overlap raise, dirty-span raise.
- Census bug fix: the `lui` page was extracted from bits 16-31 (opcode+rt) instead of the low
  16-bit immediate, so `lui`+offset references never hit; `test_census_lui_offset_pair_hits`
  pins the fix. Test geometry bugs in the new suite (big-endian words carry zero bytes) fixed in
  the same pass.
- Checks: pytest 206 passed (tools + psxkit), ruff clean, mypy tools clean.

## Gate-hook v2 and the census endian fix (2026-12-17)

- Session 11 re-screened the hook around the BATTLE.X episode gate `0x800A1158` (v2, test build
  only; the shipped sets stay hook-free on v1.6.3): the gate is the resident, per-frame,
  in-episode call site under the validated CLOCKAMP lever - residency re-verified word-for-word
  against the mid-episode RAM dump (`work/qa_hook4_epdump/ram_dump.bin`), and the episode-mode
  halfword `0x8009C560` reads 2 mid-episode. The continuation re-checked the prologue words
  against dump and engine and fixed the module docstring's `0x1164` transcription
  (`0xAFFB0034` -> `0xAFBF0034`, `sw $ra, 0x34($sp)`; both sources agree).
- Shape: the gate prologue's first two instructions (`0x800A1158 addiu $sp,-0x38` /
  `0x800A115C sw $s0,0x10($sp)`) become `j CAVE` + nop; the cave replays both, and while the raw
  L2+R2 chord is held (pad decoded halfword `0x80062D78`, active high) and the beat-machine state
  `0x80095DD4` reads 2 (episode), adds K=2 to the cutscene clock `0x80051568` per gate tick, then
  resumes at `0x800A1160`. Volatiles only (`$at/$v0/$v1`), no stack writes past the replayed
  pair; `patch_engine` asserts the retail pair and a zero cave span, `site=False` is the QA
  control shape.
- The cave census caught its own blind spot: `tools/sac_atb.py` `gate_caves` validated spans with
  `endian="big"`, but these module/EXE file images carry instruction words little-endian per word.
  The old cave head `0x800D152C` (offset `0x3152C` of the same 4100-byte zero run) is live code -
  two `jal 0x800D1530` at `0x800D0B60`/`0x800D0C98` target run+4 - and the big-endian decode saw
  a non-`jal` opcode instead, so the census passed the invalid cave; the same bytes little-endian
  decode as `jal`, 2 references, reject. Fixed to `endian="little"`; pinned by
  `test_gate_caves_rejects_a_little_endian_jump_into_the_cave_span` plus two map-registry tests
  (clean-span record, cross-name overlap raise) formalizing the cave-tool smoke tests.
- The cave moved to `0x800D1D2C` (offset `0x31D2C`): census clean on all three disc engines, zero
  references including the +/-128-byte guard window; `patch_engine` verified (site `j` -> cave,
  `site+4` nop, cave[0] replays the prologue, engine length unchanged); `cave_map.json`
  regenerated via `gate_caves` (three keys, start `0x800d1d2c`); `tools/qa/probe_gatehook.lua`
  `CAVE_LO` updated to match.
- Still open: write-zero screening of the span per build before shipping (the run is inside
  BATTLE.X's own image), the v2 episode QA (chord hold -> amplified clk on a live episode), and
  DuckStation - the ship target. Checks: pytest 214 passed (tools + psxkit), ruff clean, mypy
  tools clean.

## ffwd hook Session 12 (2026-12-17): the cave moves to 0x800F1E78 after runtime clobbering of 0x800D1D2C; the PCSX-Redux harness closes - credits input is blind, stale states are garbage on current repacks, the build-shape audit voids hooktest17/20; the playtest set rides DuckStation

- The `0x800D1D2C` cave span fails at runtime, not on paper: the hook-free episode dumps
  (`work/qa_reldump`, frames 2000/3000/5000) show the game writing its own data into the span
  (48 of 64 bytes nonzero at f2000), and every hooked shape built there froze on the corrupted
  code; the qa_gate_v12-v16 bisect showed cave-only (site untouched) also freezes - the leftover
  bytes poison the game's table. The cave moved to engine offset `0x51E78` (guest `0x800F1E78`),
  a 115-byte gap between live table rows near `0x52000`: zero in the engine image AND in all
  three hook-free dumps (pre/mid/post episode), census-clean (`psxkit.cave.validate`,
  little-endian). `tools/ffwd_skip.py` docstring carries the record; per-build span screening
  (GV sum) stays a pre-ship gate.
- Credits input is blind on PCSX-Redux, closing the clean-boot capture chain on this emulator:
  180 six-frame up/start taps from f208000 (`qa_gatehook_boot2`), 200 taps with mid-hold pad-word
  logging (`qa_credits_pad`: word `0x80062D78` reads `00000000` through every hold - the override
  is invisible there, the game never sees a press), and ~150 near-continuous 380-frame START
  holds (`qa_credits_hold`: menu `cef0`/mode `afac` through f80000) all leave the credits scene
  untouched while the cutscene clock advances exactly +1/frame. The movie itself plays normally
  (logo on screen at f10000, `qa_credits_diag`), and DuckStation honors the gamepad START skip -
  an emulator-side input asymmetry, not a game fact.
- Stale state-in is garbage on every current repack: `d3_junon.state` on hooktest10 and
  hooktest16 Disc 3 (`qa_gatehook_si0`/`_si16`) reads state word `2492` at f120 then 348 samples
  of `0000` with clk frozen. States carry the capturing build's code and pack layout; repack
  stems move member offsets. Every state-in episode measurement on a current build is void,
  including the 2026-12-15 chord retest (already downgraded to hook-free controls).
- Build-shape audit: decompressing `BATTLE/BATTLE.X` from each built bin and comparing the
  `0x51E78` span against `ffwd_skip.assemble_cave()` (64 bytes) shows hooktest10/16 carry the
  current replay-first plan and hooktest17/20 the guard-first old plan; the `qa_gatehook_boot2`
  trajectory run rode hooktest20 and is void. Rule: match disc bytes to the module before
  trusting any hooktest run. GV span polling during credits is meaningless - BATTLE.X loads per
  scene, so the span holds another module's bytes until battle.
- `tools/qa/probe_capture.lua`: battle gate needs menu word 0 (title-menu context also reports
  mode 2, menu `4444`; the false BATTLE at f301 caused a mid-boot `save_state` and the
  `0xC0000005` crash); EP gate needs mode==2; NAV cycle gained `NAVHOLD` (6 default, 380 =
  near-continuous; cycle period `hold+400` so long holds cannot overlap the START slot);
  mid-hold `PAD` word logging distinguishes an unseen press from a no-effect one.
- Verdict: hook stays out of the ship pipeline. Playtest set built - `work/duckqa_ffwd`, 3 discs,
  stem "+ ffwd-skip test" - hook bytes verified in all three (site `9ec70308` = `j 0x800F1E78`
  + `site+4` nop, cave == `assemble_cave()`). The ship-target proof is the DuckStation playtest:
  limit break and summon, L2+R2 held vs not held. Checks before these doc edits: pytest 221
  passed (tools + psxkit), ruff clean, mypy tools clean. Full evidence:
  `docs/ffwd-re-findings.md` Session 12.

## Clean boot without a human: the title-menu route on PCSX-Redux (2026-12-17)

- Session 12's "credits input is blind" was half-right: its probes tapped before the FF7 logo card
  (f2164). Past the logo the credits take injected input - a 300-frame START hold at f5000 skips
  them on PCSX-Redux and lands on the title menu (`qa_navfix14` s1, f5600). The input-free
  timeline is still in credits at f14500 (`qa_navfix13`): the credits never end, the skip press is
  the only way in. A Squaresoft card (~f10500-11300) sits mid-credits and a black fade precedes
  the menu, so every "dark background" pixel gate fired on the wrong screen and a hand-glyph gate
  misfired on the Squaresoft text; pixel scene-gating the title menu is abandoned.
- Menu buttons measured: UP moves the hand (Continue -> New Game); confirm is **CIRCLE only** -
  300-frame START holds at f6200 and f8000 and a CROSS hold at f9200 left the menu untouched
  (`qa_navfix14`/`qa_navfix15`); CIRCLE at f9200 -> starfield (`qa_navfix16` s4). The repo's own
  `tools/routes/disc1-opening-battle.txt` already used circle for the menu.
- New `tools/routes/disc1-title-menu.txt`: wait 5000, circle 300, wait 1200, up 300, wait 300,
  circle 300, wait 4000. Verified `work/qa_route1` (exit 0, 4 shots + final): menu f5600, hand on
  New Game f6900, starfield f7800, prologue Aerith scene f11000 - clean boot to gameplay with
  zero human input. This closes the "menu out of reach" harness gap the 2026-12-16 ATB-default
  check had to route through the user. The calibration probes (`tools/qa/probe_menu.lua`,
  `probe_menu2.lua`) are deleted as superseded by the route file.
- `L.shot` writes raw `.psx`, header `[w lo, w hi, h lo, h hi, 0]`; 16bpp on menu/field scenes,
  24bpp BGR on movie/prologue scenes - any converter must branch on pixel depth.
- Checks: the verification run above is the check (emulator, exit 0, shots inspected); doc-only
  edits otherwise.

## ffwd hook Session 13 (2026-12-17): per-build capture voids session 6's restore-hang; the hook is safe again but the chord never met a real cinematic; the saved zones are encounter-less

- Session 6's "every clock-preserving cave shape hangs a mid-episode restore" is void: its state
  was captured on build X and restored on build Y, and a PCSX-Redux state carries the 2 MB of RAM
  including the loaded EXE text, so every Y-run executed X's cave bytes - the shape bisect
  measured nothing. Per-build capture kills the confound: set A self-restore
  (`work/qa_selfrest_cap` -> `qa_selfrest_run`) and hook-build self-restore (`work/qa_hookcap2`
  -> `qa_hookrest`) both run clean - 150 log lines, clock +1/frame retail pace, no hang. The
  session-8 load-free store shape survives its own restore; the session-6 hang class was
  stale-state-on-rebuilt-image, not the cave.
- The chord was tested again on a self-captured mid-episode state with L2+R2 held
  (`work/qa_hookamp`): clock +1/frame, no amplification - but the post-restore shot is the
  results window ("Earned EHP and AP"), not the limit cinematic. Wrong class, not a refutation.
- Command-menu facts from the opening battle (`work/qa_limtrig2/3`, `qa_diag`, `qa_charge4`):
  natural rows are Attack/Magic/Item, cursor resting on Attack, no Limit row at bar 0x7A = 122/255
  (limitforce run12 saw the row at 0xFE, so the entry gate is in (122, 254]); confirm is
  **circle** - an 8000-frame cross mash left the menu parked because cross is not confirm; the
  limit bar is party-struct +0x0F and charges +8 per opening battle once attacks are
  circle-confirmed (7A -> 82, `qa_charge4` END f19659); a mash that stops at menu open stalls the
  battle because an open menu waits for input by design.
- The saved states cannot feed the harness a legit cinematic: `d3_limit_mid` is the forced-state
  artifact class (bar=FF + ent=FF); `d3_junon_hook2` and `d1_after_open` are encounter-less zones
  (30k/43k frames of four-direction walking, zero encounters, input verified live by `qa_move`);
  a pre-hook state erases the hook on restore (RAM carries the EXE text), so hook tests must
  boot-start on the hook build.
- Verdict: hook stays out of the ship pipeline. Safety on PCSX-Redux is re-confirmed (session 6
  closed as confound); the functional door needs a DuckStation playtest, a user save from an
  encounter-zone battle with a high limit bar, or an RE pass over the BATTLE.X gate/charge code.
  Full evidence: `docs/ffwd-re-findings.md` Session 13.

## ffwd hook Session 14 (2026-12-17): counters prove the gate hook inert in the cinematic; the clock-race lever dies on every resident site

Harness: `tools/qa/probe_limcin.lua` - fork of `probe_limtrig` that pokes the party limit bars to
0xFF at the first battle frame (the menu builder reads the bar from RAM every frame; the poke was
proven visible by limitforce run5/12), so the LIMIT row is reachable at boot-start without an
encounter farm. After the circle-confirm of Braver the chord is held f1000..2999 of a 4000-frame
window while the beat word `0x80095DD4`, episode-mode halfword `0x8009C560`, decoded pad word
`0x80062D78` and clock `0x80051568` are logged every 10 frames. Run on the count-diagnostic build
(`tools/sac_atb.py --ffwd-skip --ffwd-skip-count`, `work/hookcnt`): the cave carries two counters
at CAVE+96/CAVE+100 inside the dead gap - entries at the gate prologue and calls past both guards.

**1. The limit episode class is reachable in-harness and its words are known.** `CONF f18766
st=0002 ep=0002`, both words hold through the 4000-frame cinematic (`work/qa_limcin1`,
`qa_limcin2`). The v2 cave's guards match this class exactly (episode-mode halfword == 2;
`pad=00030003` while the chord is held). Session 13's results-class episode (`st=4`, `ep=1`) is a
different class - which is why every earlier chord test read inert.

**2. The counters settle v2.** `ENT` reads 0x64 = 100 at the confirm and stays 100 for the whole
cinematic; `AMP` never moves. The gate function `0x800A1158` is called ~100 times in ~875 frames
around episode setup (v19's "beat-driven, not per-frame", re-confirmed on the current shape) and
not once while the cutscene plays with `ep=2` held. A hook cannot pace what it never runs in; the
clock slope is +1/frame in every chord window of the run. The v2 shape is closed as inert by
counter evidence, not merely unproven.

**3. The clock-race lever is dead on every resident candidate.** v1 (boot-EXE dispatcher store
`0x8003D854`): traced never executing during the episode (session 10). v2 (gate prologue): zero
in-episode calls (this session). The cutscene clock `0x80051568` writer itself: full-RAM store
census empty, DMA/scratch alias suspected (session 10). No resident code site that runs per
frame during a cutscene has been found; the pacer lives outside the resident image.

**4. The one named resident site left: the beat/callback machine.** Callback `0x8001155C` (5-state
phase machine reading `0x80095DD4`, jump-table dispatch, one handler calling BATTLE.X
`0x800D8D78`; session 5) is the only resident structure known to run around episodes. If it (or a
handler) ticks per frame during the cinematic, hooking it in the EXE image doubles the beat rate -
speed-up by repetition rather than by racing the clock. Whether it ticks in-episode is unmeasured:
interpreter cutscene frames cost tens of seconds each (session 6 harness limit), so the
measurement must be a resident-side counter (the ENT pattern above) in the callback, not a
watchpoint.

**5. Verdict.** Hook stays out of the ship pipeline. The clock-race family of levers is closed;
the beat-repetition family is the only shape with a named resident site left to measure. Feature
#2 stays open under the never-shelve ruling. Checks before these doc edits: pytest 221 passed,
ruff clean, mypy tools clean.

## ffwd hook Session 15 (2026-12-17): script-VM pump inert, st-poke silent - every named resident lever closed by evidence

**1. The recipe.** `tools/routes/limcin_wcamp.txt` (235 steps: disc-1 title menu -> opening
battle, probe takes over at f17000) with `tools/qa/probe_wcamp.lua`: three script-VM slots
(cursor+counter halfwords at `0x8015184C`, stride 4) plus st/ep/clk logged every 10 frames over a
4000-frame window past the Braver confirm. Control: slot-0 cursor pinned at `0x00C`, wc=0, st=2 /
ep=2 held, clk +1/frame, no RESET/END. The `0x0c->0x5d` climb `qa_ffwd_script` saw is a different
recipe/episode (field mine), not this class.

**2. Pump arm: inert.** Zeroing the wait counter `0x8015184E` every frame inside the code window
behaves byte-identically to control. The script VM is not pacing the opening-battle limit class;
the wait-counter lever is dead here.

**3. st-poke: the beat machine does not tick in-episode, proved without a build.** Forcing the
beat state word `0x80095DD4` to 0 at f19550 (mid-cinematic, `tools/qa/probe_stpoke.lua`) holds
across the window: no per-frame writer restores it, ep stays 0002, clk slope unchanged, no
RESET/END, no word or visual reaction. The callback machine `0x8001155C` reads st every tick
(session 5), so a held st=0 with zero reaction means it never dispatches in-episode. Session 14's
planned EXE-image ENT-counter build is unnecessary; the door closes by poke.

**4. Scratchpad/IRAM: harness-unreachable.** `tools/qa/probe_spdump.lua` could not read
`0x1F800000`/`0x1F801000`: PCSX-Redux Lua exposes main RAM only (`getMemPtr` 2 MB, no scratchpad
reader). A scratch-resident pacer can only be reached via save-state blob parsing or a
DuckStation-side debugger. Gotcha recorded.

**5. Verdict.** Dispatcher store (traced inert, s10), gate prologue (counters inert, s14),
clock-writer census (empty, s10), script VM (pump inert, s15), beat/callback machine (poke
silent, s15): every named resident lever is closed by evidence. The cutscene-clock pacer lives
outside every image and census the harness can reach. Feature #2 stays open under the
never-shelve ruling; remaining doors: DuckStation-side watchpoint RE on `0x80051568` in-episode,
PCSX-Redux state-format RE for a scratchpad census, or new RE findings. No shipped-code change:
diagnostics, routes and docs only.
## DuckStation QA harness (2026-12-18): state-resume episode path, the movie crawl, and the hook A/B move to the cold boot

The DuckStation half of the QA harness became usable end to end and then redirected the ffwd
hook A/B. What landed: `tools/qa/dsepisode.py` grew an `--in-battle` resume mode (the
limit-available save state drops straight into a running battle with the command menu up:
no credits skip, no title menu, no route walk; the recipe's down cadence starts from a
forced menu-top walk because the state's hand position is unknown) and its episode watch
phase moved from `dsgdb.hit_loop` to a new `sample_clock` poller - a gdb write watchpoint on
the cutscene clock word never stops under DuckStation's dynarec (a 40 s armed window logged
zero hits while the clock advanced at full rate, measured twice), so the episode window is
measured by polling the word at 2 Hz. The same day found pad injection flaky per session (a
0x0 pad word for the session's whole life while Qt hotkeys still fire, three sessions, one of
them aborting with a misleading "title menu never came up"), so `dsepisode.pad_alive` gates
every run on a pad-word probe, and the prologue became a nominal step table (`prologue()`)
that the skip/confirm functions take as their first pass with probe-and-retry fallback.
`tools/qa/dsrestore.py` remains the frozen-vs-live verdict tool for restores.

The cold-boot cost on DS was measured and is emulator-side, not patch-side: the opening movie
presents at 14.95 fps on retail and on the patched builds alike (~15 minutes boot-to-battle),
the credits phase runs at 29.9 fps on retail and on the translated base, and the title menu
presents 59.88 fps on retail but 0.00 (frozen, no glow animation) on the translated base
(v1.0.5+CTB image) and on r07 - the static menu is translation-base-level, not a recent edit.
The 14.95 fps battle presentation on the patched build still has no retail battle baseline
(retail battle is unreachable on DS without the crawl). Save states restore in seconds and
the limit-available capture lands in the battle menu on the patched build, which made
state-resume the DS episode-QA entry point (`save_states/limit available.sav`).

Three DS traps recorded the same day (docs/skill-gotchas.md): save states carry loaded code
(so a hook QA capture must come from the hooked build; a restored un-hooked capture runs the
un-hooked code and the gate hook is invisible), the ffwd chord binds to keyboard "1"/"3"
(`[InputProfile]`), and the save-slot hotkeys (F1 load / F2 save / F3-F4 select) mean any
dsepisode or dsrestore run must select slot 2 first - slot 1 is the user's playtest save.
Two further observations from the session: a DS session whose first pad tap lands ~10 s after
launch read a dead pad for its whole life (a 60 s settle before the first tap showed a live
pad word in field and battle), and winning the state-resumed battle freezes the post-battle
screens on DS in two independent sessions (the gained-gil screen ignores input; in the
other, the field reads a dead pad while the loop still presents at 29.9 fps). With session
13's finding that the saved zones are encounter-less, the state-resume battle cannot produce
a second battle at all, so the hook A/B moved to the cold boot: the --ffwd-skip test image
(`work/qa_ffwd_ds`, gate_caves + patch_engine assertions green) boots, the scripted opening
battle loads BATTLE.X from the hooked disc (hook live), and `work/ds_hookcold.py` drives
credits skip, menu, route, poke, recipe, then the chord-hold slopes, a mid-episode save +
restore life check and the chord-released slope in one unattended run.

## ffwd Session 17 (2026-12-18): the dispatcher-phase guard is blind by phase; the EP word leaks from boot; the force knob proves the hook resident

Three one-run discriminators closed the guard-word question and opened the phase question. The
force shape (cave verified resident in the packed image, guard bypassed with one `J`) amplifies
the clock +4 from frame 1 and idles the game at 0.2% CPU: an early-game clock wait +4 steps never
satisfies. The hang is the proof the hook and cave execute from boot - and the proof that clock
amplification is only ever safe inside the episode window. The ship shape, with the cave proven
resident, still runs slope +1 through the 502-frame episode while the VBlank boundary reads 0002
every frame: the beat-state word is cleared before the dispatcher store phase and set after it
per frame, so no guard at 0x8003D854 can see the episode flag. The EP-word guard hangs at boot
the same way (EP holds 2 pre-episode). An exhaustive immediate census and a pointer-table scan
across the EXE and every Disc 1 module tree find no static writer for either word - runtime-formed
pointers only, and the in-episode dynamic trace the harness needs is the known mutual exclusion
(watchpoints vs JIT). Shipped with the session: a guard-word knob (`state_word`, QA flag
`--ffwd-amp-ep`) and the page-carry address bug it exposed (offsets >= 0x8000 sign-extend in the
load; the lui carries the extra page), caught by the mini-MIPS test. Doors left open: a
post-set-phase hook (VBlank handler entry or late main-loop site, register-safe cave), a
BATTLE.X pacing-constant RE (behavior-changing lever, no window constraint), or the DuckStation
playtest door. Evidence: `docs/ffwd-re-findings.md` Session 17; QA runs `work/qa_force_ep`,
`work/qa_epguard_ep` (both idle-hang, empty probe logs).

## DuckStation MCP control plane: cold boot-to-battle in 150 s (2026-12-18)

The QA fork ships an MCP server (Streamable HTTP, 127.0.0.1:2346) and the new `tools/qa/dsmcp.py`
drives the whole cold sequence over it: reset, START-spam the credits, gate the title menu on
hand glyph + sword blade, self-correcting New Game confirm, 6x intro, route-cycle until the
battle word reads 2. Proven cold run the same day: menu 12.4 s, confirm 15.3 s, battle at route
cycle 3, 150 s total wall (`work/qa_mcp/battle_arrive.png` is the battle frame). The ~15-minute
figure this doc has carried is the speed-1 shape; MCP `set_speed` 4/6 collapses the crawl.

Four gate failures surfaced in live runs, each now pinned as a measured fact:

- the boot logo's white glyphs score inside the title-menu hand bands, so a hand-only gate
  false-positives at ~10 s; the discriminator is the sword-blade band (`dsscreen.menu_sword`:
  menu 14913 bright pixels vs logo 0 and save-select 5598, threshold 8000);
- the title menu ignores input while fading in, so the first Up lands on nothing and Circle
  confirms Continue; confirm now re-reads the hand each iteration and re-presses Up while it
  rests on Continue;
- a stray Continue confirm lands on the save-select screen (scene 'slot'); Start backs out;
- `take_screenshot` rejects relative paths with a non-JSON error body, and MCP sessions expire
  between runs: the client resolves screenshot paths and re-initializes per run.

Every `press_button` landed across the session's cold runs: the per-session dead-pad flakiness
(0x0 pad word while Qt hotkeys keep firing) is specific to PostMessageW injection, not to
DuckStation input itself. Tests: `tools/tests/test_dsmcp.py` (hold conversion, LE word parse,
cycle loop, deadline, menu gate, confirm self-correction, save-screen bail).

## ffwd Session 22 (2026-12-18): the f421 stall class is stale pre-fix images; the current toolchain flows every shape

Sequential 900-frame matrix on an idle host (`--shot-every 50`): base, ctl2, stview2, cv1 and
census all flow in ~2.6 s; `qa_ampship` (Dec 18 04:54) and `qa_stview` (Dec 17) stall at f421 =
first dispatcher execution because both predate the di/ei fix (`87c243e`). Ship and st-view
shapes rebuilt with current tools (`qa_ship_now`, `qa_stview_now`): 900 frames in 2.7 s / 3.2 s.
Stale dirs and their run dirs deleted. No live stall in the current toolchain; the item-3
st-view re-run uses `qa_stview_now`. Findings Session 22.

## ffwd Session 23 (2026-12-19): the guard-window clobber was the MIPS I load delay slot; the model fix lands and the emulator confirms slope +4

The Session 20/21 "VBlank handler clobbers `$t8` mid-window" reading was wrong: the cave guard's
`lhu $t8` is followed by an `addiu` that reads $t8 before the load's writeback (MIPS I delay slot,
modelled by hardware and PCSX-Redux alike), so the guard tested its own `lui` base (0x80090000)
minus 2 = `0x8008FFFE`; a nop in the delay slot fixes it. The
interpreter in `tools/tests/test_ffwd_amp.py` now applies a pending load at the next instruction's
execution, with the `test_load_delay_slot_nop_keeps_the_guard_honest` regression; the st-view
build (`work/qa_amp_st2`) then emulator-verifies slope +4 in-episode with `gv=00000000`
(`probe_ampdiag`). Same root cause closes
Session 21's `ent=2/0x42` counter garbage. But the amplified episode never terminated: `st2_long`
held `st=0002` at f21500 (3507 episode frames vs ~502 at slope +1). Findings Session 23.

## ffwd Session 24 (2026-12-19): amplification is dead end-to-end - steps 2 and 4 hang episode termination through both write mechanisms

Six-run matrix (`st2_diag`, `st2_long`, `st3_diag`, `poke3`, `poke1b`, `poke2`): net clock steps
+2 and +4 hang episode termination (3000+ episode frames, no end) through both the in-patch cave
store and a frame-boundary lua poke (`tools/qa/probe_pokeamp.lua`), so write timing is not the
variable - the cinematic consumes `0x80051568` with unit-step assumptions and skipping values
skips the end trigger. The clock-amplification lever is closed; the handoff gains a
Session-25 plan pivoting to an episode-gated frame-body speedup (N frame bodies per real VBlank,
unit-step semantics preserved), then a consumer-side RE census, then an emulator-side speedhack
last resort needing a user ruling. Harness notes: probe `L.log` lands in `<out>/log.txt`; lua
globals via `--var`; Lua 5.1 has no `//`. Findings Session 24.

## ffwd Session 25 (2026-12-19): termination verdict retracted, amp shortens the episode, DS updater clobber fixed by pid-owned readiness
The Session-24 matrix ("amplification hangs episode termination") watched `0x80095DD4`, a word
that never resets after an episode (Session 16 item 1); its "no end" rows were reading a word
that cannot end. New detector `tools/qa/probe_epend.lua` windows the command-menu word
`0x800F3896` (FFFF while closed): control 466 frames on both hook-free builds; the +4 arm ends at
358 and the +2 arm at 408 (`work/ep_*`). Amplification shortens the episode ~28 frames per step -
a working partial lever, not a hang - and the `st==2` guard window spans the whole battle, so the
ship shape still needs an episode-scoped predicate (handoff plan item 1). Findings Session 25;
handoff state line and plan refreshed; the gotcha entry for Session 24 marked superseded.
Harness: the official auto-updater overwrote `tools/duckstation/` after a user click on its popup;
the QA fork at `tools/duckstation-mcp/` is canonical, `dslaunch.py` boots only that tree, and
readiness is now the spawned pid owning the GDB port's LISTENING row (`port_owner`) after a
stale instance fooled the port-only probe and the 2026-12-18 smoke drove a days-old process.
`[Logging] AutoUpdaterDialog = false` in the shared settings.ini. True cold boot-to-battle on the
fork tree: 154.4 s (menu 16.5 s, confirm 19.5 s, battle at route cycle 3). Checks: pytest
`tools/tests/test_dslaunch.py` 16 passed (new stale-holder and port-owner cases), ruff and mypy
clean over tools+psxkit.

## ffwd Session 26 (2026-12-19): word census finds no episode-scoped RAM word; episode frames shift per run

The guard-predicate hunt got a census tool instead of another guess: `tools/qa/probe_epscope.lua`
logs clk / beat-state / episode-mode / command-menu / mode / ent / amp / pad every frame, pokes the
party bars at the first battle frame, and (with `--shot-every` plus `EP_SHOT_LO`/`EP_SHOT_HI`)
grabs frames inside a window for off-run video. Both episode classes were censused: the Braver
limit episode (boot + limcin_wcamp route; menu low-half FFFF window, 466 frames) and the
overlay-up limit episode (d3_junon state resume + the recovered `route_ffwd_clock.txt`; menu
`0x0036FFFF`, 329 frames - the overlay byte rides in the menu word's high half). The Braver
episode was also seen: 76 shots became `work/epsc2_lim/episode.mp4` (cv2 mp4v; the host has no
ffmpeg/ffprobe so `read` on video is blocked) and a contact sheet showing fire -> slash -> menu
overlay.

The negative result is the session: `st==2 && ep==2` is contiguous 17994-20000 in the Braver run
(episode end plus post-episode idle) and 2457-3875 in the Junon run (pre-episode battle idle plus
episode) - the conjunction tracks beat-machine-armed-or-playing, not the cinematic. The menu high
byte is not a class discriminator (Braver windows read 0x00/0x14/0x6A across runs). Menu
low-half FFFF alone false-positives on 6-frame tap flashes. And episode frame offsets shift per
run (Braver episode at f17871 in one run, f17373-18027 in another; the Junon route produced no
encounter at all inside 7000 frames in one run from the same state file), so windows must be
derived per-run from words and A/B arms run back to back. Next pivot: move the predicate into the
cave hook (flag on first >=30-frame FFFF span, amp only while set) - plan at the handoff bottom.

## ffwd Session 27 (2026-12-19): the in-hook menu-span predicate lands; the model caught five shape bugs the suite had been hiding

The predicate moved into the cave hook per the Session 26 pivot: the shape counts consecutive
menu-closed frames (menu word low half == FFFF) in a span word at CAVE+128, arms the +4
amplifier at a 30-frame span (the ~6-frame tap flashes can never arm), and resets the span on
any menu-visible frame. `--ffwd-amp-menu` wires the shape through `sac_atb`; the 31-word body
fits the 128-byte claim and the final `j RESUME` rides a zero delay-slot slack word.

The interpreter model got fixed wherever the shape needed it, each fix pinned by a test:
taken-branch delay slots now execute (MIPS I); `run()`'s step cap is per cave entry instead of
cumulative; `$0` is hardwired (writes discard, reads zero); slti/sltiu was encoded REGIMM-style
with the dest field corrupting the immediate - the real encodings are opcodes 0x0C/0x0B
I-format with the dest in the rt field; and the span store used the page register as its own
value (base `$v1` scratch, page kept in `$t8`).

Checks: `tools/tests/test_ffwd_amp.py` 22 passed; full suite 279 passed; ruff and mypy clean
over tools+psxkit. Hardware proof is still the door: the DS A/B (control vs menu predicate,
limit class first, summon class after per the never-shelve ruling) has not run yet.

## DuckStation harness (2026-12-19): pad taps were truncated by the immediate release; cold boot-to-battle in 111 s

The cold route had been stalling past its 240 s deadline on the ctrl discs. Probes separated the
variables one boot at a time: the pad layer lands every press (`get_controller_state` reads Up
true during a hold while the window sits parked offscreen), a dialogue box gates field input
until confirmed, and a 300-frame up-hold walks Cloud. The tap-length matrix (6/12/20/40/60/120
frame holds, pixel-diff against the idle shot) moved the walker at every length - 7496 px at 6
frames against 1716 px of idle drift - once the release was held back for the duration. The
2026-12-19 "release fix" in `dsmcp.press` had added the release call but sent it immediately,
truncating every hold to ~1 frame; the game drops such taps, which is why the menu gates still
passed (long START spam and 60-frame confirms survive a truncated hold by luck of cadence) while
the route's 6-frame taps never bit.

Fix: `press` sleeps the hold duration plus 50 ms, then releases - full-length taps with no latch.
Verification: cold ctrl-arm run, menu 17.3 s, confirm 19.9 s, battle word on route cycle 1,
total 110.9 s, exit 0 (the pre-fix run stalled past 240 s with zero battles). The offscreen
park (`activate=False`, user ruling 2026-12-19) held for the whole run. The patched arm
(`--ffwd-amp --ffwd-amp-menu`) builds to `work/qa_ab_patch` so the Session 27 A/B door can run.

## ffwd Session 28 (2026-12-20): the hook stall was a harness false positive; the DS A/B proves +4 amplification on hardware

Full evidence in `docs/ffwd-re-findings.md` Session 28. Summary: the old title gate passed on the
SCEA logo and the SONY panel and the launch check passed on the logo fade, so "stalled hook" runs
had never launched New Game - the route replay watched credits roll while the hook sat idle. Gates
redesigned on calibrated shots (sword fill-ratio, re-measured glove bands, static gate, RAM mode-word
launch check); taps alternate MCP press and Qt per call after Qt taps proved session-flaky in the
opposite direction from MCP presses. Back-to-back limit-class A/B on the same harness: control 517
episode frames, clock slope delta 121; hook arm 445 frames, slope delta 492 - the designed +4
amplifier measured on hardware, episode ~14% shorter in wall frames. Doors left: summon-class
coverage per the never-shelve ruling; ship-shape decision riding on it. Checks: full suite 289
passed, ruff + mypy clean.

## ffwd Session 29 (2026-12-20): summon coverage reaches the field from the user save; field movement input is the new wall

Full evidence in `docs/ffwd-re-findings.md` Session 29. The user pivoted coverage to summons:
`saves/summon.mcr` (Cloud: Bahamut + Neo Bahamut equipped, confirmed via `ff7save`) is installed
as the DS memcard `memcards/FF7-Shinra.mcd`, making Continue live. The load path took three
verified fixes: `dssummon.load_save` is a sequence state machine for the two consecutive slot
screens (mini panel then full "Please select a save file", no fade between), `dsscreen.scene`
classifies both slot screens (top-bar blue+white+black band, or mid-frame panel-blue fill > 60%)
instead of reading them dark, and `dssummon.run` gates on `ep.pad_alive` with whole-session
retries for the dead-pad class. Both A/B arms now load the save and reach the field - the No.5
Reactor catwalk, indoors.

New wall: field movement does not happen. MCP-only 8 s UP/RIGHT holds (the path that lands menu
taps in the same session) give pixel-identical frames; the Qt path is identical; pad word
`0x80062D78` reads 0x0000 during holds while the pad_alive probe reads 0xAA8A. Menu-level buttons
land, so injection is not globally dead: the field-mode pad read consumes a different word or the
save spawns script-locked. The Reactor spawn cannot roll encounters indoors anyway. Next doors
(cheapest first): read-only pad-word scan during an MCP hold, field circle hold against menu
words, then a user outdoor-spawn save or field save state. Plan: handoff "Next-session plan
(2026-12-20, after Session 29)".

## ffwd v1.6.4 release build (2026-12-21): the L2 hold-to-accelerate hook ships in both sets

The feature the never-shelve ruling kept open lands. Trigger is **L2 alone** (2026-12-21
playtest ruling; L1+R1 and L2+R2 are not bound): hold L2 during a limit break or summon
cinematic and the cutscene clock runs at 4x, releasing L2 stops instantly. The hook is a cave
in the boot exe reading the decoded pad word, gated on the battle menu being closed inside an
armed episode, so field and normal battle play are untouched. Proven end-to-end on
DuckStation against both sets' builds (patched cast deltas ~124-128/sample vs ~31-32 on
control; clean completion; 1x on release); evidence in `docs/ffwd-re-findings.md` Sessions
20-30. Both release sets rebuilt with `--ffwd-amp --ffwd-amp-menu` (build flags documented in
AGENTS.md / README / `tools/build_setB_colorfix.sh`); `verify_kernel` 1680/1680 x3,
`verify_final` (now pins the ffwd menu exe shape) + `verify_field_text` green,
`check_release --roundtrip` 0 mismatches. `dist/` regenerated; README and
`dist/release_notes.md` carry the v1.6.4 record. Publishing (tag + GitHub release) awaits
the user's go-ahead.

## ffwd Session 31 (2026-12-21): first-battle freeze was the cave clobbering $gp, not a hang

The user reported a freeze at the first battle on a new game (non-r07 set). Reproduced:
the patched build held MENU=0xFFFF for ~89 game-seconds before the menu opened, while a
hook-free control opened it at the first poll; CLK advanced normally in both. Root cause
was one constant in `tools/ffwd_amp.py`: `K0 = 28` was commented as `$k0` but register 28
is `$gp` (callee-saved); the cave clobbered it on every dispatcher call. Fixed to 26
(`$k0`). Both release sets rebuilt and cold-boot-verified into the first battle's menu
at the first poll; all gates green (verify_kernel 1680/1680 x3, verify_final,
verify_field_text, 303 tests, ruff, mypy, check_release --roundtrip 0 mismatches);
`dist/` regenerated and doc tables refreshed. Evidence: findings Session 31.

## ffwd Session 32 (2026-12-21): the MODE==1 seed gate was wrong - cold-boot casts never armed

The shipped amp-menu hook seeded its span countdown only on a menu-visible frame at
`MODE == 1`, on the belief the mode word flips 2 (load) -> 1 (interactive). Measured on
DuckStation cold boot: MODE reads 2 throughout a battle (load, intro, 40 s of interactive
menu) and 0 in field/movie, so the seed never fired in battle; the span decremented from
boot-zero into negative space (`0xf939`) and never armed - cold-boot Limit casts ran retail
(~33 clock units/sample) despite L2 held and `st == 2`. Field-seeded savestate arms
amplified only because `MENU == 0, MODE == 1` on the field seeds the span first. Fix: one
constant, `MODE_INTERACTIVE` 1 -> 2 in `tools/ffwd_amp.py`; pinning test rewritten. Both
sets rebuilt; cold boot seeds at `0x7FFF` and amplifies the Limit cinematic at ~4x
(124-136/sample, `work/qa_coldboot.py`, `COLD-BOOT FFWD OK`). All gates green
(verify_kernel 1680/1680 x3 per set, verify_final, verify_field_text, 312 tests, ruff,
mypy, check_release --roundtrip 0 mismatches); `dist/` regenerated and doc tables
refreshed. Evidence: findings Session 32.

## ffwd Session 33 (2026-12-22): 0x0018 EP gate + AMPLIFY 8, hardware A/B via cave injection

Two user rulings: L2 must speed the animation while a menu reads open (the
cast's `MENU == 0x0018` confirm-pending phase reseeded the span every
frame), and double the factor 4 -> 8. The cave counts `0x0018` as closed
when `EP_WORD == 2` and seeds only when `EP_WORD != 2` (enemy attack);
AMPLIFY is 8. `tools/qa/probe_cave_inject.py` loads the Disc 3 slot-1
summon state, writes the current cave over the restored bytes, fires the
open submenu, and samples the cutscene clock: with L2 held delta 200 vs
25 retail per 0.25 s poll in every phase (`0x0018`, `0xFFFF`, `0x0000`),
span flooring at `0x7FE1` mid-cast in both runs. Both sets rebuilt
(`--ffwd-amp --ffwd-amp-menu`), verify_kernel 1680/1680 x3, verify_final +
verify_field_text green, 325 tests + ruff + mypy clean. Evidence:
findings Session 33.
