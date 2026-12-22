# ffwd skip revival - RE findings (live investigation)

> **USER RULING (2026-12-14): this feature is NEVER to be shelved.** The "shelve / INVESTIGATION
> CLOSED" disposition in the notes below is overridden. The dead-end evidence stands (every
> RAM-resident lever is empirically dead; the battle-tick pump desyncs), but shelving is no longer
> an available outcome: the animation speed-up / skip stays an active work item and the §7 code-hook
> path is greenlit. Continue toward a working solution; do not re-close as shelved, and document
> findings as they are made. (The desync-safe bar for *shipping* a hook still applies - an
> engineering gate, not a reason to shelve.) Record: `docs/history.md` "User ruling: the animation
> speed-up and skip feature is not shelvable (2026-12-14)".
>
> **HANDOFF (2026-12-14): organized fresh-session reference - `docs/ffwd-re-handoff.md`.** That doc
> synthesizes this chronological log into a single entry point: the verdict, the dead-end evidence
> map, the RAM/code address maps, the harness constraints, the reproduction toolchain, and the one
> remaining path with its verification bar. A fresh session should start there; this file remains
> the evidence record behind it.
>
> **REVISION 2026-12-11 (RAM-mining reopen):** the "no per-episode counter" verdict below is
> superseded. A full-RAM episode-locked sweep of the `qa_ffwd_clock` wide diff - the one angle
> section 3's dismissal did not cover - found per-episode progression counters (`0x800F7F50-FA4`,
> spanning the main animation; `0x800F49D0-EC`/`0x8009DCA4`, the climax). A lever candidate now
> exists (unproven). See the final section; the next step is the empirical pump test, not more
> static RE.
>
> **UPDATE (same day, offline trajectory characterization):** the cluster is a **partial** lever -
> it drives the beat ramps (~27% of the episode); the dominant holds run on other regions
> (`0x80062D18` accumulator + `0x80096xxx` sprite records), so a cluster pump speeds up only the
> ramps, not the bulk. See the "Cluster characterization" section before spending an emulator run.
>
> **EMPIRICAL TEST (same day, `qa_pump` vs `qa_pump_ctrl`): the partial-lever hypothesis is
> refuted - the cluster pump does NOT shorten the episode.** The ramped pump moves the beat
> counters ~40-80 frames ahead of the control (at wall-clock frame 3760 the pump sits at its 24/1
> peak while the control is still at 6/19), yet every scene boundary - cutscene 3576, climax 4533,
> battle resume 4862 - is byte-identical between the two runs. The ramps run **parallel** to the
> script-gated critical path, not on it: ramp speedup contributes ~0% to episode duration. The
> RAM-mining reopen is closed - the `0x800F7F5x` counters are real and pumpable, but pumping them
> does not accelerate the cutscene. See the "Empirical pump test" section. **No cheap lever
> remains; the feature's remaining paths are deep RE of the cutscene script interpreter, or shelve.**
>
> **RAM CLOSURE (2026-12-12, `qa_saw`):** the sawtooth beat-duration timer (`0x800F7F04` - the
> countdown sweep's untested "mixed" candidate) is the last RAM timer shape. Pumped, its remaining
> countdown is driven to its floor within a few frames and its elapsed races (copy 0 to 1757, copy 1
> to 2973), yet the episode is byte-identical (cutscene 3576, climax 4533, resume 4862). **Every RAM
> timer shape is now pump-tested and dead**; the cutscene timeline has no RAM injection point in any
> direction. See "Sawtooth beat-duration timer pump".
>
> **PHASE 7 (2026-12-13, scoped RE of the step code): the interpreter avenue is characterized and
> closed - the step code is a display builder, not a pacer.** The `0x800Dxxxx` step PCs resolve to
> BATTLE.X (base `0x800A0000`); the trace region is the cutscene's per-frame display-list builder,
> and its only persistent per-episode words (`0x800D3544/46`, a halfword accumulator pair read at
> entry / written at exit of every call) are display-side state the beat machine never reads. No
> RAM-resident episode step index exists on this path - skip-to-end still lacks a write target.
> Verdict: shelve, scope narrowed; every avenue in this document is now tested or characterized
> negative. See the "Phase 7" section.
>
> **SCRIPT-BLOB DECODE (2026-12-14, `qa_ffwd_script`): the beat durations are data-driven, and the
> script VM's wait counter is a RAM injection point `qa_saw` never tested.** The duration loader
> (op `f5`, `0x800BD248`) reads ONE byte from the script blob into the wait counter (`0x8015184E` +
> slot); the wait decrementer (op `f4`, `0x800BD29C`) burns it down, moving the script cursor only
> at zero. The blob is a coherent cutscene script of `f5 NN f4` wait pairs - the durations are
> patchable data bytes, not compiled. `qa_saw` pumped the sawtooth (`0x800F7F04`, the beat machine's
> parallel timer), never this wait counter; the "no RAM injection point" verdict does not cover it.
> See "Script-blob decode".
>
> **WAIT-COUNTER PUMP TEST (2026-12-14, `qa_waitpump`): the script VM is NOT the wall-clock pacer -
> the script-data avenue closes.** Pumping the wait counter (`0x8015184E`) to 0 pins it at zero for
> the whole episode and races the slot-0 cursor ~18x (0x0c->0x5e in ~50 frames vs ~900 control), yet
> the episode window is unchanged (F3580->F4510) and 33 of 34 episode screenshots are byte-identical
> to the control (md5). The display-rebuild path is frame-locked and independent of the script
> cursor. Since holds=0 is the extreme of duration compression, blob `NN` patching cannot help
> either. The beat/display machine (register-resident step index, Phase 7) paces the episode. No safe
> RAM lever remains. See "Wait-counter pump test".
>
> **ACCUMULATOR-PAIR PUMP TEST (2026-12-14, `qa_ffwd_acc`): the last RAM lever dies empirically -
> INVESTIGATION CLOSED.** The display builder's accumulator pair (`0x800D3544/46`, read at entry /
> written at exit of every `0x800D29D4` call) was rate-matched and pumped inside the episode window
> (doubling the builder's climb, `+1500`/`+630` per frame). The pump lands and is read back - the
> pair diverges to ~2600/frame vs the control's ~1500 - yet the episode window moves zero frames
> (EPEND F4864 in both runs, every MENU/PAUSE transition identical) and all 44 episode screenshots
> are byte-identical (md5) over real cutscene content. The counter is consumed by neither pacing nor
> display: a dead-end tally. Together with `qa_waitpump` (script VM races, does not pace), `qa_saw`
> (parallel sawtooth), `qa_pump*` (parallel ramps) and `qa_ffwd_u` (tick pump desyncs), **every
> RAM-resident lever is now empirically dead on hardware.** The only remaining path is unchanged -
> a code hook into the beat/display machine's register-resident step index (runtime-computed writer,
> harness-blocked trace): deep, open-ended Ghidra RE with residual desync risk. Verdict: shelve;
> v1.6.2 ships without the skip family. See "Accumulator pair pump test".
>
> **QA_BEAT + PRE-FLIGHT (2026-12-14, `qa_beat`): supersedes the shelve verdict above.** The
> "register-resident step index" premise is false: the beat position is the RAM word `0x80095EA8`
> (gp+0x168), fully mapped (see "Beat machine decode"). But it is **dormant** in the tested episode
> family: the start path that arms `delta` never runs there, state 2 dwells the whole episode, and
> forcing the beat word changes nothing (EPEND 4864, 44/44 shots identical across three arms). This
> episode is paced BATTLE.X-side (`0x800B37EC` start, `0x800D8D78` state-2 handler); the episode-end
> state=4 writer is pointer-resident and unidentified. The two ranked RAM candidates died pre-flight
> the same day, without an emulator run: the member bytes +0x19/1A/1B feed a virtual color setter
> (`0x80043F6C`), and `0x800F1990` is a mirror re-synced from `0x800F8368` (`0x800D90E0`), which has
> no direct-form writer. What remains is one hardware step: a watchpoint on `0x80095DD4` under
> `--debugger` in a recipe that tolerates it. Per the user ruling the feature is NOT shelved.
> See "qa_beat verdict".

**Status: VERDICT reached 2026-12-11; static-scan phase CLOSED 2026-12-11** - the planned mechanism
(tick pump) is dead and the writer-trace path is blocked by the harness; the user greenlit **static RE
of the cutscene renderer** (2026-12-11), which ran to a negative result: Findings 1-3 prove the
sprite-record writer is **runtime-computed** (no built immediate in any code module, no static base
pointer anywhere), so static reference scans are exhausted and only deep Ghidra pointer-provenance RE
remains (a separate go/no-go - see Consequence). Goal: determine whether the
shelved L1+R1 "speed up / skip the limit-break & summon animation" feature can be revived by a
mechanism that does **not** desync the battle. Findings are captured here as the RE proceeds; the
final verdict gets promoted to `history.md` / `status.md` when the investigation closes.

## Why this doc exists

The skip family was shelved "for good" after `qa_ffwd_u` (2026-12-11, `history.md`) proved that
pumping the battle-tick store desyncs the battle. The user green-lit a deep-RE push to establish
whether a *safe* mechanism exists before anyone re-attempts it. This doc is the evidence record -
it is as valuable if the verdict is "infeasible" (it stops a future re-attempt) as if it is
"viable" (it is the design record).

## Established facts (hardware-verified)

### 1. The battle tick is a dead end

- Tick accumulator: `0x800F39E4`. Accumulated at engine `0x3848-0x3860`, behind the `bnez` gate at
  `0x3840` on `0x800F39E0` (current-actor word), stored at `0x3864` (`sw $r2, 0x39e4($r1)`).
- RAM scan (`qa_ffwd15`): exactly **one** copy of the tick in RAM; no second tick copy exists.
- Pointer scan (`qa_ffwd17`): no external pointer or table reaches the tick.
- `qa_ffwd_u`: pumping that one store -> acc runs ~107/frame for ~120 frames, then the clock stops,
  the menu never reopens, the battle ends mid-fight. Desync: "actions resolve against a clock the
  rest of the battle no longer reads."
- Verdict: **every variant that pumps this store is dead** (hold-to-skip, limits/summons key-skip,
  any always-accelerate clock multiplier).

### 2. The animation display driver is per-entity, not a global clock

- `0x80044AC0` (boot exe, `SCUS_941.63`) is a per-frame animation DISPLAY driver. Disassembly this
  session confirms it reads a **source** animation-definition struct (`$s0 = $a1`) at offsets
  `0/2/4/6/8/0xa/0xc/0x14/0x16/0x17/0x18`, calls five helpers (`0x80044DC0/E8C/F58/D64/FA0`), and
  writes a **dest** struct at `+4/+8/+0xC/+0x10/+0x14/+0x18` (`+0x18` gets a `0xE6000000` VRAM tag).
- Dest struct base = `0x800F50AC` (the cluster at `0x800F50B0-C`). The driver reads **no** global
  frame counter (scene1/scene4/global/acc are all absent from it). Frame progression lives in the
  source struct's frame field; the driver's four callers are render callers that copy the entity
  record into a stack struct - they do **not** advance it (section 5).
- The Start-stall (a Start press freezes the animation) is in that **caller**, which stops advancing
  the source struct. A skip hook must not reuse the engine's Start path (`qa_limitrun5`).
- The limit/summon damage-apply step is in the battle logic, not in this display driver.

### 3. The four global counters (writer probe + wide-diff mining)

| counter | address | rate | lifetime | note |
|---|---|---|---|---|
| scene1 | `0x800F1998` | +1/frame | battle scene | stops when the battle ends |
| scene4 | `0x800F39E8` | +1/4 frames (15 fps) | battle scene | leading candidate for a cinematic frame clock |
| global | `0x80062D18` | +1/frame | global | runs after victory too |
| acc | `0x800F39E4` | +91/frame during a limit episode | gated on current-actor word | the battle tick (pump = desync) |

`acc` only starts moving at the episode (frame 3600) because its accumulation is gated on the
current-actor word `0x800F39E0`, which is zero while no actor is acting.

None of the four resets at a limit-episode boundary - wide-diff trajectories over [3008, 6600] show
all four running continuously *through* the episode. So none is a per-episode "cutscene frame
counter" that could be zeroed or advanced to skip the cinematic.

### 4. The limit cutscene does not use the per-entity records

- The per-entity animation records (`0x800F1E54`, stride 152) are **static** through the whole limit
  episode (wide-diff, frames [3008, 6600]). So the cutscene's visuals are NOT driven by the normal
  per-entity animation path that the display driver consumes.
- This is consistent with the desync: the tick is the battle clock, separate from the cutscene, so
  inflating it advances one and leaves the other behind.
- Instead the cutscene rides a **display-rebuild path**: a 9-word sprite-record array at
  `0x800782F4-0x80078388` (~20-byte stride) is rebuilt every frame during the episode (changes at
  ~118 of 121 diffs, frames 3584-4536), is reset at episode start (3568: `3A808000 -> 3A004080` and
  friends), and is inactive by episode end (4862). The wider `0x80078xxx`/`0x80096xxx` display data
  is likewise rewritten per frame. These are GPU sprite packets (packed coords/tile/palette), not a
  frame counter - whatever selects each frame drives them from state not yet located.

### 5. The display driver's callers are render callers, not advancers

Disassembly of the four call sites of `0x80044AC0`: each copies the entity record's fields
(halfwords at `$s0+0/+2/+4/+6`) into a stack struct and calls the driver to draw one frame. **None
advances a frame counter.** For normal (per-entity) animations the record's frame field is therefore
advanced elsewhere - by the animation *update* function that writes the record - not by the render
caller. A hook on the render caller would draw frames faster without advancing the animation.

## Candidate mechanism (status: no viable lever found yet)

The original hypothesis - advance a frame counter while L1+R1 is held, without touching the battle
tick - had two branches, and both are now weaker than they looked:

- *Normal animations:* advance the entity-record frame field. But the render callers do not advance
  it (section 5); the advancer is the animation update function, not yet located. (Lower priority
  anyway - the ask is limits/summons, which are cutscenes.)
- *Limit/summon cutscene:* **not** scene4 and not any of the four counters - all run continuously
  through the episode (section 3). The cutscene's progression is in the display-rebuild path
  (section 4), driven by whatever writes `0x800782F4-0x80078388`.

So there is currently **no known counter that can be safely pumped**. The tick pump is dead
(section 1); the display path's driver is unlocated.

## Open questions (the RE remaining)

1. ~~Find the caller of `0x80044AC0`~~ **answered** (section 5): render callers; none advances a
   counter. The entity-record frame field is advanced by the animation *update* function (unlocated).
2. ~~Is scene4 the cinematic frame clock?~~ **answered, no** (section 3): all four counters run
   continuously through the episode; none resets at its boundary.
3. **The remaining RE - BLOCKED by the harness (2026-12-11):** trace the writer of the cutscene
   display records (`0x800782F4`; a 4-byte watchpoint on a forced limit break) to locate the
   cutscene's update function and its internal frame/timer state. Then prove, before any build,
   that advancing that state (a) actually skips or speeds the cinematic and (b) does not feed
   battle-logic timing (damage-apply, menu resume) - a wrong guess is exactly what desynced the
   battle. The trace itself is unreachable: `--debugger` (the only watchpoint-capable mode) freezes
   at ~f2200 before the ~f3568 episode, and JIT (which reaches the episode) cannot watchpoint -
   see the tracing-tool characterization below.

## Tracing-tool characterization (2026-12-11, writer-trace feasibility)

Open question 3's writer trace needs PCSX-Redux hardware watchpoints under `--debugger`
(interpreter; `spu.Speed=8`). Measured on the d3_junon forced-limit scenario (probes
`qa_ffwd_speed` / `qa_ffwd_wp1` / `qa_ffwd_wp_ep` / `qa_ffwd_cutwriter`, 2026-12-11):

- **Per-frame watchpoints are fatal.** Watching the GPU display word `0x8009665C` (rewritten every
  frame; section 4) together with the episode words drops throughput to **1.3 fps** (emulator in
  `Sl`, ~3% CPU): every frame's hit pays a pause/resume round-trip, and the episode is never
  reached. The three-word `qa_ffwd_cutwriter` trace died this way at ~f840.
- **Rare-address watchpoints are cheap.** Watching only the episode-specific word `0x800782F4`
  (quiet pre-episode - 0 hits / 1200 frames, matching section 4) runs at **138 fps**, near the
  155 fps zero-watchpoint baseline. So watchpoint *registration* costs ~11%; the *per-hit*
  pause/resume on a high-frequency address is what kills a run.
- **~43x slowdown past ~f1200 with 0 watchpoint hits.** The single-rare-watchpoint run
  (`qa_ffwd_wp_ep`) decelerates from 138 fps to ~3 fps past ~f1200 while `0x800782F4` stays at 0
  hits - so the slowdown is **not** watchpoint cost. The emulator sits in `Sl` at ~5% CPU
  (starved/sleeping), not compute-bound.
- **Attribution settled (2026-12-11): the crawl-and-freeze is `--debugger`-specific - not the
  host, not watchpoints.** Two controlled runs on the idle host (`qa_ffwd_rerun`, 1 rare
  watchpoint; `qa_ffwd_nowp`, 0 watchpoints) - both `route_ffwd_clock` + gauge top-up on d3_junon -
  each hard-freeze by frame 2200 - past the ~f1200 point where `qa_ffwd_wp_ep` decelerated: the
  100-frame checkpoint log stops at `F 2200` and no frame progresses until the wall timeout
  (exit 124, 0 shots). In `qa_ffwd_rerun` the rare watchpoint on `0x800782F4` reads `wp=0` at
  every checkpoint - the freeze lands far short of the ~f3568 episode, so the word it waits on is
  never written. The 0-wp freeze (`qa_ffwd_nowp`) rules out watchpoint cost; the idle host (load
  0.43 on 32 cores, RAM ample) rules out contention - the operator's "the PC is busy" hypothesis
  is not the cause. The contrast is decisive: the JIT/
  dynarec run `qa_ffwd_clock` - same route, same state, same top-up - sails past f2200 and reaches
  f6600 (`END consumed=true`). The game state past f1200 is fine; it is the `--debugger`
  interpreter that chokes on this battle region and hangs at ~f2200. This is the precise signature
  of the existing gotcha: the watchpoint-probe route **from a battle state is unusable on this
  build**, the dynarec cold route is the working harness (skill-gotchas.md, 2026-12-10).

**Consequence for the writer trace (open question 3): BLOCKED by the harness, not by analysis.**
The trace needs a `--debugger` hardware watchpoint on an episode word (`0x800782F4`) to fire during
the episode (~f3568). But `--debugger` hard-freezes at ~f2200 in this battle state - far short of
the episode - and the freeze is not avoidable by dropping watchpoints (the 0-wp run freezes too).
The only mode that reaches the episode, JIT/dynarec, cannot set hardware watchpoints at all. The
two halves of the requirement - reach the episode, watchpoint a word there - live in mutually
exclusive PCSX-Redux modes, so the cutscene display records' writer cannot be traced with the
current tooling.

## Verdict

**The planned mechanism is dead, and a safe skip is not a simple counter pump.** The tick store
(`0x800F39E4`) desyncs the battle (section 1). The cutscene uses no per-episode frame counter - all
four global counters run continuously through it (section 3) - and rides a per-frame
display-rebuild path (section 4) whose progression driver has not been located. The display
driver's render callers advance nothing (section 5).

**Remaining path: blocked by the harness, not by analysis.** The writer trace (open question 3) was
the last concrete lever, and the tracing characterization above shows it is unreachable: `--debugger`
hard-freezes at ~f2200 in the battle state (before the ~f3568 episode) and cannot be steered past
it by dropping watchpoints, while JIT - the only mode that reaches the episode - cannot
hardware-watchpoint. What is left is open-ended and uncertain, with no known-safe counter pump:
(a) a cold-boot `--debugger` run scripted to a battle - untested whether the battle region freezes
regardless of entry route, and costly to script; (b) high-rate JIT RAM sampling around the episode
- the wide diff already showed the cutscene region is sprite packets, not a counter, and transient
register/stack state is invisible to RAM sampling; or (c) static RE of the cutscene renderer to
locate its frame/timer state by disassembly. **The user greenlit (c) on 2026-12-11** - static RE is
now the active avenue (next section); (a) and (b) stay as fallbacks. Until one of these pays off
there is no viable lever, and the feature stays shelved.

## Static RE effort (greenlit 2026-12-11)

The writer trace (open question 3) is blocked by the harness, so the user chose the remaining
option (c): locate the cinematic's frame/timer state by **disassembly** - no emulator trace needed.
This section is that effort's evidence record; findings are appended as the RE proceeds.

### Tooling (verified available 2026-12-11)

- **Ghidra 12.2** - installed on the Windows host at `C:\Ghidra`, reachable from WSL2 at
  `/mnt/c/Ghidra`. There is **no JRE on the WSL side**, so drive the Windows headless analyzer
  through WSL interop: `cmd.exe /c C:\Ghidra\support\analyzeHeadless.bat ...` (the shell
  `support/analyzeHeadless` needs a WSL JRE, absent here). `cmd.exe` interop is confirmed. This is
  the primary tool for decompiling the cutscene renderer and cross-referencing the writes to the
  sprite-record array.
- **capstone 6.0.0** (Python) and **objdump** on the WSL side - bulk MIPS disassembly of code
  ranges pulled from the disc images (capstone for scripting, Ghidra for decompile/xref).
- **`tools/psx_disasm.py`** (new, 2026-12-11) - consolidates the ad-hoc capstone scripts the ffwd
  investigations grew in `work/` into one CLI: `<image> <ram_addr> [--len N] [--xrefs] [--base RAM]`.
  Auto-detects a PS-X EXE (load base + text file offset read from the header, not hardcoded), takes a
  raw gunzipped image with `--base`, and `--xrefs` resolves `lui`(+`ori`/`addiu`)+memory pairs to
  absolute RAM addresses. Little-endian MIPS verified against the boot exe (big-endian misdecodes).
  Lives in `tools/` because disassembly needs capstone (third-party, and `psxkit` is dependency-free
  by repo convention); its dep-free PS-X EXE header parse (`parse_psx_exe`) is the piece that would
  move to `psxkit` if the EXE patchers ever need it. Unit-tested
  (`tools/tests/test_psx_disasm.py`); `mypy.ini` carries a `[mypy-capstone]` ignore.
- **Full 2 MB RAM dump** at `work/qa_ffwd_ramdump/ram.bin`, plus per-frame captures under
  `work/qa_ffwd_records/` (anim_f3400..f5500+) and `work/qa_ffwd_frames/` - RAM-side evidence to
  anchor the disassembly (sprite-record array `0x800782F4-0x80078388`, the four counters, the
  per-entity records).
- **psxkit** is the translation text/ISO/patch layer (`codecs`/`iso`/`patches`/`text`/`textfit`) -
  not a disassembler, and dependency-free by repo convention; that is why the capstone-based disasm
  helper sits in `tools/` (above), with its dep-free EXE parse flagged as the psxkit candidate.

### Approach

1. Extract the relevant code ranges from the disc images - the battle update loop, whatever writes
   the sprite-record array `0x800782F4-0x80078388` (the display-rebuild writer, section 4), and the
   animation *update* function that advances entity-record frame fields (section 5) - and
   disassemble them (capstone for bulk, Ghidra 12.2 for decompilation and xrefs).
2. Locate the cinematic frame/timer state and the function that advances it.
3. Identify a safe advance/skip lever, and prove before any build that it does not feed battle-logic
   timing (damage-apply, menu resume) - a wrong guess is exactly what desynced the battle (section 1).

### Finding 1 (2026-12-11): the sprite-record writer is not a boot-exe built immediate

First static-RE step, run with `tools/psx_disasm.py`'s machinery over the boot exe
(`SCUS_941.63`; PS-X EXE, load `0x80010000`, text file offset `0x800`, little-endian): linear-
disassemble the whole text with `skipdata` (98 816 instructions decoded) and resolve every
`lui`(+`ori`/`addiu`) memory base.

- The boot exe references `0x8007xxxx` heavily - **848** `lui $r, 0x8007` (an aligned
  byte-pattern cross-check agrees exactly), **925** built-immediate memory accesses into the range -
  but they cluster on pages `0x80070`-`0x80077` and `0x8007e`, and **zero** land in
  `0x80078000`-`0x8007dfff`.
- The sprite-record array (section 4) is `0x800782F4-0x80078388` - squarely in that dead zone. So
  the display-rebuild writer does **not** reach the array through a built immediate in the boot exe.

Consequence: the writer is either in an **engine module** (BATTLE.X etc., a different load base) or
in the boot exe reaching the array through a **base pointer** loaded from memory - the `lui` scan is
blind to pointer-derived bases. Next static step: xref `0x800782F4` in Ghidra (decompile/xref over
the boot exe and the engine), or scan the engine modules for the array's base pointer. This narrows
section 4's "state not yet located" to those two candidates. Caveat: linear disassembly with
`skipdata` can desync at data blocks, so the resolved addresses are heuristic - but the zero-hit
result is robust because the `lui 0x8007` count is confirmed by the independent byte-pattern scan.

### Finding 2 (2026-12-11): no built immediate to the array in ANY code module

Finding 1's scan extended from the boot exe to every code container on disc 1. Each container is
gunzipped (the repo's `codecs.read_container` 8-byte-prefix form, plus the 6-byte-prefix variant
`INIT/KERNEL.BIN` / `INIT/WINDOW.BIN` carry; a raw-deflate fallback covers the rest) and
linear-scanned for `lui $r, 0x8007` + `ori`/`addiu` completing into `0x80078000`-`0x8007dfff`.

- Covered: the boot exe (Finding 1), **all `.X` engine modules** (`BATTLE/`, `FIELD/`, and the rest),
  and every gunzippable `.BIN` (`INIT/KERNEL.BIN`, `INIT/WINDOW.BIN`, the `MINI/*.BIN`, ...). 14 of
  332 module files decoded to MIPS; the other 318 are non-gzip asset containers (`.DAT`/`.MIM`/
  `.LZS`/`.BSX`) that do not decode to code at all.
- Result: **zero** built-immediate memory accesses land in the array page across the exe and every
  decodable module. The writer is not a built immediate anywhere in the disc's code.

### Finding 3 (2026-12-11): no static or aligned base pointer to the array

Finding 1's "base pointer loaded from memory" candidate, tested directly. Scanned the boot exe's
data, every `.X` module's data, and the full 2 MB RAM dump (`work/qa_ffwd_ramdump/ram.bin`) for
aligned 4-byte values equal to `0x800782F4` / `0x80078000`, or any base that with a small index
reaches the array.

- Result: **zero** static/aligned pointers to the array region anywhere. Exact-value hits: 0. The
  only aligned in-range hits (broadened to `0x80078000`-`0x80080000`) point at *other*
  `0x8007xxxx` structures - `0x8007e778`, `0x80079084`, `0x8007b364`, `0x8007f3e2` - none at the
  sprite-record array. `DSCHANGE.X` (the one non-`.X`, non-exe code module checked): 0 hits.
- So the writer does not reach the array through a static base pointer either.

### Consequence (2026-12-11): the writer is runtime-computed; static reference scans are exhausted

Both static-reference hypotheses are now exhaustively ruled out. The display-rebuild writer reaches
`0x800782F4` via **runtime register arithmetic from a non-static base** - a display buffer allocated
at run time, its base held in a register or a runtime-computed global, never a literal or a static
pointer. Two implications:

1. **A Ghidra xref on the literal address `0x800782F4` is fruitless** - xref resolves built
   immediates and static pointers, both now proven zero. It would only help if Ghidra's decompiler
   tracks the address through pointer *provenance* inside a function (a base loaded from a computed
   struct field), which is a deeper analysis than an address xref.
2. The only remaining static avenue is **Ghidra decompilation of the battle/cutscene renderer with
   pointer-provenance analysis** - finding which function computes a display-buffer base and writes
   sprite packets into it. That is a larger, open-ended effort with uncertain payoff, and even a
   located writer must then be proven not to feed battle-logic timing (section 1's desync lesson)
   before any build.

Given the feature is a non-essential convenience, every cheap lever is now proven dead (tick pump
desyncs - section 1; no per-episode counter - section 3; no built immediate - Findings 1-2; no
static pointer - Finding 3), and the sole remaining path is deep Ghidra RE with uncertain payoff,
the recommendation is to **keep the feature shelved** unless the user opts into the deep-RE
investment. The static-scan phase closes here; the deep-Ghidra phase is a separate go/no-go.

### Container-sweep closure (2026-12-11): exhaustive signature sweep - zero static writers

Findings 1-3 ruled out built immediates and static pointers; the one gap they left - code hidden in
a file that never spells the array address as a literal - is now closed. A byte-signature sweep of
all 3 045 disc-1 files returned 30 candidates, each classified:

- **9 `.MNU` menu modules** (78-99% raw decode = code): linear-disassembled and scanned for
  built-immediate accesses to `0x80078000-0x8007dfff` - **0 hits** (scanning all 13 `.MNU` files in
  the tree, a superset of the 9, is also 0 hits). Their `lui` high-halves are menu work-RAM
  (`0x8005/6/a`) and division magics (`0x5555/0x6666/0x2aaa/0xcccc`), never the array.
- **15 `.MOV`/`.STR`** video/audio streams and **6 `.MIM`/`.LZS`/`.DAT`** field/enemy data: raw
  decode 50-75% and 57-60% - compressed streams and structured data, far below the menu code's
  78-99%. The signature bytes in them are coincidental.

None carries a compressed-with-code-rate decode, so no hidden gzip module is among them either.
This matches Findings 1-3: the display-rebuild writer is runtime-computed, out of reach for every
address- or signature-based static scan. **The static-scan phase is closed**; the deep-Ghidra
go/no-go stands.

## RAM-mining reopen (2026-12-11): per-episode progression counters DO exist (unproven lever)

The static-scan closure above concluded "no per-episode counter" (section 3) and shelved the feature.
That conclusion tracked only the four *battle* counters. A full-RAM episode-locked sweep of the
`qa_ffwd_clock` wide diff - the one cheap angle section 3's dismissal did not cover (it dismissed
only the *display region* as "sprite packets, not counters") - reopens the lever question.

**Method.** `qa_ffwd_clock/log.txt` (43 718 D-lines, frames 3008-6600, 8-frame diff cadence) was
bucketed per address: pre (`<3568`) / episode (`[3568,4862]`) / post (`>4862`). Episode-locked =
silent pre AND post, active during. Result: **718 episode-locked words**; 152 fall in the known
display/sprite regions (`0x80078xxx`/`0x80096xxx`, section 4); **566 lie elsewhere** - including two
new clusters the four-counter probe never saw:

- **`0x800F7F50-0x800F7FA4` cluster - spans the bulk of the main animation** (active `[3744,4736]`,
  inside the ~`[3584,4824]` episode). Paired counters with clean ramps: `0x800F7F6C`/`F94`/`FBC`
  increment **+2/diff**, `0x800F7F54`/`F7C`/`FA4` decrement **-2/diff** (e.g. `ffe10017 -> ffe10015
  -> ...`), and `0x800F7F50`/`F78`/`FA0` toggle a `00000000 <-> 00010000` flag. These read as
  position/progress accumulators for the cutscene's movement - the main-animation driver candidate.
- **`0x800F49D0-0x800F49EC` + `0x8009DCA4` cluster - the climax ramp** (active `[4504,4784]`,
  linear +0x5B0 / +0x618 per diff). Coincides with the `menu=ffff` cinematic state (below); a
  late-phase effect accumulator, not the main driver.

**Phase map** (from the diff's C-lines, same run): `menu=0003` (limit submenu) ~f3040;
`menu=0001 pause=0001` (cutscene body, the v1.6.2 limit-pause state) `[3568,~4520]`;
`menu=ffff pause=0000` (cinematic climax) `[~4552,~4700]`; `menu=0000 pause=0000` (battle resumed)
`~4862+`.

**Why this reopens section 3.** Section 3 proved the four *battle* counters run continuously through
the episode, so none is a per-episode cutscene frame counter. That stands - but it does not exclude
*other* per-episode counters, and the `0x800F7F5x` cluster is exactly that: episode-locked,
main-animation-spanning, counter-patterned, and at a different address from the tick (`0x800F39E4`).
The earlier "no per-episode counter" was an artifact of only watching four addresses.

**Caveats - this is a candidate, not a proven lever.** The section-1 desync lesson governs: a wrong
guess desyncs the battle, and these counters' consumers are untraced (the writer trace stays blocked,
above). Two open risks: (a) the `0x800F7F5x` accumulators may feed the display-rebuild path (the
thing we want to speed - good) *or* battle-logic timing (desync - bad); (b) the cluster is a paired
+2/-2 structure with flags, so blindly inflating individual words may break its invariants. Proving
(a) and (b) needs the empirical test static RE cannot give: pump the cluster while L1+R1 is held
during the episode and observe whether the cinematic accelerates AND the battle resumes cleanly
(damage-apply, menu). That pump test - not more static RE - is the next concrete step, and it is
cheap relative to the deep-Ghidra investment.

**Status.** The shelved-feature verdict is **reopened**: a viable-lever candidate now exists
(`0x800F7F50-FA4`), unproven. Deep Ghidra pointer-provenance RE (the Consequence section's path) is
no longer the sole remaining option - the pump test is cheaper and directly answers viability.

## Cluster characterization (2026-12-11, offline): the lever is real but PARTIAL - the holds run elsewhere

The reopen above names `0x800F7F50-FA4` as the lever candidate. A full offline characterization of
its trajectory - from the same `qa_ffwd_clock/log.txt`, widened to `0x800F7F50-FBC` - pins down what
pumping it can and cannot do. **Headline: the cluster drives the animation's beat RAMPS only, about
27% of the episode. The long HOLDS that dominate the runtime are static with respect to the cluster
and run on other regions. A cluster pump speeds up the action ramps but leaves the bulk of the
cinematic at normal speed.**

### Structure (per-word, frames 3744-4736)

The cluster decomposes into three roles:

- **Up-ramps** `0x800F7F6C`/`F94`/`FBC` - high half **+2 per 8-frame diff** (2 -> 24 across a beat),
  low half static: the progression accumulators.
- **Down-ramps** `0x800F7F54`/`F7C`/`FA4` - low half **-2 per 8-frame diff** (23 -> 1 across the same
  beat): mirrors of the up-ramps.
- **Phase flags** `0x800F7F50`/`F78`/`FA0` - high half toggles `0 <-> 1` at beat boundaries.
- The rest (`F58`/`F5C`/`F60`/`F68`/`F80`/`F84`/`F88`/`F90`) change 2-3 times each (setup at a beat
  start, teardown at the climax) - one-shot parameters, not clocks.

**The pairs are complementary, so a pump must move both halves.** Verified for `F6C`/`F54`: their
ramping halves sum to a constant across beat 1 (2+23 = 4+21 = ... = 24+1 = 25). Inflating one word
alone breaks the pair - reopen caveat (b), now confirmed structurally.

### Beat timeline - why the pump is partial

The cluster ramps in beats separated by long holds; it is not a continuous clock:

| segment | frames | ~sec | cluster |
|---|---|---|---|
| beat-1 ramp | 3744-3832 | 1.5 | ramps 2 -> 24 |
| hold-1 | 3832-4024 | 3.2 | static |
| beat-2 ramp | 4024-4032 | 0.1 | ramps (short) |
| hold-2 (big) | 4032-4560 | 8.8 | static |
| climax ramp | 4560-4736 | 2.9 | ramps 2 -> 44 |

Ramps total ~272 frames (27% of the ~992-frame cluster-active episode); holds total ~720 (73%).
**A perfect cluster pump accelerates at most the ramps.**

### What runs the holds (the real runtime)

During hold-2 (4040-4560) the cluster is static but the scene is not frozen: `0x80062D18`-family
climbs +1/frame throughout and `0x80096xxx` sprite records keep updating. The busiest addresses
change on only ~12% of frames, so **no single per-frame master clock exists in RAM**:

- `0x80062D18`-family (`D18`/`D4C`/`E04`/`E08`/`E18`/`F78`): a **+1/frame position accumulator**
  (+8 per 8-frame diff), climbing steadily through the hold - a slow continuous move (camera drift /
  floating object), the likely hold pacing. Whether the script *waits* on it (pumpable) or it is
  cosmetic drift (not) is untraced.
- `0x80096xxx` (stride 0x108): sprite/GPU descriptor records - the visible animation.
- `0x80078xxx`: game-logic state.

So the episode's bulk runtime is the **cutscene script + per-object accumulators + sprite records**,
not one pumpable word. Speeding the holds means accelerating the script interpreter or every
per-object timer - far larger and riskier than the cluster pump, with no single injection point.

### Consequence for the feature

- **Cluster pump** (cheap, structurally proven lever): real but **partial** - faster ramps (~27%),
  holds unchanged. Worth an empirical test only if ramp speedup alone is wanted; it also remains the
  cheapest way to confirm the lever is desync-safe.
- **Full speedup / true skip:** needs the hold/script driver (deep RE, uncertain, no single injection
  point) or a skip-to-end-state jump (risky - the section-1 desync lesson: the post-cinematic battle
  state must be reconstructed consistently). Neither is small.
- The tick pump (`0x800A3864`) stays dead (section 1 / `qa_ffwd_u`).

**Decision point (user).** (a) test the partial cluster pump empirically; (b) deep RE of the
hold/script driver chasing full speedup; (c) skip-to-end-state; (d) shelve. Recommendation: (a)
first - cheap, confirms desync-safety, and quantifies the partial speedup so the value of (b)/(c)
can be judged against a measured result.

## Empirical pump test (2026-12-11, `qa_pump`): the cluster pump does not shorten the episode

The decision point above recommended option (a) - test the partial cluster pump first, cheap, to
quantify the speedup before judging (b)/(c). Test run: `qa_pump` (pump) vs `qa_pump_ctrl`
(control), both `route_ffwd_clock` + the d3_junon forced-limit scenario, driven by
`tools/qa/probe_ffwd_pump.lua`.

**The pump is ramp-gated, not blind.** Per the cluster characterization's structure (paired
up/down halves, sum invariant), the probe moves both halves of each pair but only while the
down-half is `>= DELTA+1` - i.e. only while the pair is actually ramping, never once it hits its
floor of 1. That gate skips the peak holds, the idle residual and the timer-driven static phase
(all `dn==1`/`0`), so the pump can never drive the mirror below 1 (no borrow corruption) and never
disturbs the states it should leave alone. Run config: `PUMP=1 PUMP_DELTA=1 EP_LO=3700 EP_HI=4900`.
The control (`PUMP=0`) validates the setup: it reproduces the episode (cutscene 3576, climax 4533,
resume 4862) with the cluster ramping cleanly under the game's own +2/-2 cadence.

**Result: the pump accelerates the cluster, but the episode timeline is byte-identical.**

- *The pump fires and works.* Main ramp under the pump: `8/17 @3744 -> 18/7 @3752 -> 24/1 @3760`
  (peak reached at 3760). Control at the same wall-clock frames: `6/19 @3760`, `16/9 @3800`,
  `24/1 @3840` (peak ~3840). At frame 3760 the pumped counter is at its peak while the control is
  still early in the ramp - the pump is ~40-80 frames ahead, exactly the acceleration the gate
  was designed to produce, with no corruption (the episode completes normally, battle resumes).
- *The episode does not shorten.* MENU transitions - cutscene start **3576**, climax **4533**,
  battle resume **4862** - are frame-for-frame identical between pump and control. The ~40-80
  frames the ramp saved do not move any scene boundary.

**Why: the cluster drives the sprite's beat position, not the scene clock.** The ramp moves the
cutscene's objects toward their pose; the hold that follows is a fixed-duration wait (the cutscene
script's timer), and the scene advances to the next beat on that timer - **not** on ramp
completion. Inflating the ramp gets the objects to their pose faster; the pose is then held for
the same duration regardless. The cluster counters are parallel to the critical path, not on it.

**Consequence: the "partial lever (~27%)" hypothesis is empirically refuted.** The offline
characterization inferred that accelerating the ramps (27% of the episode's cluster-active frames)
would shorten the episode by up to 27%. The test shows ramp speedup contributes **~0%** to episode
duration - the timeline is gated entirely by the hold/script timing. The cluster pump is not a
partial lever; it is **no lever for speedup**. (It remains a clean, desync-safe pump - the gate
holds, the battle resumes - but there is nothing for it to speed.)

This closes the RAM-mining reopen. The per-episode counters at `0x800F7F50-FA4` are real,
episode-locked and pumpable - but pumping them does not accelerate the cutscene. The episode's
runtime lives in the cutscene script's internal timing (the hold driver the cluster characterization
already identified as "the cutscene script + per-object accumulators + sprite records, not one
pumpable word"), which has **no single RAM injection point**.

### Episode-locked word pump (2026-12-12, `qa_pump_words`)

The wide diff (`qa_ffwd_clock`) surfaced two episode-locked +1/frame ramps outside the cluster -
`0x800F1998` and the global `0x80062D18` (D18) - and neither was pump-tested (the cluster test
covered only `0x800F750-F5A4`). `probe_pump_words.lua` adds +8/frame to both during the episode
(f3570-4900) on the d3_junon forced-limit scenario, sampling both every 8 frames.

Result - **both dead; episode timing byte-identical to baseline** (cutscene f3576, climax f4533,
resume f4862):

- `0x800F1998` pumps cleanly to **+9/frame** (natural +1 + injected +8) and resets to 0x18 at
  resume - it is episode-scoped. But it reached **12634** by f4856 while the episode still ended at
  f4533, so its value is **not the gate**; the cutscene does not end on a threshold of this word.
  A passive episode frame counter.
- `0x80062D18` (D18) held **+1/frame** through the whole pump window - the game **rewrites it every
  frame**, so the injected +8 is clobbered before the next sample. A game-owned absolute-write word;
  unpumpable by accumulation.

### Episode-locked countdown sweep (2026-12-12, `find_countdown.py`)

The pump test covered the **+1/frame ramp** shape. The other timer shape a script wait could take
is a **countdown** (-1/frame, ending on reaching 0). A targeted sweep of the wide diff for words
quiet before f3576 *and* quiet after f4862 (episode-locked) found **95** such words: 61 mixed,
16 flat, 17 up, **1 DOWN** - and that one is `0x800785D8`, a 4-event display word in the `disp78`
region (modal step -31, not a per-frame countdown). **Zero episode-locked countdown candidates
outside the known display/sprite/cluster regions.** No countdown timer gates the hold either, so
the RAM-injection question is closed in both timer directions.

This closes the countdown direction. With the cluster result, **no RAM word gates the
cutscene timeline**: the episode-locked ramps are passive (1998) or game-owned (D18), and the
cluster beats accelerate ~27% without moving the hold. The hold lives in the cutscene script's
internal timing - register/stack-resident, exactly as the Consequence section concluded. The L1+R1 speedup has **no RAM injection point**; only deep RE (b) or skip-to-end-state (c) remain.

### Sawtooth beat-duration timer pump (2026-12-12, `qa_saw`): the last timer shape, also dead

The countdown sweep categorized 95 episode-locked words into up / down / mixed / flat but reasoned
statically only about the DOWN bucket. Its 61-word **mixed** bucket - words carrying both an up and a
down ramp - was the one shape it never pump-tested. The cleanest member is the **sawtooth
beat-duration timer** at `0x800F7F04/F1C/F2C/F44`: each pair is a per-beat duration timer where
`F04.low`/`F2C.low` are *remaining* (count down within a beat), `F1C.high`/`F44.high` are *elapsed*
(count up), the two move in lockstep so `remaining + elapsed` is constant inside a beat - but the
duration varies per beat (`60/7/30/90/45` units in the reference run, not a uniform `0x3c`) - the
countdown ticks at ~4 frames/unit (15 Hz), and on a boundary both halves reload (F04's high
halfword flips `ffff -> fbf5 -> 2ed5 -> ...`) and a new beat starts. If the cutscene script waits on
this timer - advancing a beat when a sequence expires - driving the countdown faster would shorten
the episode.

`tools/qa/probe_ffwd_saw.lua` tests it on the d3_junon forced-limit scenario: `qa_saw_ctrl`
(PUMP=0) vs `qa_saw_pump` (PUMP=1, DELTA=4, window 3600-4900). The pump is gated, not blind:
*remaining* is decremented only while `>= DELTA+1` (never borrows through the high halfword, never
below the reset floor of 1), and *elapsed* gets the matching `+DELTA` so the per-beat sum holds by
construction. The control validates the setup - it reproduces the episode with the sawtooth running
its natural per-beat countdowns (232/16/112/352/176 frames).

**Result: the pump fires hard and the episode does not move.**

- *The pump works.* In the control, *remaining* counts down beat by beat (`58->1` over 232 frames,
  then `5->1`, `28->1`, `88->1`, `44->1`, reloading at 3624/3960/4000/4120/4560) with *elapsed*
  tracking in lockstep, at ~4 frames/unit. Under the pump copy-0 `rem` is pinned to its floor of 1
  (149 of 161 samples) and `ela` races to 1757; copy 1 (`F2C/F44`) behaves likewise but its elapsed
  races higher (2973) because the game reloads the two word pairs on slightly different schedules.
  The game still reloads beats under the pump - it reads the mutated timer state when it does - so a
  mid-episode reload lands at 3744 instead of the control's 3960, with no corruption (episode
  completes, battle resumes).
- *The episode does not shorten.* Scene boundaries - cutscene **3576**, climax **4533**, battle
  resume **4862** - are frame-for-frame identical between pump and control. The beat-duration timer
  is **parallel** to the script-gated critical path, exactly like the cluster ramps: spinning it
  faster does not advance the cutscene. It does feed the intra-episode beat-reload schedule (which
  shifts under the pump), but not the episode duration - the endpoints are script-gated.

Two probe artifacts, both harmless to the verdict (the boundaries above come from the MENU/PAUSE
D-lines, not the probe's own markers): the pump window (`EP_HI=4900`) overshoots the episode end
(4862) by 38 frames, so elapsed keeps accruing after the game zeroes the timer (12 -> 156, then
frozen) while the control stays at 0; and the probe's `EPEND` marker misfired at 3569 - the menu word
is also `0000` before the cutscene starts - fixed in the probe to require the episode to have
started first.

This closes the duration/mixed timer shape. With it, **every RAM timer shape is pump-tested and
dead** - ramps (passive `0x800F1998` / game-owned `0x80062D18`), countdowns (display-only
`0x800785D8`), cluster beats (parallel), and sawtooth durations (parallel) - plus the tick
accumulator (desync). The cutscene timeline has no RAM injection point in any direction; the hold
lives in the cutscene script's register/stack-resident internal timing.

### Where this leaves the feature

Every cheap lever is now proven dead with evidence: the tick pump desyncs the battle (section 1 /
`qa_ffwd_u`); the four battle counters are not per-episode clocks (section 3); no built immediate
and no static pointer reach the display-rebuild writer (Findings 1-3, container sweep); and the
per-episode cluster counters, the episode-locked ramps (`0x800F1998`, `0x80062D18`) and the
sawtooth beat-duration timer (`0x800F7F04`) do not gate the timeline. What remains is only:

- **(b) deep RE of the cutscene script interpreter** - locate the hold/frame timing inside the
  script (likely register/stack-resident, since no RAM word gates it) and find a safe advance
  lever. Open-ended, no single injection point, and the writer is runtime-computed (the Consequence
  section), so it needs Ghidra pointer-provenance analysis with uncertain payoff.
- **(c) skip-to-end-state** - jump the cutscene to its post-state on L1+R1. Risky: the section-1
  desync lesson says the post-cinematic battle state (damage applied, actor positions, menu) must be
  reconstructed consistently, which needs the same script RE to do safely.
- **(d) shelve** - the evidence-backed default. The feature is a non-essential convenience and the
  cheap routes to it are exhausted.

Recommendation: **shelve (d)** unless the user opts into the deep-RE investment (b), with the
understanding that (b)'s payoff is uncertain - the timeline is script-gated, and even a located
driver must be proven desync-safe before any build.

### Deep-RE sweep closure (2026-12-12): every module swept; the boot EXE holds a display-side sprite sequencer, no new lever

The user greenlit (b). Findings 1-3 and the container sweep swept every module for *display-array*
refs (`0x800782F4`) only; this closes the remaining gap - a lui-derived reference scan for the
*episode-counter / D18 / sawtooth / tick* ranges over **every** disc-1 code module (boot EXE
`SCUS_941.63` + all six `.X` overlays; reuses `recon_ffwd_scan.py`'s proven lui-base + ori/addiu +
load/store tracking via `work/scan_all_modules.py` / `work/scan_boot.py`, throwaway).

| module | episode-range refs | what they are |
|---|---|---|
| `BATTLE.X` | 9 | tick/pause battle-clock words only (`0x800F39E0/E4`) - already ported (v1.6.x) |
| `BATINI.X`, `BATRES.X`, `BROM.X` | 0 | - |
| `DSCHANGE.X` (raw code) | 0 | - |
| `SCUS_941.63` (boot EXE) | 81 | **all** to the `0x80062D00-40` struct; none for display array, episode counters, sawtooth or tick |

The boot EXE refs cluster densest at VA `0x80045A74`-`0x80048954`, right after the display driver
(`0x80044AC0`). They decode to a **sprite-frame sequencer**:

- `[0x80062D04]` - slot counter, `+1` then `andi 0x3f` (mod 64) each step.
- `[0x80062D08]` - threshold; `(counter+1) & 0x3f == threshold` fires an event (handler `0x80045A58`).
- The counter indexes 96-byte slots (`counter*96` = `sll 1; addu; sll 5`) around `0x8009AD40`,
  writing per-slot sprite data.
- `[0x80062D18]` (D18, the global +1/frame accumulator) is stored by the per-frame callee at
  `0x800462C8` - the "game rewrites it every frame" that section 3's mining measured.

Struct access map in `0x80045000`-`0x80048A00`: 13 stores / 67 loads. The slot counter and
threshold are written *inside this function family* (`[0x80062D04]` at `0x80045CC8`/`0x80046060`/
`0x800463D4`; `[0x80062D08]` set at `0x80045F2C`, reset at `0x80046048`/`0x800463BC`), so this is
boot-EXE-display-managed state, not an external per-frame rewrite.

**Verdict - no lever reopened.** The sequencer is display-side (which of 64 slots to render); the
hold stays script-owned, exactly as `qa_pump` (cluster) and `qa_saw` (sawtooth) concluded for the
other display/timer counters. `[0x80062D04]` is the one episode-adjacent counter never pump-tested,
but it is the same display-side shape as the dead ones and the timeline is script-gated, so its
prior is low. The sweep's real value is negative-and-mechanistic: it confirms from the other
direction that **no module statically references the display array, episode counters, sawtooth or
tick neighbours - the writers are runtime-computed** (Findings 1-3 / container sweep), and it names
the boot-EXE sprite sequencer for the record. Deep RE (option b) is exhausted: no static injection
point remains to find.

## Cold-boot battle survival (2026-12-12): the `--debugger` freeze is Junon-specific, not general

The Verdict's fallback (a) - "a cold-boot `--debugger` run scripted to a battle - *untested whether
the battle region freezes regardless of entry route*" - is now tested. Cold-boot Disc 1 +
`--debugger` + `route_ext` + `tools/qa/probe_ffwd_battletest.lua` (heartbeat + battle-state words,
zero watchpoints) ran to f19500: the opening battle was entered at f17910 (`mode=2`, menu `ffff` then
`0001`) and `mode=2` held clean through f19500 - 1590+ frames of battle, exit 0, 651 heartbeats, no
freeze (`work/qa_ffwd_battletest/log.txt`).

**This corrects the scope of the tracing characterization.** The interpreter choke is *not* a general
battle-region limit; it is specific to the d3_junon (Junon) battle state. Disc 1's opening-battle
region traces fine under `--debugger`. Option (a) is therefore viable for Disc 1 battles - though the
opening battle has no limit cinematic, so that alone still does not trace the cutscene writer.

The Junon freeze's shape points at a way in. It hangs at ~f2200 *after 2200 frames of battle* - a
one-shot signature (a per-frame choke would hang at f1, not run 2200 frames first). Active next step:
capture a d3_junon state under JIT just before the ~f3568 episode (by then the f2200-choking code has
already executed), restore *that* state under `--debugger`, and watchpoint `0x800782F4` as the
cinematic plays. Open question: whether the cutscene code itself is interpreter-clean or chokes too.

## Writer trace (2026-12-12, `qa_ffwd_trace`): the cutscene writer is identified; the base pointer is `0x80062F24`; the lever is still not found

The Cold-boot section's active next step ran. `tools/qa/probe_ffwd_capture_trace.lua` (via
`work/qa_ffwd_trace/_run.lua`) restored `work/qa_ffwd_capture/d3_cap3600.state` - the Junon capture at
~f3600, past the battle's f2200 freeze, cutscene active - under `--debugger` with write watchpoints on
the three display words (`0x800782F4`, `0x800783C0`, `0x8009665C`), logging the first 3 hits per cluster
and heartbeating every 20 frames.

**All nine writer PCs fired at frame 1** (`work/qa_ffwd_trace/log.txt`):

| watched word | writer hits | store |
|---|---|---|
| `0x800782F4` | `0x80026E18`->F4, `0x80026E28`->F5, `0x80026E5C`->F6 | `sb` `sb` `sh` |
| `0x800783C0` | `0x800286DC`->C0, `0x800286EC`->C1, `0x800286FC`->C2 | `sb` `sb` `sb` |
| `0x8009665C` | `0x800309C0`->`0x8009665E` x3 | `sh` |

This answers the Cold-boot open question - *the cutscene code does not choke at frame 1*: it runs
interpreter-clean enough to execute the first frame's display writes. But the heartbeat never fired -
**no `HB` line at frame 20 in the 430 s window** - so execution either collapsed below one frame per
~21 s under per-hit pause/resume overhead (three watchpoints, two on words the active cutscene
rewrites many times per frame) or hung just past frame 1. The writer PCs - the trace's goal - are
captured either way.

Disassembly (boot EXE `work/colorfix_tree_d1/SCUS_941.63.orig`, `tools/psx_disasm.py`):

- **Clusters 1-2 are display-record builders.** Every store is `lui $v0, 0x8006 / lw $v0,
  0x2f24($v0)` then `sb/sh` at `+0x6..+0x14`. The array base is **never an immediate** - it is reloaded
  from the pointer variable at **`0x80062F24`** on every write. That is the runtime-computed base
  Finding 3 predicted and the container sweep could not find statically. Cluster 1 also calls a display
  helper (`jal 0x80046634`).
- **Cluster 3 is a read-modify-write counter**: `lhu` -> `addu` -0x101 -> low-byte boundary check ->
  `sh` (plus `jal 0x80030e7c`). A phase/timer update on the GPU word, not a record build.

**Verdict - writer identified (open question 3 answered), lever still not found.** `0x80062F24` pins
where the display array lives and the writers are named for the record. But the writers are the display
*output*; the animation *clock* that says "advance to frame N" is still unlocated - it lives in the
writers' caller (the cutscene update loop), and the timeline is script-gated as `qa_pump`/`qa_saw`
established. The cluster-3 counter is GPU-side. The missing frame-20 heartbeat also closes the cheapest
dynamic route to that caller: `--debugger` cannot observe the cutscene past its first frame. Remaining
avenue is static - disassemble the writers' caller to find the frame counter it reads - with a low
prior given the script gating, and any hook that advances it must still be proven desync-safe.

### Writer-caller closure (2026-12-12): the writers' caller chain is display output - no frame counter there to pump

The writer trace left one avenue open: "disassemble the writers' caller to find the frame counter it
reads." That avenue is now closed statically. Boot-EXE call graph (`work/colorfix_tree_d1/SCUS_941.63.orig`;
raw-word `jal` scan, 1592 edges / 397 entries, via `tools/psx_disasm.py`), walked upward from the
writers' clusters:

- **Drawer `0x80026F44`** (cluster 1's writer's caller) is a pure record-list renderer: it walks the
  list (`$s0` <- `$a2`), `jal 0x80026C5C` (writer) per record, and loops while a counter is below
  `[gp+0xB8]`. It draws whatever list it is handed; it advances nothing. 41 call sites - a widely-used
  renderer, not a single per-frame cutscene driver.
- **Display driver `0x80044AC0`** has exactly two callers (`0x80026B14`, `0x80044404`); `0x80044404`
  is a wrapper loading the destination struct via `[0x80062BF8]`. A `lui`-tracked scan of the driver
  body finds **no direct `0x80062C04/06` reference** - every `0x8006xxxx`/`0x8007xxxx` access is an
  offset-0 deref through a loaded pointer. So status #2's "frame/position temporaries clamped vs
  globals `0x80062C04/06`" means those globals are RAM *clamp bounds* while the current frame/position
  is a register/stack temporary - there is no pumpable frame word display-side. Same shape as the dead
  slot counter `0x80062D04`.
- **The driver's caller `0x80026B14`** only reads/writes the display-array base pointer `0x80062F24`
  (setting it up for the call) - display setup, not a frame counter.
- **`0x800212A8`** (reaching both the drawer and render `0x80021F58`) is state-gated:
  `lh $v1, 0x94($gp)` == 2, then `[0x80062D7E] & 0x820` - a mode/flag dispatcher.

**Verdict - the last static avenue closes negative.** No frame/hold counter exists anywhere in the
writers' caller chain - drawer, display driver, state dispatcher, base-pointer setter. This is the
structural corollary of the RAM-mining verdict and the Deep-RE sweep: the display path is pure
*output*, and the episode's runtime lives entirely upstream in the cutscene script interpreter's
internal (register-resident) timing. Option (b) is exhausted at the writer-caller level too; reviving
the feature still needs a hook into the script interpreter itself (deep, uncertain payoff) or a risky
skip-to-end-state (c) - neither is a lever this trace can find.

**Structure and the verification wall (2026-12-12 follow-up).** The per-frame writer function is
`0x80026C5C` (the writers at `0x80026E18/E28/E5C` live inside it); it has exactly **one caller** -
the drawer `0x80026F44` (call at `0x80026FE0`) - and the drawer itself has **43 call sites** across
the boot EXE, a widely-used record-list renderer (`$s0 <- $a2`, walks the list, early-outs on a
`0xFF` terminator and a `[gp+0xB8]` global gate). So the per-frame cutscene update loop that
advances the episode timeline is one of those 43 callers, and the interpreter's frame counter lives
upstream of all of them. That is the deep-RE target for any revival - but it collides with a harness
wall: the fine-grained tracing tools cannot observe the cutscene past its first frame at usable
speed (Junon `--debugger` freezes at ~f2200; the restored-state watchpoint run collapsed at frame 1,
`qa_ffwd_trace`; the `qa_ffwd_trace0b` correction below - the cutscene crawls at tens of seconds per
frame rather than hanging, and the frame-1 reserved-opcode crash was non-deterministic), so an
interpreter hook could only ever be checked coarsely - JIT-run screenshots
and save-state diffs of the `qa_limitrun3-5` limit scenario - never proven desync-safe by tracing.
Given the section-1 desync lesson (pumping the tick store ended the battle in victory mid-fight,
menu never reopened), shipping an unverifiable cutscene-clock hook is not defensible.
**Recommendation: shelve** - or proceed only with the user explicitly accepting coarse-verification
risk plus a playtest gate for desyncs.

**Caller ranking (2026-12-12, static, harness-free).** Scanning all 43 drawer call sites for
update-loop signatures (backward branch edges, counter increments, record-list pointer arithmetic in
`$a2`) surfaces per-subsystem renderers, not a timeline driver: the top hits (e.g. `0x800233F4` /
`0x80023484` inside the function at `0x800230C0`) are UI state machines - a 7-state jump-table
dispatcher on `[gp+0xB4]` with a small per-state counter at `[gp+0x1DC]` (bounded by 15), drawing
records from `0x80049248`. None references the D18 episode counter (`0x80062D18`, the +1/frame
timeline that survives past victory). Statically picking the cutscene update loop out of the 43 is
therefore low-yield: the timeline is not a per-caller counter, so revival truly needs dynamic
interpreter RE - which the harness wall above blocks.

### Per-frame trace correction: the cutscene crawls, it does not hang (2026-12-12, `qa_ffwd_trace0b`)

The wall above conflates three runs. A purpose-built zero-watchpoint probe
(`tools/qa/probe_ffwd_trace0.lua` - per-frame logging, written to discriminate "crawl" from
"choke") separates them:

| run | watchpoints | ffi | outcome |
|---|---|---|---|
| `qa_ffwd_trace` | 3 | - | all 9 writers fire at frame 1, then silent in 430 s (watchpoint pause/resume overhead) |
| `qa_ffwd_trace0` | 0 | old (D18 reads 0) | `[CS]` stack corruption + reserved opcode @ `0xA0010014`, exit 255 |
| `qa_ffwd_trace0b` | 0 | fixed | F1-F7 clean, **exit 124 (timeout)** - no crash, no hang |

`qa_ffwd_trace0b` (`work/qa_ffwd_trace0b/log.txt`):

```
F 1 pc=BFC00434 D18=00000000 ... disp2F4=00000000   <- kernel/restore frame
F 2 pc=8003D04C D18=000040A6 ... disp2F4=7C100CA8
F 3 pc=800D32B4 D18=000040A8 ...
F 4 pc=800D3098 D18=000040A9 ...
F 5 pc=8003D098 D18=000040AA ...
F 6 pc=8003D098 D18=000040AA ...
F 7 pc=800D3354 D18=000040AC ...
```

Three corrections:

1. **The cutscene runs interpreter-clean past frame 1.** D18 (`0x80062D18`) climbs `0x40A6 -> 0x40AC`
   over F2-F7 (+6 in 5 intervals, ~+1.2/frame - the episode-timeline behaviour the hold analysis
   predicted), and `disp2F4` reads a real value (`0x7C100CA8`), so the fixed-ffi read path works.
   There is no frame-1 collapse in the cutscene code.
2. **The frame-1 reserved-opcode crash was non-deterministic.** `qa_ffwd_trace0` (heartbeat, old ffi)
   hit `[CS]` stack corruption + reserved opcode @ `0xA0010014` (exit 255); `qa_ffwd_trace0b`
   (per-frame, fixed ffi) - same state, same flags, zero watchpoints - passed F1-F7 without it. A
   fragile restore+debugger interaction, not the cutscene. (The old ffi also read D18 as 0 - a broken
   read path, not the game state.)
3. **The wall is speed, not a stop.** trace0b logged 7 frames before its wall-clock timeout - frame 1
   (kernel/restore) plus six cutscene frames. The companion heartbeat run spent ~150 s reaching
   frame 1 alone, and the post-boot budget bought only six more, so cutscene frames crawl at tens of
   seconds each under `-interpreter` (battle frames idle; cutscene frames run the full render
   pipeline). Extrapolating to the f3744+ holds is a days-long proposition. Dynamic per-frame RE to
   the holds stays blocked - by budget, not by a frame-1 wall.

**PC lead (new - dynamic).** The per-frame PCs anchor the cutscene's update path, something the
static 43-caller scan never had: `0x8003D04C`/`0x8003D098` (boot EXE) and `0x800D3098`/`0x800D32B4`/
`0x800D3354` (an overlay at `0x800Dxxxx`, module not yet identified). The boot-EXE side
(`tools/psx_disasm.py work/colorfix_tree_d1/SCUS_941.63.orig 0x8003D04C`) is a delay/wait helper:

```
0x8003d04c: lw  $v0,0x10($sp)       ; stack-local countdown
0x8003d054: addiu $v0,$v0,-1 ; sw
0x8003d064: bne $v0,$v1,0x8003d098  ; counter != target -> check clock
0x8003d098: lw  $v0,0x1568($v0)     ; v0 = [0x80051568]  (boot-EXE global clock)
0x8003d0a4: slt $v0,$v0,$a0         ; clock < threshold?
0x8003d0a8: bnez $v0,0x8003d04c     ; yes -> keep waiting
```

It loops until the global clock `[0x80051568]` reaches the caller's threshold `$a0` (or a counter
hits `$v1`) - so the cutscene paces itself by waiting on a boot-EXE clock word. That is the first
concrete "what says advance" candidate the trace has produced. The overlay-side PCs are the
cutscene-specific half and need the module identified to disassemble.

**Verdict.** The correction downgrades the wall from "collapsed / cannot observe" to "crawls /
observation is budget-bound", and the PC lead upgrades the avenue from "static scan exhausted" to "a
dynamic anchor in hand". The core verdict stands: the timeline is script-gated (`qa_pump`/`qa_saw`),
a naive clock pump desyncs (section 1), and no desync-safe lever is proven. The most promising
untested idea is an L1+R1-gated early-out on the delay helper (or the clock it waits on) - it must be
proven against the section-1 desync lesson before shipping, and the cutscene's slowness means even
that proof stays coarse (JIT-run screenshots + save-state diffs, as above).

## Cutscene clock mechanism (2026-12-12, static): what advances the beat clock - the dispatcher, its registration, and why the lever stays unproven

The PC-lead trace (`qa_ffwd_trace0b`, section above) found the cutscene's update path waiting on the
boot-EXE clock word `[0x80051568]` through the delay helper `0x8003D024` (that helper's wait loop is
disassembled in the PC-lead section: it spins until `[0x80051568]` reaches a beat threshold computed
from `[0x800504A8]`). This section closes the loop from the other side - what writes that clock, and
what drives the writer. All disassembly is fresh from `tools/psx_disasm.py` against
`work/colorfix_tree_d1/SCUS_941.63.orig` (2026-12-12).

**The writer is a dispatcher, `0x8003D828`.** It adds 1 to `[0x80051568]` per call, then calls each
non-null slot of the 8-entry callback table at `0x80051548`:

```
0x8003d828: lui $v0, 0x8005
0x8003d82c: lw $v0, 0x1568($v0)        ; v0 = [0x80051568]  (the clock)
0x8003d830: addiu $sp, $sp, -0x20      ; frame; $s0/$s1/$ra saved below
0x8003d838: move $s1, $zero            ; i = 0
0x8003d840: lui $s0, 0x8005
0x8003d844: addiu $s0, $s0, 0x1548     ; table = 0x80051548
0x8003d84c: addiu $v0, $v0, 1          ; clock + 1
0x8003d850: lui $at, 0x8005
0x8003d854: sw $v0, 0x1568($at)        ; [0x80051568] = clock + 1  (base $at = 0x80050000)
0x8003d860: lw $v0, 0($s0)             ; slot = table[i]               <- loop head
0x8003d868: beqz $v0, 0x8003d878       ; null slot -> skip the call
0x8003d86c: addiu $s0, $s0, 4          ; delay slot: advance table ptr
0x8003d870: jalr $v0                   ; call slot fn ($a regs pass through; no arg setup here)
0x8003d878: addiu $s1, $s1, 1          ; i++
0x8003d87c: slti $v0, $s1, 8
0x8003d880: bnez $v0, 0x8003d860       ; i < 8 -> next slot
```

The writers of `[0x80051568]` located in this pass are the dispatcher's `+1` above and the reset
zeroing below; the cutscene side only reads it (the helper's wait).

**The dispatcher is registered once, by an init/reset function `0x8003D7D0`.** It sets a mode word,
zeroes the clock, clears the 8 callback slots, loads the dispatcher's address into `$a1`, and calls
the registration thunk:

```
0x8003d7d4: lui $a0, 0x8005
0x8003d7d8: addiu $a0, $a0, 0x1548     ; a0 = table 0x80051548
0x8003d7dc: lui $v1, 0x8005
0x8003d7e0: lw $v1, 0x156c($v1)        ; v1 = [0x8005156C]  (a pointer)
0x8003d7e4: ori $v0, $zero, 0x107
0x8003d7ec: sw $v0, 0($v1)             ; *[0x8005156C] = 0x107  (mode/type word)
0x8003d7f0: lui $at, 0x8005
0x8003d7f4: sw $zero, 0x1568($at)      ; [0x80051568] = 0  (zero the clock)
0x8003d7f8: jal 0x8003d8cc             ; clear the callback table
0x8003d7fc: ori $a1, $zero, 8          ; delay slot: a1 = 8 (count for the clear)
0x8003d800: lui $a1, 0x8004
0x8003d804: addiu $a1, $a1, -0x27d8    ; a1 = 0x80040000 - 0x27d8 = 0x8003d828 (dispatcher)
0x8003d808: jal 0x8003d0f0             ; registration thunk
0x8003d80c: ori $a0, $zero, 0          ; delay slot: a0 = 0
```

The table-clear `0x8003D8CC` is the expected loop - `beqz $a1` done, then `sw $zero,0($a0)` /
`addiu $a0,$a0,4` / `addiu $a1,$a1,-1` / `bnez` - zeroing `$a1` words at `$a0`; called here with
`(0x80051548, 8)`.

**The thunk `0x8003D0F0` hands the dispatcher to a controller object:**

```
0x8003d0f0: lui $v0, 0x8005
0x8003d0f4: lw $v0, 0x1534($v0)        ; v0 = [0x80051534]  (controller object)
0x8003d0fc: sw $ra, 0x10($sp)
0x8003d100: lw $v0, 8($v0)             ; fn ptr at object + 8
0x8003d108: jalr $v0                   ; call it; $a0=0, $a1=dispatcher pass through
```

So the dispatcher is not reached by a direct `jal` in this pass: it hangs off the handler slot at
`object + 8` of the object at `[0x80051534]`, and whatever ticks that object drives it. The clock
advances once per dispatcher call. What ticks `[0x80051534]` was not traced - the per-frame cadence
is inferred from the cutscene's wait-on-clock pacing, not from a call-site count.

**What this means for the lever.** Both sides are now mapped: the cutscene's update path waits for
`[0x80051568]` to reach a caller-supplied threshold (helper `0x8003D024`: an `slt`/`bnez` loop on
`clock < $a0` with a countdown bail, PC-lead section), and the dispatcher advances that clock on its
own cadence, separate from the display path the writer trace found. What the 8 callbacks do, and
what the overlay step code (the `0x800Dxxxx` PCs the trace logged) does after each wait, are not yet
traced - so the consistency contract is unknown. That is precisely why touching the clock is risky
rather than safe:

- **Pumping the clock** (faster `+1`s, or calling the dispatcher more often) makes beats complete
  sooner and fires the 8 callbacks more often. The script gates each beat on the clock and the
  callbacks hang off the dispatcher's cadence; neither is known to tolerate a changed rate, so a
  pump risks the same script/callback desync class that killed the battle-tick pump (`qa_ffwd_u`,
  section 1).
- **An L1+R1 early-out on the helper** (skip the wait) has the identical failure mode: the step code
  advances to the next beat before the clock - and whatever the callbacks drove - has caught up.

Neither is proven safe, and the mechanism map sharpens the risk rather than removing it. The
cutscene clock joins the shelved list: a real, now fully mapped pacing subsystem, but it offers no
acceleration point whose consistency with the cutscene script and its callbacks is established.
Reviving the feature still needs the script interpreter's internals (uncertain payoff) or a risky
skip-to-end.

If reviving is still pursued, the concrete unknown is the beat/callback contract: what the 8
dispatcher callbacks do, and what the overlay step code does after each wait. The next RE target is
the overlay module that populates the callback table `0x80051548` and those `0x800Dxxxx` PCs - not
more RAM mining. Every RAM-side injection point is now mapped, and none is proven safe blind.

## Early-out lever test (2026-12-12, `qa_earlyout*`): inert on hardware - the wait is not the pacer

The mechanism map above left exactly one lever untested: force the boot-EXE delay helper
(`0x8003D024`) to return on every call, skipping its wait-on-clock loop and the timeout
callbacks. Patch: `slt $v0,$v0,$a0` at `0x8003D03C` -> `addiu $v0,$zero,0` (`24020000`), so the
`beqz @0x8003D040` always branches to the exit. Probe `tools/qa/probe_earlyout.lua`, route
`tools/qa/route_earlyout.txt` (d3_junon state, walk right, confirm through the Junon cutscene
beats; gauge top-up; verdict = limit consumed + clock trajectory + menu/pause). Three dynarec
arms - the only mode that reaches the episode:

| Arm | Patch @ `0x8003D03C` | Persisted? | t0 | clk_end |
|---|---|---|---|---|
| `qa_earlyout_ctrl` (EA=0) | none (readback = original `0044102a`) | n/a | 3414 | 0000453c |
| `qa_earlyout` (EA=1, write at f1) | `24020000` | no - region not loaded yet, write wiped | 3414 | 0000453c |
| `qa_earlyout2` (EA=1, write at f10) | `24020000`; STICK f100/f1000 | yes (READBACK f3200) | 3414 | 0000453c |

Region-load window: the address reads `00000000` at f1 (not yet loaded) and the f1 write is gone
by f3200, while the f10 write persists through f3200 - the code region (re)loads between f1 and
f10. The f10 patch therefore precedes the helper's first possible execution by a wide margin:
the episode window (`menu=ffff`) opens at F2310 (F2300 still reads `menu=0000`), and the
mechanism map places the helper's only observed caller in the cutscene step code.

The patch demonstrably executed, so JIT staleness is excluded empirically: the EA=1 arm's gauges
diverge from control inside the episode window (below), which the unpatched code path cannot
produce - the dynarec ran the patched bytes. (The region-load window and the >2300-frame margin
to the episode only corroborate; no in-field caller of the helper is identified.)

Result. All three verdicts are byte-identical (`t0=3414 consumed=true clk_end=0000453c
menu=0000 pause=0000`), and the cutscene clock (`0x80051568`) column is identical on every
sampled F-line (0 differing of 472) - the patch changes neither the episode's duration nor the
dispatcher's cadence. One nuance: the battle-state gauges (menu/pause/mode/actor/gauge) diverge
between the arms from F2600 to F4730 and reconverge by the tail - the early-out is not
side-effect-free (it skips the wait and the timeout callbacks' state work), but those side
effects do not reach the episode's timing or its end state. Reading: the helper's wait is not
what paces the episode - each beat's duration is imposed elsewhere (the script's step work, or
work the wait merely overlaps with), which is the RE target named above.

Interpreter-mode confirmation is blocked by the harness: `--debugger` hard-freezes at ~f2200 on
this route/state (qa_ffwd_rerun/qa_ffwd_nowp, 2026-12-11); the new `qa_earlyout_i0`/`_i1` freeze
at F2260/F2030 with the clock still advancing - the same Junon-specific signature, both before
the episode. emu.py forces the `-debugger -interpreter` pair with no passthrough, so a bare
`-interpreter -no-debugger` control cannot be run through the harness.

**Verdict.** The early-out lever is empirically inert for its purpose: forcing the helper to
return early does not shorten the episode and does not desync it. Every lever named in this
document has now been tested and is dead or inert: tick pump (desync, `qa_ffwd_u`),
cluster/word/countdown/sawtooth timers (parallel, `qa_pump*`/`qa_saw`), static injection points
(none, Findings 1-3 + sweep), writer trace (harness-blocked), early termination (inert, this
section). The skip family stays shelved; the only remaining avenue is the beat/callback contract
RE - what actually gates beat advancement (script step work vs display work vs clock threshold) -
open-ended, uncertain payoff.
## Beat/callback contract: mapping (2026-12-12, qa_ffwd_ramdump)

The RE target named in the verdict above - what gates beat progression - is now substantially
mapped from the battle-state RAM dump (`work/qa_ffwd_ramdump/ram.bin`, d3 @ f10). Boot-EXE
addresses unless noted; the module region (0x800A0000+) is BATTLE.X.

**Dispatcher and clock.** `0x8003D828` (the dispatcher) adds +1 to the cutscene clock
`[0x80051568]` per call, then calls each non-null slot of the 8-entry callback table
`0x80051548..0x80051564` via `jalr $v0`; the table base is built `lui $s0,0x8005; addiu $s0,
$s0,0x1548`. Init/reset `0x8003D7D0` zero-clears the clock and all 8 slots and loads the
dispatcher address into the controller object.

**Registration.** `0x8003D8A0` = `set_callback(index $a0, fn $a1)`: builds `&table[index]` and
stores `$a1` only if it differs. No direct `jal` reaches it - it is a vmethod: the controller
object `[0x80051534] -> 0x80051514` is a vtable object whose slot +0x14 holds `0x8003D8A0`.
Cutscene code registers callbacks through `controller->set_callback(...)` (vtable `jalr`), which
is why an immediate-offset store scan finds no table fills.

**The one live callback is a state machine.** In this state only slot0 is filled: `0x8001155C`.
It reads a halfword phase state `[0x80095DD4]` (`lhu`, values 0..4), bounds-checks `< 5`, and
dispatches through a jump table at `0x80010000` (`jr $v0`) to per-phase handlers - one case calls
`0x800D8D78` (BATTLE.X). Readers of the state word: `0x80011560` (this callback), `0x80012154`,
`0x8001222C`, `0x800B3194`. Writers: zeroing at `0x80011750 / 0x8001385C / 0x800138BC /
0x80013B34 / 0x80013DEC / 0x80014124 / 0x80022C34` (init/reset); non-zero set at `0x800144A0`
and `0x800B3828` (module region).

**Gating answer.** Beat progression is gated by the dispatcher's per-tick cadence (clock
increment + callback fire); the callback's phase machine advances on the same cadence. The wait
helper is downstream of this (early-out proved the wait is not the pacer), and the phase state
`[0x80095DD4]` is the concrete per-beat state lead the prior sweep could not name.

**Still untraced.** The full episode step index (which step of the script the episode is on) is
not `[0x80095DD4]` - that is a 5-state sub-phase machine. The step-index layout and the
phase-advance logic inside the handlers remain register-resident/untraced, so skip-to-end still
lacks a write target.

**Verdict (unchanged).** Mapping this contract surfaces no safe lever: the cadence is the frame
loop's, and running the dispatcher/callbacks faster than real time is the same desync class as the
tick pump. The state word is recorded as the concrete lead for any future skip-to-end attempt, not
as a shippable mechanism. The skip family stays shelved.

## Phase 7 (2026-12-13): the step code resolved - display builder, not pacer; avenue closes

The beat/callback section named the remaining RE target: "the overlay module that populates the
callback table `0x80051548` and those `0x800Dxxxx` PCs." This section resolves that module,
characterizes the step code, and closes the avenue.

### Module identity: BATTLE.X

The `0x800Dxxxx` region is **BATTLE.X**: load base `0x800A0000`, gunzipped size `0x538AC`, range
`0x800A0000`-`0x800F38AB` (container: 8-byte prefix then one gzip member; a second `1f8b` magic
inside the stream is coincidental deflate data, not a second member). Raw pull
`work/ffwd_re_battle.bin`, decoded with `tools/psx_disasm.py --base 0x800A0000`.

### The step code: a per-frame display-list builder

The trace-PC region `0x800D29D4`-`0x800D32B0` is one function - the cutscene's per-frame
display-list builder:

- **Prologue `0x800D29D4`:** saves `$s0`-`$s7`/`$fp`/`$ra` (-4..-0x28); builds `0x800D3544`
  (`lui $v0,0x800D; ori $v0,$v0,0x3544` @ `0x29FC`) and **loads** the persistent pair
  (`lhu $s7,0($v0); lhu $fp,2($v0)` @ `0x2A04/08`); reads episode parameters from the caller's
  struct (`lw 4($a0)`, `lhu 8/0xa/0xc/0xe($a0)`).
- **Body:** walks stream records - repeat counter `$t8` (back-edge `bnez $t8, 0x800D30D8` @
  `0x326C`), each repeat reading record halfwords off the stream base, emitting GPU packets
  (LWC2/MTC2), accumulating `$s7` from the record's count (`addu $s7,$s7,$t8` in the body) and
  `$fp` by 2 per record (`addiu $fp,$fp,2` @ `0x3268`), advancing the output pointer; a
  range-checked record-type dispatch (sign / `< 0x140` bounds on `$t0`-`$t2`, handler `0x800D3308`,
  default `jr $at`) sits at `0x32B4`+.
- **Epilogue `0x800D3274`:** **stores** the pair back (`sh $s7,0($v0); sh $fp,2($v0)`), restores,
  `jr $ra` with `move $v0,$a3` - returns the advanced output pointer.

So `0x800D3544/46` is a **persistent per-episode display-progress accumulator pair** (two
halfwords), read at entry and written at exit of every builder call. An exhaustive `lui`+`ori`
scan finds exactly two references module-wide: the prologue load and the epilogue store. Callers
(`jal` scan - call targets were outside Findings 1-3's data-reference scope): six in-module update
sites call the builder (`0x800BA3EC`, `0x800BA9C4`, `0x800BAC9C`, `0x800BB240`, `0x800C149C`,
`0x800D63E4`); a wrapper (`0x800D2980`, five sites) delegates to sub-builders `0x800D2710`/
`0x800D2828`; the phase handler `0x800D8D78` is reached by `jal` from boot EXE `0x800115AC`,
confirming the phase-6 callback case. No data-pointer table references any of these (direct `jal`
only), and the boot EXE text holds no inline `lui`+`ori` reference to them.

### Verdict: no skip write target on this path; the avenue closes

The builder is **display output**, not pacing - the class the empirical tests already condemned:

- The cluster pump (`qa_pump`) proved display-side beat counters run **parallel** to the
  script-gated critical path; shortening them contributes ~0% to episode duration. `0x800D3544/46`
  is exactly such a counter - it accumulates display units per record, and the beat machine never
  reads it (the phase machine's state is `0x80095DD4`; the pair has no EXE-side reader).
- Writing or pumping the pair would desync the display from the episode's real state without
  touching its duration - the `qa_ffwd_u` desync lesson in a new location.
- The episode's **step index is register-resident**: the builder's stream pointer, the repeat
  counter `$t8`, and the caller's struct walk. No RAM-resident "which step is the episode on" word
  exists on this path - skip-to-end still lacks a write target, as phase 6 concluded.

**Phase 7 verdict: SHELVE, scope narrowed.** The module question is resolved (BATTLE.X), the step
code is characterized (per-frame display-list builder + persistent display accumulators), and the
last open avenue - "deep RE of the script interpreter" - is mapped negative: the interpreter's
RAM-visible state is display-side, and the pacer (the beat/callback machine, phase 6) is
register/table-resident with no writable step index. Every avenue named in this document has now
been tested or characterized: tick pump (desync, `qa_ffwd_u`), all RAM timer shapes (parallel,
`qa_pump*`/`qa_saw`), static injection (none, Findings 1-3 + sweeps), writer trace
(harness-blocked), early-out (inert, `qa_earlyout*`), display accumulation (this section -
output-side, not a pacer). The skip family stays shelved; reviving it would need a mechanism
outside every mapped path, and none is known.

## Closing note (2026-12-13): handler-level decompilation closes the last untraced gap; verdict unchanged

Phase 6 named one item it left open: "the step-index layout and the phase-advance logic inside the
handlers remain register-resident/untraced, so skip-to-end still lacks a write target." That gap is
now closed by direct decompilation of the boot EXE's phase machinery (Ghidra headless,
`work/qa_ffwd_clock/ffwd_phase2.java`; output `ffwd_phase2_out.txt`). Everything corroborates
Phases 6-7; no new lever appears.

- **Dispatcher `0x8001155C`** (the Phase 6 state machine, now with its listing): `lhu` the state word
  `0x80095DD4`, sign-extend, `sltiu v1,5` bounds check (out-of-range branches to `0x15D4`), then `jr`
  through the jump table at `0x80010000` (index `state*4`). Slots resolve to `0x15D4 / 0x159C /
  0x15AC / 0x15BC / 0x15CC`; slot 5 holds `0x74746162` - the ASCII "batt" - unreachable past the
  bounds check. Slot 2 (`0x800115AC`) is the `jal` site Phase 7 traced into BATTLE.X `0x800D8D78`.
- **State writer `FUN_000044A0` (`0x800144A0`)**: a halfword store thunk, `*(u2*)(at+0x5DD4) = v0` -
  the Phase 6 writer, confirmed. The value is caller-supplied; the word is the resettable five-state
  sub-phase, not an episode counter.
- **Handlers** - display/tick/phase-side, none holds an episode step index:
  - `FUN_000040A4` (`0x800140A4`): increments a frame-tick counter; on even ticks fires two
    subroutines. A ticker, not a pacer.
  - `FUN_00012B5C` (`0x80022B5C`): the phase-machine core. Reads the phase state at `gp+0x94`,
    dispatches through a GP-relative jump table, toggles `gp+0x214`, increments a `gp+0x2A8` byte
    counter, and - when the phase state reaches 5 - **writes the state word `0x80095DD4 = 0`**. Phase
    advance resets the sub-phase word; it does not walk a RAM-resident step index.
  - `FUN_00024B44` (`0x80034B44`): a bounded display-packet builder. Counter `0x80071A60` is checked
    `< 0x15` (21) and dispatches through a table; the body fills GPU packet fields (`0x60000000 /
    0x2000000` prefixes). A bounded, resetting build counter - not an episode position.
  - `FUN_0000726C` (`0x8001726C`): sprite/palette record builder. Reads the palette table
    `0x8009CBDC`, emits GPU sprite packets into the `0x80062F24` buffer (advancing `0x24` per
    packet). Purely display-side.
- **Conclusion.** Episode progression lives in the resettable five-value sub-phase word (`0x80095DD4`),
  GP-relative struct fields (`gp+0x94/0x214/0x2A8`) and bounded, resetting display counters - the
  display-side class the cluster-pump refutation (`qa_pump`) condemned and Phase 7 classified. There
  is no RAM-resident episode step index to write, so skip-to-end has no target on this path. This
  fills Phase 6's "handlers untraced" note with decompiled bodies rather than disassembly alone.
  **Verdict unchanged: the skip family stays shelved; reviving it would need a mechanism outside
  every mapped path, and none is known.**

  **Dispatcher pump - ruled out by mechanism, not just by analogy (2026-12-13, direct disassembly of
  `0x80022BF0-0x80022DE0`).** The dispatcher pump (calling `0x8003D828` / state machine `0x8001155C`
  K times per frame) was the last lever ruled out only by analogy - "the same script/callback desync
  class that killed the battle-tick pump (`qa_ffwd_u`)." The phase core's advance logic pins exactly
  what it would advance: with `gp = 0x80095D40` (gp+0x94 lands exactly on the state word
  `0x80095DD4`), `gp+0x214` flips by `xori $v0,$v0,1` - a 0/1 switch - and the buffer pointer is
  recomputed `gp+0x160 = 0x8006974C + beat*80`, a two-buffer display ping-pong; the state word
  `gp+0x94` is driven to 5 on the beat-complete path and zeroed by the `==5` cleanup (`0x80022FE0`),
  a five-value sub-phase cycle; `gp+0x2A8` increments as a wrapping byte. Every dispatcher-written
  field is display-side / sub-phase - none is the episode's beat position (register-resident per
  Phase 7). The pump spins display machinery without moving the script-gated critical path. Dead by
  mechanism. Verdict stands.

**ffwd_amp (edit 6) - the dispatcher-amplifier hook: pulled from the build (2026-12-13).** The last
revival attempt (uncommitted WIP, `tools/ffwd_amp.py`) hooked the beat dispatcher's entry
(`0x8003D828`) with an L1+R1 chord-read amplifier cave: while both shoulders are held during a
cutscene the dispatcher body runs `AMPLIFY=4` times per tick, to advance the cutscene clock word
`0x80051568` faster. Dead on two independent grounds:

- **Empirical:** QA (`qa_ffwd_amp` HELD/ctrl/partial arms, `d3_junon` state, the `qa_ffwd_clock`
  four-circle recipe) showed no acceleration - in all three arms the limit episode never triggered
  (menu frozen at `0001`), including the inert ctrl arm where the chord is never held, while the
  hook-less `qa_ffwd_clock` control does trigger it. The stall's root cause was not fully chased -
  it is moot, because of the next point.
- **Mechanism:** it amplifies exactly the dispatcher the ruling above condemns - pumping it advances
  display-side / sub-phase fields, not the episode's register-resident beat position. Even a
  cleanly-triggered episode would not have shortened.

Pull: `tools/sac_atb.py` and `tools/verify_final.py` reverted to the v1.6.2 shipped state (no edit
6 - the build applies no amplifier). The module, its unit tests (`tools/tests/test_ffwd_amp.py`,
10 passing in isolation), the QA probes and the routes stay committed as a record, per the
`ffwd_port.py` shelved-lever convention ('stay committed for future work'); `check_release.py`'s
Windows glob normalization is kept (unrelated).
Suite green after the pull (112 tools tests). **v1.6.2 (limits/counters pause the battle clock)
remains the shipped answer.**

## Script-VM decode (2026-12-13): the step player is live; its cursor is RAM-resident

A re-decode of the boot-EXE script-step player (`0x800BCB1C`) - the layer the dead-ends list above
does not cover - confirms it is reachable code and surfaces a RAM-resident write target the
"register-resident step index" verdict does not reach (that verdict was about the beat machine).

**It is live, with a caller.** `0x800BC870` does `jal 0x800BCB1C` from a driver (`0x800BC81C`) that
gates on `[0x801590DC]` and loops **idx 0-2**, calling the VM once per slot. So the interpreter runs
**three script slots**. The `0x1F80` control block is referenced ~20x statically (`lui $*, 0x1f80`
at `0x800BCB2C` and through the handlers), and a `sawbp2` breakpoint caught the VM's exit region
(`0x800BE7EC`) executing at runtime with `s5/s6/s7 = 0x1F800004/8/C` live in registers - so this
code really runs during an episode, using that block.

**Control block `0x1F800020`, not `0x8001F820`.** The prologue (`0x800BCB2C-30`) sets
`$s2 = 0x1F800020`; `[0x1F800020]` is the episode-active flag, `[0x1F800024]` the script-blob base
pointer (loaded from a pointer table). The earlier "blob base reads `0x1443006f` (invalid)" was
reading the wrong address (`0x8001F820`), which is why it looked invalid.

**The cursor is RAM-resident.** Per step the VM reads a u16 script cursor from a table at
`0x8015184C` (indexed per slot), increments it, fetches the opcode at `[cursor + blob_base]`,
range-checks `0xD5-0xFF`, and dispatches through the jump table at `0x800A0674`. Out-of-range falls
to the episode-exit path that clears the active flag.

**Why this matters for the lever.** Phase 7 closed skip-to-end because "the episode step index is
register-resident with no RAM write target" - but that was the **beat/display machine**
(`0x8003D828` / `0x8001155C`). This is a **different** system, the script interpreter, and its
position **is** RAM-resident. Two levers follow from the same decode:
- *Skip*: advance/jump the cursor (e.g. on a held chord) toward the slot's end marker.
- *Accelerate*: compress the script blob's own beat durations - the script-DATA avenue the Next
  step below already names, reached here through the blob-base pointer.

**Caveats - not yet a proven lever.** (1) Unverified whether this VM paces the *limit-break/summon*
animation specifically; the `sawbp2` hit was frame 57, before the limit menu is reached, so it may
serve another cutscene class. (2) The `0x1F800000` block is not main RAM; the runtime hit shows it
in use, but its mapping is unconfirmed. (3) Cursor-skipping script steps risks leaving
battle/display state inconsistent - the same hazard that shelved the key-skip family. Treat as a
candidate requiring the legitimate-episode QA (`qa_limitrun3-5`) before any build claim.

## Script-blob decode (2026-12-14): the beat durations are data-driven

The "Script-VM decode" section above named the lever - "compress the script blob's own beat
durations" - and the Next step asked to decode the blob format. This is that decode. Result: the
durations are **data-driven single bytes in the script blob**, not compiled. The mechanism is real;
the wall-clock payoff is not yet measured (see the close).

### The pacing loop: op f5 loads, op f4 paces

Two handlers in the script VM (`0x800BCB1C`, dispatch table `0x800A0674`) form the wait loop:

- **op `f5` -> `0x800BD248` (duration loader).** Reads the script cursor (`0x8015184C` + slot),
  increments it, loads the byte at `[blob_base + cursor]` into the **wait counter**
  (`0x8015184E` + slot), returns. One data byte = one hold length.
- **op `f4` -> `0x800BD29C` (wait decrementer).** While the wait counter is nonzero it decrements
  it, *undoes* the cursor increment (stalls on the current step), and yields; at zero it falls
  through to the advance path. The script cursor moves only when the wait reaches zero.

A cutscene step is therefore `[f5][NN][f4 ...]`: `f5` loads the hold, `f4` burns it one frame at a
time. **The episode's pacing is a countdown of blob-resident bytes.**

### The blob is a coherent script of wait pairs

Dumping the blob region (`0x801a0010-0x801a15a4`, 64 entries off the `0x801A0000` pointer table)
from the mid-episode RAM dumps shows every blob is a run of `f5 NN f4` pairs interleaved with
operand opcodes (`e4`/`e5`/`f6`/`ff`/`d4`/`d8` + 4-byte operands). Blob[0] (`0x801a0010`), partial:

```
... f9 | f5 0a f4 | e4 00 78 05 | d1 fb 1c | f5 1c f4 | e5 00 5a 08 | c8 fb a0 | f6 26 | f5 26 f4 | ff ...
```

i.e. `f5 0a f4` (hold 10), `f5 1c f4` (hold 28), `f5 26 f4` (hold 38). The `NN` byte is the hold
length; across the 64 blobs the values are small single bytes (a few to a few dozen frames),
consistent with per-beat holds. **This is the cutscene's beat schedule, in the clear.**

### The cursor walks the blob during the limit episode

In the `qa_ffwd_script` mine/ run (the four-circle recipe - a *legitimate* limit trigger) the slot-0
cursor (`0x8015184C`) climbs through the episode window: `0x0c` @F3600 -> `0x18` @F3800 -> `0x51`
@F4000 -> `0x5d` @F4200-4400 (hold), then resets as the episode ends (~F4600, matching the known
resume-at-4862). The wait counter (`0x8015184E`) varies in step (`0x04`, `0x0f`, `0x1d`, `0x45`,
`0x13`). So the VM is live and walking a script blob through the limit episode - strong evidence it
paces the limit-break animation. Caveat: the `sawbp2` VM hit was frame 57 (pre-limit), so the VM also
serves other cutscene classes; the slot/type binding to the limit specifically is not yet isolated.

### Correction: `qa_saw` tested the wrong timer

The "RAM CLOSURE" verdict (`qa_saw`, 2026-12-12) pumped the sawtooth beat-duration timer
(`0x800F7F04`) and concluded "the cutscene timeline has no RAM injection point in any direction."
But `0x800F7F04` is the **beat/display machine's** timer (the dispatcher/phase system Phase 7
closed) - it runs parallel to the script-gated path, which is why pumping it did nothing. The script
VM's wait counter (`0x8015184E`) is a **different** timer, on the critical path (it gates the
cursor), and was **never pump-tested**. The "no RAM injection point" verdict does not cover it.

### What this opens (and what it does not yet prove)

The durations are patchable data. Two levers follow:
- **Patch the blob** (disc or RAM): rewrite each `NN` duration byte smaller -> shorter holds ->
  faster episode. Edits the cutscene's own schedule; never touches the battle clock.
- **Pump the wait counter** (`0x8015184E` + slot) to 0 while a chord is held -> `f4` advances
  immediately -> the script runs at max step rate.

Not yet proven: (1) whether patching/pumping shortens the *episode wall-clock* - the visual
display-rebuild path (section 4) may be an independent bottleneck; (2) the blob's disc source
(patchable container asset vs RAM-built); (3) the slot/type that binds this VM to the limit break
specifically. These are the next bounded steps. The mechanism is real; the payoff is not yet
measured, so the "no safe lever" verdict stands until a QA run shows the episode shortens cleanly.

## Next step (fresh start, 2026-12-13)

**State at restart.** The deep-RE push is closed. Verdict: **no safe mechanism exists** for
on-demand ffwd skip/acceleration; every mapped path is tested or characterized negative, and the
skip family stays shelved (v1.6.2 ships without it). A fresh start should not re-walk the dead ends
below - each is closed with hardware or static evidence.

**Dead ends (closed - do not re-investigate):**
- battle-tick pump desyncs the battle (section 1 / `qa_ffwd_u`);
- every RAM timer shape runs parallel to the script-gated critical path - episode-locked ramps
  (`0x800F1998`, `0x80062D18`), the cluster beats, the sawtooth beat-duration timer
  (`0x800F7F04`) (`qa_pump*`, `qa_saw`);
- no static injection point: the display/sprite writer is runtime-computed - zero built immediates,
  zero static pointers, all-module reference sweep negative (Findings 1-3 + container/deep sweeps);
- the writer trace is harness-blocked (`--debugger` freezes the cutscene pre-episode; the JIT
  cannot hardware-watchpoint);
- the early-out / delay-helper is inert on hardware (`qa_earlyout*`);
- the display accumulators, the phase machine and the handlers are display-side; the episode step
  index is register-resident with no RAM write target, so skip-to-end has nothing to write
  (Phase 7 + closing note);
- the dispatcher pump and the ffwd_amp amplifier advance display machinery only, not the
  script-gated critical path (ruled out by mechanism; ffwd_amp pulled).

**The one genuinely untraced layer: the cutscene script DATA.** Every avenue above attacked the
*runtime* - the interpreter's code and its RAM-resident state. The script *data* itself, the
limit-break episode's beat schedule (the durations, holds and beat sequence the interpreter reads),
has never been located or decoded. The verdict names the hold as living in "the cutscene script's
register/stack-resident internal timing" - i.e., the interpreter computes it *from* the script. If
that script is a data blob in the disc containers (`.DAT`/`.LZS`/`.BIN`) rather than compiled into a
module, patching its durations is a mechanism outside every closed runtime path: it edits the
cutscene's own schedule without touching the battle clock, so it cannot desync the battle the way
the tick pump did.

**Concrete first action for the fresh pass - UPDATED 2026-12-14.** The script-data format is now
decoded and **data-driven** (see "Script-blob decode" above): each beat hold is a single `NN` byte
in an `f5 NN f4` wait pair the VM reads from the blob, and the VM's wait counter (`0x8015184E`) is
an untested RAM injection point. The remaining action is the *Data-driven* branch: locate the
blob's disc source (patchable container asset vs RAM-built), prototype a compressed schedule or a
wait-counter pump, rebuild, and QA against a legitimate limit-break episode. Two outcomes:
- *Data-driven* (durations live in the blob): prototype a compressed schedule, rebuild, and QA
  against a legitimate limit-break episode (the user's endgame save + the four-circle recipe,
  `qa_limitrun3-5`) - the episode must still trigger, complete, and hand back to battle cleanly.
- *Compiled / not a blob*: this avenue closes too; the feature stays shelved for good.

**Honest risk.** The script format is unknown and the timing may be compiled rather than data. This
is exploratory with uncertain payoff; the "no safe lever" verdict stands until the script data is
examined. Budget it as a bounded probe (locate + decode), not a committed build.

## Wait-counter pump test (2026-12-14, `qa_waitpump`): the script VM races, the display does not - the script-data avenue closes

The "Script-blob decode" section left two unproven levers: patch the blob's `NN` duration bytes, or
pump the wait counter (`0x8015184E`) to 0. `probe_waitpump` tested the pump branch directly - the
extreme case of duration compression (every hold -> 0) - against a legitimate limit episode (the
four-circle recipe on d3_junon; control vs. pump, identical state/route/disc, `route_ffwd_clock`).

**The pump works on the script VM and nowhere else.** With `PUMP=1` the wait counter is pinned at 0
for the whole episode (`pumped=1501` frames) and the slot-0 cursor (`0x8015184C`) races from 0x0c to
its end marker 0x5e in ~50 frames (F3580->F3630) versus ~900 frames in the control (F3580->F4490) -
an ~18x script acceleration. The mechanism is exactly as decoded: `f4` sees 0 and advances the
cursor immediately.

**But the episode wall-clock does not move, and the animation is byte-identical.** The actor=3
episode window is F3580->F4510 in both runs (~930 frames). Episode screenshots every 30 frames
(`ep_f3570`..`ep_f4560`, both dirs) are **byte-identical between control and pump for 33 of 34
frames** (md5; only the post-episode frame differs, by idle-animation phase). At every frame number
the two runs render the same pixels: the display plays the same beats at the same frames regardless
of where the script cursor is.

**Interpretation: the script VM is not the wall-clock pacer.** Racing the cursor to the end (F3630)
leaves the episode running until F4510 - the script arrives early and sits at its end marker while
the display keeps playing. The display-rebuild path (section 4) is an independent, frame-locked
bottleneck, and the beat/display machine that drives it (Phase 7: register-resident step index;
`qa_saw`: the sawtooth timer runs parallel) is what paces the episode. The script VM's wait counter
is real and pumpable, but it sits on a parallel setup path, not the critical path.

**Consequence: the script-data avenue closes.** holds=0 (the pump) is the extreme of duration
compression, so patching the blob's `NN` bytes smaller cannot help either - the milder case of a
maneuver already shown ineffective. The "one genuinely untraced layer" (the cutscene script DATA) is
now traced and characterized: it paces the script VM, not the episode wall-clock. Combined with the
dead-ends list (battle-tick pump desyncs; every RAM timer runs parallel; the display writer is
runtime-computed with zero static injection points; the writer trace is harness-blocked; the
beat-machine step index is register-resident), **no safe RAM-resident lever exists.** The feature's
only remaining path is a code hook into the beat/display machine or the display-rebuild writer to
advance its frame state faster - deep, open-ended Ghidra RE (the writer is runtime-computed, so no
static xref reaches it; the hardware trace is harness-blocked) with residual desync risk. Verdict
stands: shelve.

## Accumulator pair pump test (2026-12-14, `qa_ffwd_acc`): the display builder's counter paces nothing and renders nothing - the last RAM lever dies empirically

Phase 7 characterized `0x800D3544/46` as the display builder's persistent per-episode accumulator
pair (read at entry / written at exit of every `0x800D29D4` call). An exhaustive `lui`+`ori` scan
found exactly two references module-wide (prologue load + epilogue store) and no boot-EXE-side
reader, so the static verdict was "output-side counter: pumping desyncs the display without touching
the episode duration." That verdict was reasoned from the scan. `qa_ffwd_acc` tests it on hardware -
the last RAM-resident injection point the findings had characterized but never pump-tested.

**Setup.** `tools/qa/probe_ffwd_acc.lua`; four-circle recipe on d3_junon (r07 Disc 3,
`route_ffwd_clock`), fresh control + pump pair (identical state/route/disc, both runs exit 0). The
control reproduced the recorded baseline exactly: cutscene F3576, climax F4535, resume F4864 (EPEND).
Measured the pair's natural climb inside the episode: `s7` ~1500/frame, `fp` ~630/frame (the
builder's own per-frame accumulation). The pump arm adds a rate-matched increment per frame in the
episode window (`+1500` to `s7`, `+630` to `fp` - doubling the builder's climb), stopping at episode
end so the resumed battle stays clean.

**Result: the pump lands, and nothing consumes it.**
- *Timing unchanged.* EPEND F4864 in both runs; every MENU/PAUSE transition identical
  frame-for-frame. Doubling the accumulator's climb rate moves the episode window zero frames.
- *Display unchanged.* All 44 episode screenshots (`ep_f3570`..`ep_f4860`, every 30 frames) are
  byte-identical between control and pump (md5) - and they show real cutscene content (the limit
  energy-sphere over the battle HUD), so the comparison is not vacuous.
- *The pair diverged.* In the window the pump arm's `s7` climbs ~2600/frame vs the control's ~1500,
  and matched-frame values differ - the write lands and the builder reads it back (the carry is
  real). Post-episode the pair freezes at the pump's last value (`00bb8/004ec`) vs the control's
  game-zeroed `00000/00000`: the pair is per-episode, reset at the episode boundary.

**Interpretation.** The accumulator is the display builder's record tally: the builder loads it,
accumulates and stores it every frame, but neither the episode's pacing nor its rendered output ever
consumes the value. It is a dead-end counter - not even "display-side" in the sense of driving
pixels. This corroborates Phase 7's reasoned verdict ("display-side state the beat machine never
reads") with hardware evidence and closes the last untested RAM lever.

**Consequence.** Together with `qa_waitpump` (the script VM races but does not pace), `qa_saw`
(parallel sawtooth), `qa_pump*` (parallel ramps), `qa_ffwd_u` (tick pump desyncs) and the
zero-static-injection-point sweep, **every RAM-resident lever is now empirically dead on hardware.**
The verdict stands, with one more closure: shelve. The only remaining path is unchanged - a code
hook into the beat/display machine's frame-advance code (register-resident step index,
runtime-computed writer, harness-blocked trace), which is deep, open-ended Ghidra RE with residual
desync risk.

## Display-emitter map (2026-12-14): the five unmapped builder call sites - stateless per-frame emitters

The handoff left five `jal 0x800D29D4` call sites in BATTLE.X uncharacterized (`0x800BA3EC`,
`0x800BA9C4`, `0x800BAC9C`, `0x800BB240`, `0x800C149C`) and named "the BATTLE.X display builder
(`0x800D29D4`) and its callers" as the last untraced surface. This session mapped all five plus the
caller chain above them, statically: function boundaries by backward `jr $ra` scan, callers by
whole-module `jal` xref + word-reference scan, then per-function disassembly (capstone, LE). No
emulator run - the question was structural.

**The map.**

- `0x800BA360` - generic record emitter (builder call `0x800BA3EC`; `a0` = sprite/object index).
  Loads the record-pointer pair `0x801590E8/E4` (index -> pointer; a negative index flips to the
  alternate base), writes a six-field descriptor into scratchpad `0x1F800320` (+0 pointer, +4 flags
  = sign<<3 | 0x180, +8 = 0, +0xA = `[0x800F5B74]`, +0xC = 0x20, +0xE = 0), calls the builder with
  `a1 = [0x801517C0] + 0x70`, `a2 = 0xC`, `a3 = [0x80163C74]`, and stores the return back into
  `[0x80163C74]` - the display-list chain head.
- `0x800B9568` - sprite-record TYPE dispatcher, called every frame from the top of the mode
  dispatcher `0x800B8438` (site `0x800B8440`). Dereferences the current record-pointer pair, reads
  its type byte, jump-table dispatches (table `0x800A065C`, 6 cases) into ~48 emitter sites
  (`0x800B965C`-`0x800BA220`), each passing an object index (1, 5, 6, 7, 0xB, ...) to `0x800BA360`.
- `0x800BA40C` / `0x800BA4C8` - the two party-member walk loops, both called from the party-HUD
  gate `0x800B83C4`. `0x800BA40C`: members 0-2, state stride `0xB9C` over `0x80151909`; flag bit 1
  skips the member, calls `0x800C1908(idx)` + `0x800BA598(idx)`, flag bit 7 adds the second layer
  `0x800BB2A8` + `0x800BB030`. `0x800BA4C8`: members `4 .. [0x800F7E04]+4`, same stride from
  offset `0x2E70`; renders only members with bit 7 set and bit 1 clear.
- `0x800B83C4` - per-frame party-HUD gate: `lhu [0x8015120C + i*0x74] & 1` for i = 0..2; any bit
  set -> (`0x800BA4C8`, `0x800BA40C`) then exit, else (`0x800BA40C`, `0x800BA4C8`).
- `0x800B8438` - display-mode dispatcher: reads `[0x801635FC]` (decrement when nonzero) and the
  mode word `[0x80163C7C]` (0-6); absolute-address jump table `0x800A0614`: modes 0/1/6 ->
  `0x800B84F8`, mode 2 -> `0x800B8498`, modes 3/4/5 -> `0x800B84B8` (contains the party-HUD gate).
  Called from `0x800B80B0` in `0x800B7FDC`, the display driver, which 17 sites across three scene
  functions call (`0x800B30E4`, `0x800B33A4`, `0x800B6D6C`); `0x800B6D6C` is reached from the
  battle-main-loop region (`0x800A3404`, `0x800A4B0C`), the other two have no static BATTLE.X
  callers.
- `0x800BA598` - per-member renderer (builder calls `0x800BA9C4`, `0x800BAC9C`): member index ->
  `a2 = 116*idx`; gate `lhu [0x8015120C + 116*idx] & 0x20`, position/scale halves at
  `0x80151238/3A/3C` multiplied against the `0x801518EA` array, scratchpad blocks `0x1F800320`/
  `0x1F800220`, and a call to the texture/palette setup `0x800C14C0` at `0x800BA7AC`.
- `0x800BB030` - per-member second layer (builder call `0x800BB240`, gated by `[0x80151909+idx] &
  4`): reads `0x8015190C/D/E`, `0x80151A24`, `0x8010A714 + 64*idx`.
- `0x800C14C0` -> `0x800C1394` (builder call `0x800C149C`) - per-member texture/palette setup:
  flag bit 4, palette words `0x801636C4 + 16*idx`, bytes `0x801636BA/BB`, calls `0x800C2150`/
  `0x800C2000`.

**Verdict: all five call sites are stateless per-frame display emitters.** Every one reads current
battle/member/sprite state and writes display records into the list at `[0x801517C0]+0x70`
(chained through `[0x80163C74]`); none holds an episode step, beat position, or frame counter. The
"caller struct walk" of the handoff §2.1 is now precisely identified: it is the party-member
iteration (stride-`0x74` display structs at `0x8015120C`, stride-`0xB9C` state structs at
`0x80151909`) - member-by-member, not beat-by-beat.

This corroborates dead-end #11 (the accumulator tally), the handler decompilation and the script-VM
decode from a fourth angle, and completes the BATTLE.X half of the §7 hook target: there is no
frame-advance site on the display side to hook. The remaining unknown is unchanged and unchanged
in kind - the boot-EXE phase machine's register-resident beat position.

## Beat machine decode (2026-12-14, static): the frame index is a RAM word - the "register-resident" premise is false

The closing line above is wrong, and the error is the one that kept §7 shut. A word-level xref
sweep (EXE text + BATTLE.X, `lui`-tracked absolute form plus gp-relative, immune to data regions)
over the gp struct (`gp = 0x80095D40`) plus disassembly of the core, both sub-handlers, the inner
dispatch table and the episode-end tail decodes the whole phase machine. Its beat position is not
register-resident: it is `gp+0x168` = `0x80095EA8`, a signed 16-bit RAM word the machine reads and
writes every tick and emits into the display record every frame. Dead-end #14's enumeration
("every dispatcher-written field is display-side: `gp+0x214` toggle, `gp+0x160` bufptr, `gp+0x94`
state, `gp+0x2A8` tick byte") missed it because the beat word's writers are the sub-handlers and
the episode-start path, not the dispatcher or core itself - and no pump test ever touched it
(`qa_pump*`, `qa_saw`, `qa_ffwd_acc`, `qa_waitpump` all hit other words).

**Machine map.** Callback `0x8001155C` reads the state word `gp+0x94` (`0x80011560`), bounds-checks
`< 5`, and dispatches through the table at `0x80010000`: 0 -> tail `0x800115D4`, 1 -> `0x8001146C`,
2 -> BATTLE.X `0x800D8D78`, 3 -> ticker `0x800140A4`, 4 -> core `0x80022B5C`. The core gates on
`0x80043DD8` (busy/inactive -> early return), copies display records per tick by the `gp+0x214`
toggle (stride-20 table `0x800775C`, stride-92 `0x80076A4`), then dispatches on state through the
inner table at `0x8001032C`: `[0] = 0x80022CD4` (SUB_21F58), `[1] = 0x80022CE4` (SUB_21F58 then
SUB_212A8), `[2] = [3] = 0x80022CEC` (SUB_212A8), `[4] = 0x80022CFC` (case C). Case C emits
`gp+0x168` as bytes into the record struct at `0x80076904 + idx*16` (+4/+5/+6, +0xC = 0x180) and
sets state = 5. The tail (`0x800115D4` -> `0x80011704`, and the core tail `0x80022DE0`) is the
episode-end cleanup: zeroes three 5-slot spans of the `0x80076904` region, re-inits the budget
`gp+0x164 = 0x64`, toggle = 0, state = 0.

**The beat loop (SUB_212A8, `0x800212A8`, states 2/3).** Every tick: `beat += delta` where delta is
`gp+0x2D4` (`0x80021350-60`). State-2 path (`0x800212AC-FC`): when `(0x80062D7E & 0x820)`,
`beat == 0` and byte `0x800697F7 == 5` all hold, state := 3 and the delta flips sign (`-6` -> `+6`,
`0x8002133C-4C`), plus a word move `0x8009D7E0` accumulated into `0x8009D260`. `beat <= 0` with
state != 3 re-arms: state = 2, beat = 0, flag `gp+0x170` cleared (`0x80021380-94`). `beat > 0` or
state == 3 takes the display path (`0x80021580`), which emits the beat word's bytes into the record
at `0x800696FC + idx*16` every frame (`0x800215B4-C4`, `0x800215DC-FC`) - the beat word is on the
visible path. State 3 with `beat >= 256` sets beat = 255 and state = 4 (`0x80021650-6C`), i.e. the
state-3 count-up from 0 to 256 at +6/tick (~43 ticks) is one beat's pace; case C then finishes it.
SUB_21F58 (`0x80021F58`, states 0/1) reads `gp+0x96` and divides the budget `gp+0x164` by 3 (the
`0x66666667` magic). The episode-start path (`0x80022A00` region, gated on `0x80062D7C`) sets flag
= 1, delta = -6, state = 1, beat = 0xFF and flips `gp+0x2B0`.

**Word map (all RAM, all EXE-phase-machine-owned unless noted).**

| word | RAM | writers | readers |
|---|---|---|---|
| state | `gp+0x94` = `0x80095DD4` | `0x80021344`(3), `0x80021384`(2), `0x8002166C`(4), `0x80022A34`(1), `0x80022DBC`(5), `0x80022EBC`(0), zero-sites `0x80011750/0x8001385C/0x800138BC/0x80013B34/0x80013DEC/0x80014124/0x80022C34`, thunk `0x800144A0`, BATTLE.X `0x800B3828` | callback `0x80011560`, core, sub-handlers, BATTLE.X `0x800B3194` |
| beat | `gp+0x168` = `0x80095EA8` | `0x80021360` (+= delta), `0x80021388` (=0), `0x80021664` (=255), `0x80022A40` (=0xFF) | SUB_212A8, case C `0x80022D30`, display path `0x800215B4/DC/F0` |
| delta | `gp+0x2D4` = `0x80096014` | `0x8002134C` (sign flip), `0x80022A2C` (=-6) | `0x80021354` |
| budget | `gp+0x164` = `0x80095F24` | init `0x80022EA8` (=0x64), `+= gp+0x2B0` at `0x80022A5C`, also `0x80022A80/0x80022AE8/0x80024980/0x800249B4/0x80024B48` | SUB_21F58 `0x80021FA4` and others |
| flag | `gp+0x170` = `0x80095EB0` | `0x80021394` (clear), `0x80022A24` (=1) | `0x80021380` |
| tick | `gp+0x2A8` = `0x80095FE8` | core +1/tick `0x80022DC0-CC` | `0x8002155C` (bit 2) |
| trigger byte | `0x800697F7` | `0x800214D8`, `0x80022FBC` | `0x800212F4` |
| gate words | `0x80062D7E` / `0x80062D7C` | EXE `0x8001CC0C/0x8001CC1C/0x8001CC5C/0x8001CD64` | SUB_212A8/SUB_21F58 + ~40 BATTLE.X sites |

**Consequence.** The per-beat pace is a RAM-resident threshold counter on the visible path, not a
register-resident position: collapsing the state-3 count-up (force beat = 255 while state == 3) or
arriving at the 2->3 trigger early (force beat = 0 while state == 2) should shorten the episode
window if the phase machine paces it. `tools/qa/probe_beatforce.lua` (`qa_beat_ctrl` / `qa_beat_f1`
/ `qa_beat_f3`, FORCE = 0/1/3) tests exactly that on the d3_junon four-circle recipe; the verdict
is appended below the run results.

## qa_beat verdict (2026-12-14): the beat machine is dormant in the tested episode; the pacer is BATTLE.X-side

`tools/qa/probe_beatforce.lua` ran three arms on the d3_junon four-circle recipe (control FORCE=0;
FORCE=1 writes beat=255 while state==3; FORCE=3 writes beat=0 while state==2; 7000 frames each,
episode shots every 40 frames from F3560). All three arms ended the episode at EPEND 4864 and all
44 episode screenshots are byte-identical across arms (per-frame md5 diff = 0; the harness is
deterministic here). The force words landed as designed - the f1 arm's ST lines show beat=255
inside state 3, the f3 arm's show the state-2 write - so this is a true negative, not a probe
failure.

The trajectory explains why. The state word dwells in state 2 from F2457 to F4796 - the whole
episode window - and `delta` (gp+0x2D4 = `0x80096014`) reads 0 in every sample: the episode-start
path that arms `delta = -6` (the `0x80022A00` region, gated on `0x80062D7C`) never runs in this
recipe, so the beat loop (SUB_212A8's `beat += delta`) has nothing to accumulate and the beat word
sits at 0 the whole time. The state-3 dwell (F2238->F2394, 156 frames) ends on the same frame in
control and in f1 despite beat=255: the state-3 exit is not beat-gated here either (the f1 force
wrote 255, one below the >=256 collapse threshold - moot, since the control's natural exit already
ignores beat). The beat machine is real and fully mapped, but it paces a different episode family -
the one whose start path runs - not this one.

Where the pace actually lives, from the BATTLE.X disassembly (`work/ffwd_re_battle_pacer.txt`):

- Episode START is a BATTLE.X function at `0x800B37EC`: stores byte 4 to `0x80162094`, calls
  `0x800D8A78` (a0=4), `0x800E15D8`, `0x800D9E0C` (-1,-1,0), then `sh 2, 0x80095DD4` - state 2 is
  entered from BATTLE.X, not from the EXE phase machine.
- The state-2 handler (callback table[2]) `0x800D8D78` gates on `([0x800F1990] == [0x800F8368])`.
  The equal path `0x800D8E58` toggles `[0x800F1994] ^= 1` every frame (a blink) plus display calls.
  The unequal path (the episode) does per-frame display work on the member struct `[0x801517C0]`
  (EXE helpers `0x800444AC`/`0x800443B0`/`0x80043F6C`/`0x8004433C`; the member bytes +0x19/+0x1A/
  +0x1B are passed to `0x80043F6C`) plus local `0x800D8B60`, which writes mask words to
  `0x800FF098`/`0x8010318C` selected by `[0x800F8368]`.
- The state=4 write at F4796 (episode end) has no identified writer among the known forms: not EXE
  `0x8002166C` (gated on state==3; state was 2), not the thunk `0x800144A0` (raw word scan finds no
  `jal` caller and no data pointer to it in the EXE text or BATTLE.X), not `0x800B3828` (writes 2).
  What remains is a pointer-resident store (`sh $rX, 0x94($reg)` through a RAM-loaded pointer),
  statically indistinguishable; the in-emulator writer trace is harness-blocked on this recipe
  (§5 / handoff #9: `--debugger` freezes ~f2200 on d3_junon).

Verdict: the beat-word lever is dead in this recipe - dormant counter, BATTLE.X-side pacing. The
"register-resident beat position" premise is now corrected twice over: the word is a RAM word (the
section above), and in this episode family it is dormant. Ranked next candidates, all on the
BATTLE.X side: (a) identify the episode-end state-4 writer by hardware watchpoint on `0x80095DD4`
under `--debugger` on the Disc 1 opening-battle recipe, which §5 says traces fine (the d3_junon
freeze is Junon-specific); (b) pump-test the member-struct animation bytes `[0x801517C0]`
+0x19/+0x1A/+0x1B the state-2 handler feeds to `0x80043F6C` - no prior pump touched them; (c) the
gate handshake words `0x800F1990`/`0x800F8368`.

Pre-flight kill of candidate (b), same session: `0x80043F6C` packs the three member bytes into one
word (`(a3&0xff)<<16 | (a2&0xff)<<8 | (a1&0xff)`, disasm `0x80043FBC-0x80043FD8`) and hands it to a
virtual call (`jalr` through `[vtable+8]` of the object at `[0x80062BF8]`) - a color/palette
setter, not a counter. Pumping the bytes recolors the member; it cannot pace the episode. The
candidate list loses (b) before any emulator run.

Pre-flight of candidate (c), same session: the gate pair is a **mirror**, not two independent
counters. An aligned-word xref (lui-imm + signed-offset form, base-agnostic, both modules) finds
exactly one reader of `0x800F1990` outside the state-2 handler - the sync routine
`0x800D90B0-0x800D90E8`, which compares it against `0x800F8368` and on mismatch stores
`0x800F1990 := [0x800F8368]` (`sw` at `0x800D90E0`). `0x800F8368` itself has no direct-form
writer in the boot exe or BATTLE.X under the same scan: the true gate lives behind a pointer or
in a module not decoded here - the same wall as candidate (a). The sync routine's EXE helpers
(`0x8001CB48`, `0x8001C980`) touch the `0x80062D78-99` gate family and the config word
`0x8009D7BE`, not `0x800F8368`. Pumping the mirror is futile against the sync; there is no
located word to pump for the source. Candidates (b) and (c) are dead pre-flight; the ranked path
reduces to (a): a watchpoint on `0x80095DD4` in a `--debugger`-tolerant recipe.

## qa_watch_d1 (2026-12-14): the watchpoint runs - the Disc-1 recipe tolerates --debugger; the opening battle has no episode

`work/qa_watch_d1`: `watch.lua` on `0x80095DD4-5`, Disc 1 opening-battle route, `--debugger`
(interpreter). The recipe tolerates it: final frame 24978, exit 0, no freeze - the ~f2200 Junon
freeze (§5 #9) is recipe-specific, so the §7 watchpoint step is executable here. Distinct writers
of the state word, in frame order:

| frame | pc | size | identity |
|---|---|---|---|
| f102 | `BFC02B7C` | 1 | BIOS init byte |
| f253 | `BFC0D864` | 4 | BIOS, kseg1 alias `A0095DD4` |
| f420 | `0x800110D0` | 4 | boot BSS clear (`sw $zero` sweep `0x80062E0C-0x8009FE94`) |
| f420 | `0x80011750` | 2 | zero site |
| f17806 | `0x80014124` | 2 | zero site |
| f17808 | `0x800144A0` | 2 | non-zero thunk |
| f17964 | `0x80013DEC` | 2 | zero site |
| f17995 | `0x800B3828` | 2 | BATTLE.X battle start, state 2 |

No write after f17995 to route end: the opening battle contains **no cutscene episode** - there is
no state=4 episode-end writer to catch in this recipe, and the episode machine is
battle-cutscene-only (the opening field scenes never touch the word). `watch.lua` logs each PC
once, so a state=4 write from an already-seen PC would be hidden - but no write at all followed
f17995, so nothing was hidden.

The forced-limit recipe (`work/qa_limitforce`) cannot supply an episode either: its sacbase
control established the missing cinematic is a vanilla artifact - SAC v1.0.5 with the same forced
bytes shows the LIMIT row and submenu, but confirming Braver leaves an orphaned window and no
sequence; the executor reads something beyond the forced party-struct bytes. So the watchpoint is
armed but recipe-less: an episode needs a legitimate limit (earned level + filled bar) - a user
save state at a legit point, or progression to a battle where one exists. That is the named
blocker; the feature stays open per the user ruling.

## Session 2 (2026-12-14, continued): second gp struct, three lever deaths, and the writer census

**New probes (no debugger):** `tools/qa/probe_ep_nb.lua` (neighbors of the state word),
`tools/qa/probe_ep_sample.lua` (cadence), `tools/qa/probe_gp_win.lua` (gp-window change-only
sampler), `tools/qa/probe_ep_skip.lua` (early-termination lever), `tools/qa/probe_ep_ptr.lua`
(pointer provenance by RAM diff). Route: d3_junon four-circle recipe; episode playback
f2457 (state 0->2), episode end f3876 (2->4), cleanup f3944 (->0).

**Second gp-relative struct (boot-EXE gp `0x80062D44`, set at `0x80011140-44`).** The phase-machine
decode above runs at gp `0x80095D40`; the window sampler shows a second live struct at the boot-EXE
gp base, active during episode playback:
- `+0xCC..+0xD8` (`0x80062E10..E18`): 8-slot beat-event ring; index `gp+0xD4` incremented mod 8 by
  push `0x80014B54` (`lw/addiu 1/andi 7/sw`), table base `0x80062E10` via `0x80014B70-7C`; reset
  `0x80014C64` (`sw $zero`). Wrapper `0x80014BE4` increments a second index and calls push; the
  wrapper has no static callers in any module of either disc (jal/j/data-ref scan) -> runtime
  pointer table (the §7 provenance wall). The ring index advances at irregular 1-11 frame intervals
  during playback: input-coupled, not a frame-counter pacer.
- `+0x164` (`0x80062EA8`): episode-end countdown: set to 100 at end (`0x80024B48`, `0x80022EA8`),
  decremented by 3/frame (observed `0064`->`001C` over f3876-3900).
- `+0x2B0` (`0x80062FF4`): rate word: `-3` written alongside the countdown init (`0x80024B50`;
  companion path `0x80022EC8`).
- `+0xC6`/`+0x234`/`+0x280` (`0x80062E0A`/`0x80062F78`/`0x80062FC4`): per-frame noise words
  (+4/frame, sawtooth, 2-state oscillation) - not pacer-shaped.
- `+0x94` (`0x80062DD8`): constant through playback (writers `0x80022A34`=1, `0x80022EBC`=0): the
  5-value subphase field is idle in this episode family, consistent with the qa_beat dormancy
  verdict.

**Lever deaths (empirical, session 2).**
1. Early episode end (`work/qa_ep_skip`): write state=4 at f2467 (10 frames after episode start).
   The state accepts the write; the display freezes at 000C; state stays 4 through f6000; the
   battle never resumes. The end sequence is machine-driven - forcing the word desyncs.
2. Neighbors static (`work/qa_ep_nb`): `0x80095DC0/D8/DDC/E0` unchanged across the 2->4 transition
   - a single halfword store, not a block/DMA overwrite.
3. No pacer-shaped word in the second gp struct window during playback (ring input-coupled,
   countdown end-only, rest per-frame noise).

**Writer census and provenance: the last static family dies.** Code modules of both disc trees
(`*.X`; on-disk `.X` are gunzip-compressed, so BATTLE.X is read via the decoded copy
`work/battle_x_dec.bin`) plus the boot EXE, `lui`-tracked absolute + gp-relative stores with
`move`/`addu` chain tracking, in both the kseg0 (`0x80095DD4`) and kseg1 (`0xA0095DD4`) alias
forms: exactly 13 access sites, all previously catalogued (11 EXE + 2 BATTLE.X); none stores 4.
Constant-materialization scan (`lui 0x8009/0xA009` then `ori/addiu` on the same register into the
`0x5DD0..0x5DE0` window): 2 hits (`0x800113F0-F4`, `0x80011420-24`), both build `0x80095DDC` as
argument `a2` to `0x800A460C` - not stores. RAM-diff pointer provenance (`work/qa_ep_ptr`, frames
f3850/f3870/f3876, word scan `0x80000000-0x80200000` for values in `0x80095DD0..E0`): zero pointer
words at every frame - the store's base register is not loaded from a RAM-resident absolute
pointer; it is materialized through an untracked chain (argument hand-off or runtime-computed
base). Verdict: static RE cannot reach the state=4 writer under any encoding tried; the §7
watchpoint route is the only one left, and its blocker is the recipe, not the harness.

## Session 2 (2026-12-14, continued): the state=4 writer is identified - BATRES.X `0x801B0964`; its caller sits behind the runtime-pointer wall

The §7 watchpoint recipe was finished and the writer the census could not reach was caught live.

**Watch runs (Disc 1, `--debugger`, `tools/qa/probe_watch_all.lua` = the skill watch probe with
per-PC dedup removed; `tools/qa/probe_state_tl.lua` adds a per-frame value-change logger).**
- `work/qa_watch_d1b/d1c/d1d`: menu-mashing tails (up-hold + circle mashing; later a pure
  confirm-attack loop). None wins the opening battle - the cursor parks on the Item row and every
  circle cycles the item submenu (`Ether`/`Phoenix Down` counts never move, `final.png` still shows
  the submenu at f27000/f30000). No state write beyond the battle-start set in any of them: the
  episode ends on victory, and a losing/mashing recipe never reaches it.
- `work/qa_watch_d1e` (`work/qa_limitforce/route_ext.txt`, the proven-victory route, newline-joined
  into `--route-str`): two new fire events past battle start - `0x801B0964` at f21567 and
  `0x80022C34` at f24443. `0x801B0964` is outside every module the census covered.
- `work/qa_watch_d1f` (value timeline, same route): the full episode lifecycle on this recipe -
  `0 -> 3` f17809 (`0x80014124`), `3 -> 0` f17965 (`0x80013DEC`), `0 -> 2` f18014 (`0x800B3828`,
  battle init), **`2 -> 4` f21567 (`0x801B0964`)**, `4 -> 0` f24443 (`0x80022C34`, cleanup). The
  `2 -> 4` write is the episode end; `0x80022C34` is the already-catalogued EXE cleanup site.

**Writer context (`tools/qa/probe_ep_writer.lua`, same route): the store and its block.**
```
801b0928: slti $v0, $s1, 3          ; third member loop (stride 0x34)
801b0930: bnez $v0, 0x801b07e0
801b0938: lw $a0, 0x18($sp) ; jal 0x801b0d14
801b0944: lw $a0, 0x20($sp) ; lw $a1, 0x28($sp) ; jal 0x801b09c0
801b0954: jal 0x800bb944            ; into BATTLE.X
801b095c: lhu $t0, 0x10($sp)        ; value from a stack slot
801b0960: lui $at, 0x8009
801b0964: sh $t0, 0x5dd4($at)       ; <- the episode-end state writer
801b0968: lui $v0, 0x8009 ; lhu $v0, 0x5dd4($v0)
801b0970: ori $v1, $zero, 4 ; sll/sra $v0 (halfword sign)
801b097c: bne $v0, $v1, 0x801b098c
801b0984: jal 0x80022de4            ; if state == 4: EXE episode-end handler
801b098c: lw $ra, 0x84($sp)         ; epilogue
```
The write is unconditional once the block runs; the state value arrives in a stack slot, and the
`== 4` check hands off to the EXE handler that the `4 -> 0` cleanup belongs to.

**Module identification.** The 16-word window ending at the writer matches exactly one gunzipped
`.X` in the Disc-1 tree: `BATTLE/BATRES.X`, file offset 0x928, load base `0x801B0000`. BATRES.X was
outside the census's module set - that is why the census could not reach this store.

**The caller wall stands.** No `jal` from any Disc-1 `.X` targets `0x801B0500-0x801B0800` (the
function-entry range); no `lui 0x801B` + `ori` materialization of a pointer into that range exists
in any code module; no function-pointer word in `0x801B0400-0x801B0A00` in BATRES/BATINI/
SCENE.BIN/CO.BIN or the boot EXE (the raw-word scan over media files is compression noise). The
function is entered through a runtime-built pointer - the same wall the gp-struct wrapper hit.
No `sw $ra, 0x84($sp)` prologue exists before the block in BATRES.X either: the block shares its
caller's frame convention, so the entry point is not statically separable.

**Lever status.** The writer is no longer unidentified - the episode-end transition has a named
instruction and module. But the gate that fires it (the caller that passes 4) is behind the
runtime-pointer wall, the writer itself has no gate to accelerate, and no RAM-resident word in the
block paces anything (the value slot is stack, the members' fields are display-side). The skip
family stays open per the user ruling; the next avenue is identifying the runtime pointer's builder
(the object whose vmethod/hand-off stores the BATRES entry), which needs a RAM-side trace of the
pointer store, not a code census.

## Session 3 (2026-12-15): the caller gate is mapped statically - there is no RAM pointer store to trace

**Capture (`probe_ep_caller`, `work/qa_ep_caller`, build-dir image, victory route, cap 27500).**
On-write hook at the writer store BATRES.X `0x801B0964` (`sh $t0, 0x5DD4($at)`): one HIT at
**f26047**. `pc=0x801B0964`, `$t0` (r8) = **4**, `$at` base (r1) = `0x80090000` - the store base is
the **static `lui` immediate** at `0x801B0960`, not a RAM-resident pointer - `$ra` = `0x801B095C`
(the writer block's own `lhu $t0, 0x10($sp)`), sp = `0x801FFEA0`. Stack window: `[sp+0x00]` =
`0x800A3354` (handler word), `[sp+0x10]` = **4** (the value slot the writer reads), `[sp+0x84]` =
`0x800A1734` (saved `$ra` = the caller's continuation). Image-timing note: the root-copy image that
produced the 2026-12-14 lifecycle numbers ends the route at f21567; the build-dir image ends at
f26047 - same code, different timing (the divergence record stands; the capture is on the
build-dir image).

**The chain, all three legs located.**
1. **EXE -> gate (indirect call; pointer origin static).** The EXE function at `0x800146C4`-
   `0x80014730` (loop on `$s0`) branches on mode. The mode-5 arm at `0x80014710`-`0x8001471C`
   builds `a1 = 0x800A1158` with `lui`+`addiu`, sets `a0 = 5`, and `jal 0x80014658`. `0x80014658`
   saves fn to `$s0`, runs the segment-setup triple (`0x80014578` / `0x800145BC` / `0x80015CA0`
   with `0x801B????` args), then **`jalr $s0`** - the indirect call. The mode-3 sibling arm
   (`0x800146F0`-`0x800146FC`) uses fn `0x800A00CC`. There is **no RAM-stored function pointer**:
   the pointer is an inline immediate, which is why every pointer-word census missed it and why the
   "RAM-side trace of the pointer store" avenue named at the end of session 2 is void - there is no
   store to trace.
2. **Gate: BATTLE.X `0x800A1158`-`0x800A1790`** (prologue `addiu $sp, -0x38` / `sw $ra, 0x34($sp)`
   at `0x1158`/`0x1164`; epilogue `0x1764`-`0x1790`). At `0x1700`-`0x172C` it runs the same
   segment-setup triple with `0x801C????` args (`0x80014578` a0=8; `0x800145BC` a0=`0x800A3354`,
   the handler word seen at `[sp+0x00]`; `0x80015CA0`), then **`jal 0x801B0000` at `0x800A172C`**
   (delay-slot nop) - a static direct call into the BATRES writer function's entry.
3. **BATRES: writer function entry `0x801B0000`;** writer block `0x801B0928`-`0x98C` reads
   `[sp+0x10]` (= 4 at victory) and stores it to `0x80095DD4` via `lui $at, 0x8009` +
   `sh $t0, 0x5DD4($at)`.

**Census correction (LE decode, `jal` target = `0x80000000 | (field << 2)`, kseg0 absolute).**
`0x800D0DF0` / `0x800D0E10` (scene-dispatcher cases; args `a0 = [0x80151774]` member word,
`a1 = [0x801690CC]` byte) also `jal 0x801B0000`; the `0x800C6978`-`0x800C7064` and
`0x800CBD98`-`0x800CBDF8` clusters call *other* BATRES entries (`0x801B0038/40/54/84/B4/E8/498/4C0`,
per-member / per-scene). The session-2 "no `jal` into the function-entry range" claim was a
decode-formula error (BE word reads plus module-base-relative targets), not a real absence.

**Verdict unchanged.** The gate fires when the EXE dispatch loop invokes mode 5 - trigger timing is
EXE-side, the same phase-machine territory handoff §7 places the open question in. Nothing new is
pumpable: forcing or early-calling the gate reproduces the `qa_ep_skip` desync (state=4 early =
frozen display, battle never resumes). The skip question stays open exactly where §7 puts it, on
the EXE-side trigger, with the coarse verification bar standing.

## Session 4 (2026-12-15): the episode-end handshake is fully mapped - BROM.X owns the phase words; the EXE-side trigger is condition-driven

Session 3 left the open question as "the EXE-side trigger timing of the mode-5 dispatch". This
session traced the whole EXE-side trigger chain statically (LE decode of `work/colorfix_tree_d1/
SCUS_941.63` text and the gunzipped disc modules via `tools/psx_disasm.py` + capstone) and closed
it: the trigger is a **condition-driven scene-phase handshake**, not a frame counter.

**Module ownership.** The shared phase-word band is **BROM.X** territory: base `0x80090000`
(text `0x80090000`-`0x800906CC`, 0x6CC bytes gunzipped; header word 1 = `0x4078` -> data at
`0x80094078`; BSS covers `0x80095D40` gp struct, `0x80095DD4` subphase, `0x80095DDC` director
flags, `0x80095EA8` beat/detail, `0x8009C560` C560, `0x800965EC` detail mirror, `0x8009D274`-
`D286` episode snapshot). Ownership is by address range; the writers are cross-module - EXE
(director + helpers), BROM (episode-end handler), BATTLE.X (gate tail; the BATRES writer stores
through the `0x80090000` base).

**C560 (`0x8009C560`) is the scene-phase handshake word; all ten writer sites are mapped.**
Values: 1 = idle/normal, 2 = episode-end requested, 3 = transient, 4 = episode-end in progress
(the state the `qa_ep_skip` force produced).

| Site | Write | Condition |
|---|---|---|
| EXE director A `0x80012170` | =1 | bit14 set on `0x80095DDC` + subphase drained |
| EXE director A `0x80012190` | =3 | bit14 clear / bit29 path |
| EXE director B `0x80012200` | =2 | `[0x80071E28]==1` (episode-end request) |
| EXE director B `0x800124FC` | =1 | `[0x80071E28]==0` |
| EXE director B tail `0x8001272C` | =1 | default (`[0x80071E28]>=3`; 65EC=0xa path) |
| EXE helper #2 `0x80011B08` | <-`[D278]` | snapshot sync |
| EXE helper #2 `0x80011B28` | =1 if was 0 | snapshot sync |
| BROM episode-end handler `0x8009012C` | =2 | `[0x800707BE]!=0` |
| BROM episode-end handler `0x8009013C` | =1 | else (+`jal 0x80014540`) |
| BATTLE.X gate tail `0x800A1760` | =1 | closes the handshake after the gate runs |

**The EXE scene director `0x80011C1C`** (80-byte frame) is called from trampoline `0x80011160`:
stack-switch prologue (`[0x80062D34]`, `$ra` save `0x80062E0C`, `jal 0x80042990`, restore), then
`jal` director, `break 0,1` - a task-style scene entry; the director never returns to the
trampoline. Register map: `$s1`=1, `$s5`=`0x800707BE`, `$s6`=`0x8009D588`, `$s7`=`0x20000000`,
`$s3` = `$s0`-61 (scene-status byte; `addiu $s3,$16,-61` at `0x80011DA0`). Three blocks:

- **Block A** (flags on `0x80095DDC`): bit29 -> `[0x800707BE]=0`, C560=3; bit14 -> spin until
  subphase `[0x80095DD4]==0`, then C560=1; else C560=3.
- **Block B**: helper #1 + `0x800112E8`, then a switch on `[0x80071E28]`: 1 -> 65EC=3, C560=2;
  0 -> 65EC=0xC, C560=1; 2 -> `[0x8009ABF5]=2` (no C560 write); >=3 -> 65EC=0xa, C560=1.
- **Tail `0x80012738`**: dispatch on the scene-status byte `[$s3]`: 5 -> `0x800127C8`; 0x1a ->
  `0x80012774` (`jal 0x8002DA7C`, clear byte, `0x800A0C58`); 0xa -> `0x8001276C` -> `0x800127F8`
  (clear byte); otherwise -> `0x80011DCC` (snapshot reset `0x80011BB4` via `0x80011DBC`) or
  `0x80011E3C` (helper #2 via `0x80011E2C`).

**Helpers.** #1 `0x800119E4` (callers `0x8001219C`/`0x8001224C`/`0x800123A0`): C560==3 ->
`[D274]=2,[D278]=3`, else `[D274]=0,[D278]=1`; then fills `[D27A]`-`[D286]` from the member table
`[0x80074EB0 + idx*132]` (`idx=[0x800965E0]`), syncing `[0x8009A05C]` (clamp <2 -> 1) into
`[D27A]`. #2 `0x80011AEC` (caller `0x80011E2C`): C560 <- `[D278]`, `[0x80071E28]` <- `[D274]`
(0 -> 1), then writes the snapshot values back to BATTLE.X-side words in the `0x8009ABF8`-
`0x8009AD2C` band (stores at `-0x5408`/`-0x53A8`/`-0x5388`/`-0x5348`/`-0x5406`/`-0x53EA`/
`-0x53E8`/`-0x52D4` from the `0x800A0000` base). Reset `0x80011BB4` (caller `0x80011DBC`, the
tail default): zeroes the snapshot (`[D274]=0`, `[D278]=1`, `[D27A]=0x74`, rest 0), `[D588]=1`.
Companion `0x800112E8` (caller `0x800121A4`, block B).

**Scene body / convergence.** The big function `0x800111E4` (64 KiB frame; two `jal` sites in the
director, `0x80011F70`/`0x80012090`) is the scene body: it copies words to `0x800707BC`/
`0x800707BE` and runs the **convergence loop** `0x800146A4` (called at `0x80011254`): C560==2 ->
`0x800140F4` (zeroes subphase `0x80095DD4`) + the episode-end gate path; C560==4 -> drain +
cleanup `0x800A00CC`. The gate tail (BATTLE.X `0x800A1760`) copies `[0x80163790]` ->
`[0x800ACBDC]` (4-byte) then sets C560=1 (`0x800A175C`), closing the handshake so the loop
re-checks. The trampoline's `break 0,1` plus the body's internal loops imply the director is
invoked once per scene, with the body looping per-frame internally.

**Verdict: unchanged, and the §7 open question is answered.** The EXE-side trigger of the mode-5
dispatch is the C560 handshake above: it transitions when **conditions** hold (episode-end request
word `[0x80071E28]==1`, or the BROM `[0x800707BE]` flag, gated by the `0x80095DDC` bits) - there
is no frame counter or pacing knob anywhere in the chain. Every C560 writer is condition code;
forcing C560=2 early *is* forcing episode-end, which is exactly the `qa_ep_skip` desync (frozen
display, battle never resumes) - already empirically demonstrated. The handshake exists to
*transition* scenes, not to *pace* animation. The static map is now complete across every layer:
display emitters (stateless; "Display-emitter map"), beat machine / script VM (paced BATTLE.X-side;
"qa_beat verdict"), episode-end handshake (this section), gate, and module ownership (BROM.X).
The remaining deep-RE target (§7) is unchanged: the BATTLE.X-side per-frame episode pacing under
a legitimate episode recipe - whose named blocker still stands (no recipe with a legitimate limit;
the opening battle hosts no episode).

**Open items (non-critical, recorded):** writer of `[0x80071E28]==1` (a fixed-store scan for the
`lui 0x8007 / addiu 0x1E28` pattern across EXE/BATTLE/BATRES/BROM found nothing - likely a
pointer/memset write or a battle-logic indirect store); caller of BROM `0x800900CC`
(pointer-resident - the last one in this subsystem); BATINI.X module base (unidentified).

## Session 5 (2026-12-15): the hook is live in shipped RAM; the "dormant hook" verdict was a stale-code artifact
Three observations settle the open question from the chord-QA entry and redirect the last proof.

**1. The dispatcher store is the per-frame episode pacer (`work/qa_clkwrite_a`, killed at f8).**
Writer census under `--debugger` with `--state-in work/qa_ffwd_capture/d3_cap3600.state` (mid-
episode capture, skips the Junon interpreter freeze window): every logged frame f2-f7 writes
clk `0x80051568` from PC `0x8003D854` - the exact store the hook replaces - at +1/frame with
state word `0x80095DD4` = 0002. The beat episode's waits are paced by this store every frame, so
on hooked code the cave is entered every tick of every episode of this class. The run hard-froze
at f8 (the Junon interpreter freeze recurs on mid-episode restore under `--debugger`); the census
window that landed was sufficient for writer identity. Killed, not allowed to starve the nav runs.

**2. The shipped hook is present in running RAM (`work/qa_hookproof0/1`, clean boot, current image).**
probe_chord's gate word read at `0x8003D854` is `0x08012e5f` (`j 0x8004B97C`) from f380 on: the
patched byte sequence is what the emulator executes on the rebuilt sets. The same run shows state
word 0000 through f6000: the clean-boot opening (credits from ~f3900) never runs the beat machine.
The state=2 window at f2457+ that earlier probes keyed on was the **resumed battle-limit episode**
inside the d3_junon state-in, not the opening - clean boot has no episode to gate on.

**3. The "hook did not amplify" verdict was stale-code, not a dead hook (`work/qa_chord_held2`).**
That word trace read the gate word as the retail `0xAC221568` through the episode: the running
code was the Dec-10 capturing state's own (pre-hook) code, never the current image's code -
`--state-in` carries the code region of whichever image captured it (handoff gotcha, 2026-12-10).
The hook never ran in that QA, so "the dispatcher store never runs in this scene class" was an
observation about unpatched code; observation 1 shows the store executing every frame in the
census'd episode window (the limit episode's +0.6/frame average in handoff §8 is the same store
at a partial call rate - still the pacer). The identical episode lengths (EP f2457/f3876 both
arms) measured two unhooked runs against each other.

**Native chord context (corrected per handoff §8).** The pre-hook baseline's 553-vs-2339 gap was
an ABORT, not a fast-forward: the held arm ends the episode at state=0000 while the control ends
at 0004 - L1+R1 is the native hold-to-escape chord (user playtest: pressed mid-combat it makes
the party leave). There is no native accelerate lever; the hook's job is to be that lever, on
L2+R2 (inert to the game everywhere else), at the dispatcher store.

**What remains is purely verification.** Every live-episode QA so far restored a state captured on
an older image, and `--state-in` carries the capturing image's code: the hooked bytes never ran.
The missing proof is a mid-episode state captured on the image under test. The clean-boot chain
that would supply it is blocked on the opening: the credits roll past 210k guest frames (~9 min
wall) with no button skip, and a base-image control run is in flight to rule out a patched-image
regression in the movie. The hook itself is settled: patched byte in RAM (observation 2), pacer
identity and per-frame execution (observation 1), pad word and gate reachability (handoff §8).

## Session 6 (2026-12-15): hook safety closure - every clock-preserving cave shape hangs a mid-episode restore; edit 7 is pulled

Session 5 settled that the hook's patched byte reaches RAM; it did not settle whether the hook is
*safe*. It is not, on the QA emulator. Twelve shapes of the dispatcher cave (boot EXE hook word at
`0x8003D854`, cave at `0x8004B97C`) were run on the mid-episode restore `work/qa_ffwd_capture/d3_cap3600.state`
under PCSX-Redux (JIT and, for the shipped shape, the interpreter):

| shape | cave content | mid-episode restore |
|---|---|---|
| Z control | retail site, cave bytes inert (never executed) | OK |
| min | one store (`$v0` = delay-slot base `0x8005`) + `j` | OK, but clobbers the clock word |
| M2 / M3 | min + nops / + `lui $v0,0x8005`, `j` at word 25 | OK |
| full (shipped) | gate + branches + stores + stack save/restore + `lui $v0` | HANG |
| stackless | full minus the stack ops | HANG |
| nostore | full minus both store paths | HANG |
| H | stack save/restore + `lui $v0` + `j` only | HANG |
| G | branchless gate + correct store, `$v0` left clobbered | HANG |
| L | branchless gate + correct store + `lui $v0,0x8005` at resume | HANG |

The Z control proves the cave bytes are inert data at rest; the hang requires executing them.
Every shape that preserves the dispatcher's clock semantics (stores `+1`, or `+1+K` behind the
gate) hangs inside the first post-restore frame; the interpreter hangs too, so it is not a JIT
artifact. The only survivors are the degenerate shapes, and they survive by breaking the clock
word on purpose. No mechanism was found within this session's budget: stack-save shapes hang with
net-zero register clobber, branchless stackless shapes hang with `$v0` re-established, and the
min shape hangs nothing but destroys pacing. What distinguishes the survivors from the rest is
unknown - which is itself the finding: the hook site cannot be proven desync- and hang-safe on
the QA emulator in any shape that still accelerates.

The ship decision follows from two facts, not one. (1) The hang: a shipped hook that hangs the
repo's own QA emulator on a legal save-state load is a defect regardless of DuckStation's
tolerance. (2) The amplification was never observed end-to-end through the code path: the
2026-12-15 chord QA image (`qa_chord_held/ctrl`) traced the retail site word `0xAC221568` - that
image carried no hook - so "identical episode lengths" measured nothing, and the clock slope in
the held arm was retail (`+6` per 10 frames). The clock lever itself is proven by direct poke
(`work/qa_clkamp_ctrl` vs `qa_clkamp_k2`: K=2 triples the clock-gated fraction, victory frames
byte-identical), which is why the module, its unit tests and the probes stay in tree.

**Edit 7 is pulled from the ship pipeline** (2026-12-15): `sac_atb.py` no longer calls
`ffwd_skip.patch_exe`, `verify_final.py` no longer pins it, the disc stem loses
"+ L2+R2 accel", and both sets are rebuilt hook-free on the v1.6.2 stack (the builds are not
byte-reproducible, skill gotchas, so this is a stack return, not a byte return to the
published record).
The skip/speed-up family stays a user-mandated active item (ruling 2026-12-14); the only open
door recorded here is a hook shape that survives a mid-episode restore on PCSX-Redux, or
DuckStation-side proof that the shipped shape is safe there. Everything else about the lever
(pacer identity, gate reachability, pad word, K scaling) is settled above and in `docs/ffwd-re-handoff.md` §8.

## Session 7 (2026-12-16): the pad word is the game's decoded halfword - the chord reads RAM, not SIO; the hook build boots clean

The pad-map draft that had the cave bit-bang SIO0 raw (active low, L2 = bit 8, R2 = bit 9)
described a different word entirely. A per-button census (`work/qa_ffwd_padmap`, 2026-12-16)
pins the chord read to the game's own decoded pad-state word `0x80062D78`: the EXE's per-frame
distributor (func_8001CB48, store at 0x8001CBF4) writes the port-1 button halfword there every
frame, active high, L2 = bit 0, R2 = bit 1 (L1 = bit 2, R1 = bit 3). The EXE never bit-bangs
SIO0 itself - it delegates the pad transaction to the BIOS/driver layer (SR poll at
0x80048B04, 0xB0-trap stubs from pad init) - so a cave-side SIO read collides with a
transaction the cave does not own, the DuckStation input-killer class. The cave now reads the
decoded word with two instructions (`lui` + `lhu`) and touches no I/O at all: only the clock
word, the state word and the pad word, all RAM. The earlier "raw active low" bit positions are
superseded; the decoded-word mapping above is the census result and is what `ffwd_skip.py`
encodes (`RAW_CHORD = 0x0003`).

The chord stays L2+R2: L1+R1 is the retail native hold-to-escape during battle (2026-12-15 user
playtest: pressed mid-combat it makes the party leave) and Triangle is the in-battle
character-switch key, while L2/R2 are unassigned in both field and battle (PS1 control table:
field "L2/R2 = Nothing", no battle binding), so the chord is inert to the game everywhere and
is read only while the beat machine is live (state 0002 episode / 0004 transition).

Verification this session (PCSX-Redux headless, `tools/pcsx/pcsx-redux.main`):

- **Boot smoke**: the hook build (`work/hooktest`, Disc 1) reaches the FF7 title screen (f4200).
  Its ~1800-frame boot lag against the hook-free control (title at f2400) is run variance, not
  cave overhead: on the title (state = 0) the cave runs the retail path, ~17 instructions per
  dispatcher tick at ~54 ticks/s, ~0.003% of the 33 MIPS budget. `--smoke` at 400 frames is a
  false negative for both builds (the boot is slower than that); 2400+ frames are needed before
  the title appears.
- **Unit tests**: `tools/tests/test_ffwd_skip.py` 12/12 pass - cave encoding, hook/delay-slot/
  cave-region drift rejection, register discipline ($t1/$t2 parked below $sp, $v0 re-established
  as the 0x8005 page base on both exits), chord detection (andi+addiu submask trick), and the
  amplification path plus its three retail exits (idle beat machine, chord released, single
  trigger held).
- **GDB trace infra re-confirmed**: a clock-word `0x80051568` write watchpoint captures ~54
  hits/s with no throughput collapse (900 s run, 48487 hits, on the hook-free build the user was
  playing); the state word `0x80095DD4` takes 0 write hits while idle - the beat machine is
  dormant there and the cave only ever reads it.

Next: the DuckStation-side test (Session 6's open door, path b). The user loads the hook build,
holds L2+R2 through an episode, and confirms (a) ~3x clock amplification - delta +3 per
dispatcher tick while the chord is held, observable on a GDB trace of `0x80051568` - and (b)
mid-episode save/restore safety on DuckStation, the emulator the build will actually run on.

**State-patch headless validation (2026-12-16, after Session 7): dead end - a byte-correct hook
still cannot be validated through a save-state load.** To validate the hook shape without
DuckStation, the hook bytes were injected directly into the `d3_junon.state` snapshot instead of
rebuilding the disc: the dispatcher store at `0x8003D854` (file offset 0x3D87B, RAM base 0x27)
replaced with `j 0x8004B97C`, and the assembled `ffwd_skip.py` cave written into the cave region.
The injection was byte-verified correct - hook site `5f2e0108 0580023c` (jump + untouched retail
delay slot), cave code present, the 668-byte cave region confirmed all-zero (free) in the
snapshot, clock word `0x31a7` sensible, file sizes equal. Control on the unpatched snapshot ran
the proven recipe clean: clock climbing +1/frame, the full limit-menu sequence, a real
limit/summon episode, `EPEND 4864`. The patched snapshot broke on the hook alone: the clock word
`0x80051568` read `0x80050001` (the `0x8005` page base + 1, not a clock value) on every logged
frame from f60, the run rendered a field scene instead of the Junon battle, and no episode was
reached. Root cause was not pinned - the candidates are the cave's register/clock assumptions not
covering the state-in resume context, or a snapshot-integrity rejection - but either way this is
Session 6's artifact class again (there a post-restore hang, here post-state-in clock corruption):
a correct hook cannot be validated through a save-state load on PCSX-Redux. Headless code-hook
validation stays blocked; the DuckStation-side test remains the only open door. The lever is
unaffected - the control run and the earlier direct-poke amplification (`qa_clkamp_k2`) still
stand.

## Session 8 (2026-12-16): the state-in corruption root-caused - loads executed from the cave
## region lose register write-back on PCSX-Redux; the new load-free store shape is clean on
## cold boot and state-in; the chord is still inert there

- **Redesign (`tools/ffwd_skip.py`, new shape).** The hook's delay slot (`0x8003D858`, retail
  `lui $v0, 0x8005`) is patched to a nop, so `$v0` - the dispatcher's clock+1, computed by the
  untouched `addiu $v0,$v0,1` at `0x8003D84C` - crosses the `j` into the cave; both store paths
  (retail and amplify) then store `$v0` directly. The store path now contains zero loads; the
  amplify path bumps K on top of the carried `$v0`. Unit tests green:
  `tools/tests/test_ffwd_skip.py` + `tools/tests/test_ffwd_port.py`, 23 passed.
- **Build.** `work/hooktest2/`: the full three-disc set with stem
  "... + ffwd-skip test" (`sac_atb.py --ffwd-skip`).
- **Cold boot clean.** `qa_hook2_cold` (menu/credits route, 8584 frames): dispatcher ticks
  +1/frame, credits render, no corruption. `qa_hook2_chord` (long cold-boot nav route with an
  8000-frame `l2+r2` hold, 18096 frames): stable, no corruption; the opening battle never arms
  the beat machine (st stays 0), so the gate stays closed there by design.
- **State-in clean.** The new shape was injected into `d3_junon.state` via
  `work/inject_hook_state.py` -> `work/qa_states/d3_junon_hook2.state` (byte-verified: hook site
  `5f2e0108` + nop delay, cave present, cave region zero). `qa_hook2_ep` ran the proven limit
  recipe on it: st=0002 episode from ~F2457, clock climbing +1/frame through the route's
  1000-frame `l2+r2` hold, st->0004 by F3900, run completes F6274. The old shape's failure mode
  (clock word `0x80050001`, field-scene render) is gone - the load-free store path is immune.
- **Hook live in RAM, pad decoded.** `qa_hook2_chk` (`tools/qa/probe_hookcheck.lua`): at F2000
  hooksite=`08012e5f`, delayslot=`00000000`, cave0=`27bdfff8` - the hook is in RAM on the
  restored state; the pad word `0x80062D78` reads `0003` during the hold (L2+R2 decoded by the
  game's distributor); st 0002->0004.
- **The decisive negative: no amplification.** Dispatcher slope across the hold window
  (F3800-4700) is +1.0 - all 899 deltas = 1 - despite hook in RAM + pad decoded + gate open
  (st!=0). The cave's gate/pad verdict loads (`lw` state, `lhu` pad) misread on PCSX-Redux:
  `$t1`/`$t2` never update, the verdict falls to the retail store.
- **Root-cause chain.** The old shape's state-in corruption (clock `0x80050001` = lui+1, the
  `lw` skipped) and this misread are the same class: **loads executed from the cave region
  (`0x8004B97C`) lose register write-back on PCSX-Redux.** Not delay-slot-specific: retail's
  `lw` at `0x8003D82C` has an addiu delay slot (`0x8003D830` `addiu $sp,$sp,-0x20`) and works;
  the cave's `lw` with the same delay-slot class fails at the same address with the same base
  value. The failure follows the execution location, not the encoding.
- **Proven vs not.** The mechanism (clock amplification shortens episodes) is poke-proven
  (`qa_clkamp_k2`) and simulator-proven (unit tests); the code hook's store path is proven live
  and clock-safe on cold boot AND state-in on PCSX-Redux. The verdict path (gate/pad loads)
  cannot be proven on PCSX-Redux within a sane runtime (the interpreter freezes/crawls on this
  state), and has never been tested on DuckStation - the ship target.
- **Open door, unchanged:** a DuckStation playtest of `work/hooktest2` (hold L2+R2 through a
  limit episode or summon). If DuckStation's dynarec writes loads back normally, the chord
  fires there; if it also fails, the next avenue is moving the cave to a different zero region
  (the region-specificity hypothesis) - which needs a runtime-free zero run in the EXE
  (`qa_nav1`: EXE zero padding is live string data, so region choice must be verified).

## Session 9 (2026-12-17): the old cave is live data - DuckStation freeze forensics, cave moved
## to 0x8005238C, hook verified loaded and intact on hooktest3

**The DuckStation New Game freeze, root-caused offline.** The user reported (hooktest2 build,
DuckStation 1.4): cursor to New Game, START, black screen, game slow. The freeze state
(`work/hooktest2/black screen.sav`) was parsed without the emulator by the new
`tools/qa/parse_duckstate.py` (DuckStation .sav container: 14-u32 header at 0xA8, zstd core
blob, RAM as host-order u32 words; the RAM base located by searching the blob for the
little-endian hook word at 0x8003D854 - one occurrence, base at blob 0x1a63). Findings:
clock 0x80051568 = 0x8bf and advancing (the dispatcher still ticks), beat state 0x80095DD4 = 0
(idle - the scene never resumed), and the old cave at 0x8004B97C no longer holds the hook's
code: words 3 and 6 are live game data. The hook's `j` over the clock store therefore jumps
into game data every dispatcher tick - the black screen is the hook executing clobbered bytes.

**The clobber is reproducible without DuckStation.** `tools/qa/probe_cavefree.lua` (sum/nonzero
per poll over word-aligned regions) on the hook-free monitor build, cold route: region B
(0x8004B97C, 16 words) is zero until f=240, takes load-writeback values at f=390, then is
clobbered to (sum 4139, nz 28) at f=4740 - during the New Game intro. The region is not
padding: it is indexed live data (a 16-bit table neighborhood), exactly what `qa_nav1` warned
("EXE zero padding is live string data, so region choice must be verified").

**Five-run freedom monitor for the candidate window.** probe_cavefree over cold boot->intro->
opening battle (40k frames), Junon field idle (30k), d3 battle (20k), mid-limit state-in (15k),
post-opening field (20k): the aligned 256-byte window at 0x8005238C (inside the 260-byte zero
run at 0x8005238B, sandwiched between two 16-bit tables) stays zero in every run except the
cold run, where its first non-zero appearance is the hook's own code at load. The old cave's
clobber appears only on the cold intro run - consistent with load/writeback, not with the
episode.

**The move.** `tools/ffwd_skip.py`: CAVE 0x8004B97C -> 0x8005238C, CAVE_LEN 668 -> 256 (the
aligned window; the 4-byte run at the window's tail is unused padding). The unit tests read
the constants symbolically and follow the move (23 passed). `tools/qa/probe_inject.lua`
regenerated from the module (hook 0x8003d854 -> 0x8005238c, 100 code bytes). `tools/qa/
probe_cavefree.lua` monitors the new window as region G. `tools/ffwd_amp.py` keeps its dead
site with a DEAD SITE banner: its 520-byte code has no write-free site that fits, so edit 6
must not be built.

**Retraction, scoped.** Sessions 6 and 8 judged cave shapes against states that carry the
clobbered old cave in their RAM (a save state restores the full 2 MB, code included): every
shape that jumped to 0x8004B97C executed clobbered data after restore, so the 12-shape
"every clock-preserving shape hangs" bisect and the load-write-back trace measured the
clobber, not the shapes. The hook shape was never the suspect; the site was. This does not
re-open the chord verdict (still unproven end-to-end) - it removes the false safety blocker
"every shape hangs on restore".

**hooktest3 verification (PCSX-Redux).** Cold route on the rebuilt hook disc: region G holds
the assembled cave's exact signature (sum 6195, 72 nonzero bytes of 100) from f=390 onward -
code loaded once, never rewritten; region B reproduces the intro clobber as control; no
freeze through the New Game selection. Episode/state-in run with probe_inject: pending at
write time, result appended below when it lands.

### Session 9 addendum (same day): write-free is not read-free - the D window hangs the
### credits; cave moved to the E run at 0x80062390

The hooktest3 cold run (new cave at 0x8005238C) did not complete: the emulator went silent
after f=4800 and the 900 s timeout killed it (work/qa_hook3_cold). The cave code was intact
(region G signature = the assembled code, unchanged) and the gate was closed (st=0, credits),
so the hook's executed path was retail-equivalent - the hang was not in the cave's logic.
Discriminators:

- hooktest2 (old cave, same code bytes at 0x8004B97C) cold 6000 frames on PCSX-Redux JIT:
  **passes** (work/qa_hook2_cold). Same code, old address, no hang - including the frames
  before the intro clobber and after it.
- hook-free cold 40k: passes, and the D window (0x8005238B+260, superset of the new cave
  window) stays zero for the whole run - the game never WRITES it.
- The only remaining consistent mechanism: the credits scene READS the window around f4800
  (the neighbouring 16-bit tables overrun into the gap; the gap is read as schedule entries).
  hooktest3 put code bytes there -> garbage entries -> hang. hooktest2's old gap is not read
  by credits (its code ran there for 4600 frames without hanging), and after the intro
  clobber it holds game data again - which is why hooktest2 passes on PCSX-Redux while
  hanging on DuckStation at New Game for the clobber reason.

Writes are monitorable (probe_cavefree sums every poll); reads are not. A write-free site
is therefore necessary but not sufficient: each candidate must also survive a credits
run and a battle/episode run with the hook live.

**The move.** `tools/ffwd_skip.py`: CAVE -> 0x80062390, CAVE_LEN -> 128 (the 128-byte zero
run between the 4-byte and record tables; code 100 + 12 slack fits). The five-run monitor
covers it for writes; the hooktest4 chain (work/qa_hook4_*) screens it for reads: cold
credits 6k first, then battle 20k / mid-limit 15k / field 20k / injected-episode 30k.

### Session 9 addendum (2026-12-17, cont.): byte order closed, E-clobber closed, the
### battle/limit/field screens were hook-free, and the freeze is menu-state-local

Three closures and one correction from the hooktest4 verdict chain (work/qa_hook4_*):

- **Byte order is closed; bake and inject agree.** `tools/qa/probe_bytedump.lua` (address-order
  byte dump at hook, cave, clock and state, cold hooktest4 credits, f600:
  work/qa_hook4_bytedump2) shows the on-RAM byte sequences are the module byte strings verbatim
  (`e4880108` hook word; `f8ffbd27 0000a9af ...` cave) and the clock word reads `b3 00 00 00`
  (179, sane): guest RAM words are host-LE, so an LE uint32 read is the semantic word and every
  cave word decodes as valid MIPS under that view (op 9 addiu, op 43 sw with rs=$sp, rt=$t1/$t2,
  imm 0/4 verified bit-wise). The "injected cave is byte-swapped" line of suspicion is dead:
  bake (file bytes copied verbatim into RAM) and inject (`wr32` of the same semantic words)
  produce identical RAM bytes.
- **The E site is not clobbered by the trigger scene.** The cavefree monitor on the control
  build over the identical verdict route (work/qa_hook5_cavefree) holds E at 0/0 for the whole
  run, including the f2240-f2400 state=0003 window and the menu that opens at f2305 in both
  arms. The "trigger scene writes the cave" hypothesis is dead.
- **Correction: the battle/limit/field screens proved nothing about the hook.** All three used
  `--state-in`, and a state-restore carries the capturing build's code region: the baked hook
  never survives it. Only runs that inject (probe_inject, INJECT default-on) actually run the
  hook under state-in. So the hook-live evidence on the E site is: cold credits 6k PASS
  (baked), injected episode 30k PASS, injected verdict recipe route HANG at f2440. The
  battle/limit/field passes were hook-free control runs.
- **The verdict freeze is menu-state-local.** verdict2's last frame log is f2440 with the clock
  word pinned at 0x3b2e, state=0000 and the hook word intact; menu=ffff/pause=0001 have held
  since f2325 (the route's circle opens the menu in the field). The emulator then stops
  producing frames entirely (hard hang), while the control arm on the same route runs to 6500.
  A standalone probe_freeze.lua died at boot (0xC0000005, zero frames logged) with state-in,
  so the frame-exact window was folded into probe_inject.lua (the proven state-in probe) as
  FZ lines over f2360..2560; the run is work/qa_hook4_freeze2.

### Session 9 addendum (2026-12-17, cont. 2): the verdict hang is the injector's byte order -
### probe_inject wrote the cave LE-swapped; fixed to address-order bytes

The frame-exact run (work/qa_hook4_freeze2, probe_inject with the FZ window) hangs at f2453 -
the same menu-state window as verdict2 (f2440-f2460) - and its FZ lines carry the smoking gun:
`c0=f8ffbd27 c3=0580013c` on an LE uint32 read means the RAM bytes at the cave are
`27 bd ff f8` and `3c 01 80 05`, i.e. each chunk word stored LE - the byte image of the baked
cave reversed word-for-word (probe_bytedump: the baked image is the module byte string verbatim,
`f8 ff bd 27 ...`). The CPU's fetch view reads those bytes as op 0x3E / invalid REGIMM forms:
the killed run's final line is exactly that fault - `Unknown instruction for dynarec -
address 80062394, instruction f8ffbd27 / First chance exception: ReservedInstruction from
0x80062390` (cave word 0). Mechanism, whole chain:

1. state-in restore wipes the baked hook; probe_inject patches it back into RAM after restore.
2. the injector wrote the hook word correctly (`wr32(HOOK, 0x80188e4)` = baked bytes
   `e4 88 01 08`) but the cave chunks through `wr32(chunk_value)`, which stores them LE:
   byte-swapped against the baked image.
3. the hook site's `j CAVE` sits in a dynarec-cached block, so the poked word does not fire
   until the block is retranslated (the standing poke gotcha): the swapped cave stays unexecuted
   while the dispatcher runs from cached retail code - clock advances normally, cave "intact"
   on readback (readback compares through the same LE view, so it self-agrees).
4. the menu opening at f2305 changes the block layout; the hook-site block is retranslated
   around f2440-f2460; the `j` fires into the swapped cave; ReservedInstruction; the game's
   exception path cannot recover; the emulator stops producing frames (hard hang).
5. the control arm has neither the hook word nor the cave bytes, so it never faults - which is
   why the identical route "hangs with the hook" and runs clean without it.

This also voids the earlier injected-run readings: in every state-in run so far the injected
cave was never executed (cache-inert), so "hook-live episode pass" was really "hook word
present, cave unexecuted, retail semantics". The amplification mechanism itself was validated
separately by the data-poke test (clock word poked from Lua, CLOCKAMP arms), which does not
touch code.

Fix (tools/qa/make_probe_inject.py template + regenerated probe_inject.lua): write and verify
the cave per byte in address order (`wr8`/`rd8` over the chunk hex), so the injected image is
byte-identical to the baked one. The hook-word write was already correct.

## Session 10 (2026-12-17): the delay-slot nop is the injector-side pinning cause; the dispatcher is proven NOT the episode pacer; the clk-writer census is empty; the gate module residency disagrees with session 3

**1. Injector delay-slot contract (root cause of the f2453 clk pin).** The shipped patch nops the
displaced store's delay slot at `HOOK+4` (`0x8003D858`: the base-leaving instruction that feeds the
cave's `$v0` contract). `probe_inject` wrote only the hook word, so the original delay-slot
instruction executed as the injected `j`'s delay slot and clobbered `$v0` to base before the cave
saw it - the cave's retail store then wrote `0x80050000` into the clock word on the first tick
after retranslation. Fix: the template nops `HOOK+4` on inject and logs `dly=` in the readback.
Verdict route (`d3_junon` state-in, hooktest4 Disc 3, `FFWD_INJECT=1`): menu passes, episode runs,
clk +1/frame at the control's exact rate (`work/qa_hook4_injfix`, exit 0). Probe globals are now
env-driven (`FFWD_INJECT`/`FFWD_CHORD`); the default stays log-only.

**2. The baked hook is live on cold boot; every "retail at D854" reading is a state-in artifact.**
Cold byte scan of hooktest4 Disc 3 at f600 (`work/qa_hook4_scan`): j word at `0x8003D854`, cave
first word `0x27BDFFF8` at `0x80062390`. A `--state-in` run replaces all RAM - including the
loaded code image - with the capture build's, wiping both the baked hook and (pre-fix) injected
ones. Sessions that read retail at D854 after a state restore measured the state's RAM, not the
disc.

**3. The dispatcher is not the episode pacer.** Chord-hold vs no-chord vs control
(`work/qa_hook4_chord` / `_injfix` / `_injfixctrl`): identical episode-window clk rate (+1/frame;
f2600 = `0x3bce` in all three) while the hook is live and the cave's pad gate passes in-episode
(decoded halfword bits 0/1 set, `padw=2003`, so `(pad & 3) - 3 == 0`). Had the hook site executed
in-episode, the chord arm would add K per tick. Therefore the dispatcher store does not run during
the episode and session 5's "store pacer" reading was a poke artifact - the poke-void gotcha
applies. The clock-race lever through the dispatcher cannot pace episodes.

**4. clk-writer census over decompressed RAM is empty.** Two full-RAM dumps (credits f600 cold;
mid-episode f2500 state-in) scanned for every store form (op 0x28-0x2B) reaching `0x80051568`
under any base split (imm families `0x?568` for base `0x8005?000`): the only true sites are
`0x8003D7F4` and `0x8003D854` (the dispatcher pair; the latter reads retail in the state-in dump
per point 2). No resident-code store writes the episode's +1/frame: the episode clock advance is
not a static store (DMA/copy or scratch alias suspected) - open.

**5. Byte-order invariant.** Code images in RAM and on disc are little-endian serialized per word
(raw bytes at D854 = `e4 88 01 08` for the j word, `68 15 22 ac` for retail store). `patch_exe`'s
LE packing is correct. Disassembly must byte-swap each word before capstone (BE mode on the
swapped stream); BE-on-raw yields garbage (`swc2` et al).

**6. Gate chain re-confirmed statically; gate module residency disagrees with session 3.** From
the swapped cold dump: EXE dispatcher `0x800146C4` reads halfword `0x8009C560`; `==2` -> per-frame
`0x800140F4` (stores `0x80095DD4 = 0`, sets cutscene buffers) then gate fn `0x800A1158` with
`a0=5`; `==4` -> `0x800A00CC` with `a0=3`; else loop exit. But the words at `0x800A1158` in both
of today's dumps do not match session 3's recorded gate prologue (`addiu $sp,-0x38` /
`sw $ra,0x34($sp)`) in either dump: module residency/layout moved between the Dec-15 and Dec-16
builds, or session 3's module attribution/base was wrong. Do NOT patch `0x800A1158` without
re-verifying against a live trace.

**7. Verdict.** The hook shape is safe (cold, injected and state-in screens green) but paces
nothing in-episode. The feature stays open under the never-shelve ruling. Next doors: (a) find the
episode clk writer via DMA/scratch tracing or a watchpoint in a mode that reaches the episode;
(b) re-verify the gate fn address on a live build before any condition patch; (c) DuckStation
playtest of the baked shape (the ship target).

## Session 11 (2026-12-17): the v2 gate hook - residency confirmed against the mid-episode dump; the census endian blind spot; the cave moved to 0x800D1D2C

**1. Gate residency re-verified (session 11; the continuation re-checked).** The doubt session 10
left open - the `0x800A1158` gate fn "residency disagrees with Session 3's record - re-verify
before patching" - is resolved: the words at `0x800A1158` in `work/qa_hook4_epdump/ram_dump.bin`
(raw 2 MB from `0x80000000`) are byte-identical to the engine file over the whole gate range,
prologue included, and the episode-mode halfword `0x8009C560` reads 2 mid-episode - the arm under
which the EXE dispatch loop calls the gate every frame (session 3 leg 1, session 10 item 6). The
gate is therefore a resident, per-frame, in-episode hook site. The continuation re-checked the
prologue words against dump and engine and fixed the docstring's `0x1164` transcription:
`0xAFFB0034` -> `0xAFBF0034` (`sw $ra, 0x34($sp)`); dump and engine agree on `0xAFBF0034`.

**2. v2 hook shape (test build only).** Site: the gate prologue's first two instructions
(`0x800A1158 addiu $sp,-0x38` = `0x27BDFFC8` / `0x800A115C sw $s0,0x10($sp)` = `0xAFB00010`,
both LE in these file images) become `j CAVE` + nop - the delay slot must not run the store
against the unadjusted frame. The cave replays both in order, touches only volatiles
(`$at/$v0/$v1`) and never writes the stack past the replayed pair, and resumes at `0x800A1160`.
Body: read the pad decoded halfword `0x80062D78` (active high), mask L2|R2 (`0x0003`), bail to
retail unless the chord is fully held; read the beat-machine state `0x80095DD4`, bail unless 2
(episode); then `lw`/`addiu`/`sw` the cutscene clock `0x80051568` with +K (K=2) per gate tick -
the CLOCKAMP lever session 10 validated by direct poke (K=2 triples the clock-driven fraction,
victory frames byte-identical). `patch_engine` asserts the retail pair at the site and a zero
cave span; `site=False` writes the cave only - the QA control shape separating a cave-clobber
stall from a cave-execution stall.

**3. The census endian blind spot (found and proven in the continuation).** `tools/sac_atb.py`
`gate_caves` called `psxkit.cave.validate` with `endian="big"`, but these module/EXE file images
carry instruction words little-endian per word. The old cave head - the 4100-byte zero run at
engine offset `0x3152C` (guest `0x800D152C`) - is live code: two `jal 0x800D1530` (bytes
`4c45030c`) at `0x800D0B60` and `0x800D0C98` target run+4, inside a head cave. Little-endian
decode: op 3, `jal`, 2 references, `validate` rejects. Big-endian decode of the same bytes:
op 19, not `jal`, invisible - the census saw zero references and passed the invalid cave. Proof
run: same image, head little -> refs=2 ok=False; head big -> refs=0 ok=True; identical on all
three disc engines. Fix: `gate_caves` -> `endian="little"`; `psxkit/psxkit/cave.py` docstrings
corrected; pinned by `test_gate_caves_rejects_a_little_endian_jump_into_the_cave_span` (synthetic
LE image, `jal` into the span; under endian="big" its bytes decode to opcode 0 and the census
sees nothing), plus two map-registry tests formalizing the cave-tool smoke tests.

**4. New cave `0x800D1D2C`.** Engine offset `0x31D2C`, inside the same 4100-byte zero run. Census
clean on all three disc engines: zero references including the +/-128-byte guard window scan;
span all-zero. `patch_engine` verified: site `j` -> `0x800D1D2C`, `site+4` nop, cave[0] replays
the prologue pair, engine length unchanged (342188). `cave_map.json` regenerated via `gate_caves`:
three keys, `ffwd_skip` start `0x800d1d2c`. `tools/qa/probe_gatehook.lua` `CAVE_LO` updated to
match.

**5. Verdict.** Residency confirmed against the mid-episode dump; the hook shape is census-clean
and patch-verified. v2 stays test-build only: the episode QA (chord hold -> amplified clk on a
live episode) has not been run against v2, write-zero screening of the span is a per-build gate
before shipping (the run is inside BATTLE.X's own image), and DuckStation - the ship target - is
untested. Checks: pytest 214 passed (tools + psxkit), ruff clean, mypy tools clean (63 source
files).

## Session 12 (2026-12-17): the PCSX-Redux harness closes - credits input is blind, stale states are garbage on current repacks, the build-shape audit voids hooktest17/20; the playtest set rides DuckStation

**1. Credits input is blind on PCSX-Redux - the clean-boot capture chain is closed on this
emulator.** Three scripted-input configurations against clean boots of `work/duckqa_ffwd` Disc 1:
(a) 6-frame up/start taps every 400 frames from f208000, 180 presses (`qa_gatehook_boot2`: menu
`cef0`/mode 2 through f279900, no EP); (b) mid-hold pad-word logging over 200 taps from f20000
(`qa_credits_pad`): word `0x80062D78` reads `00000000` through every hold - the injected override
is invisible in the credits scene, the game never sees a press to ignore; (c) 380-frame
near-continuous START holds, ~150 of them (`qa_credits_hold`): menu stays `cef0`, mode `afac`,
through f80000. The clock word advances at exactly +1/frame the whole time (f1500 `000436` ->
f60000 `000e8ba`): the scene runs, the input path does not reach it. With the 2026-12-15 cross
mash (status), no input shape reaches the credits scene on PCSX-Redux, while DuckStation honors
the user's gamepad START skip (user playtest) - an emulator-side input asymmetry, not a game
fact. Screenshots confirm the movie itself plays normally on PCSX-Redux (logo on screen at
f10000, `qa_credits_diag`), so this is not a stalled movie.

**2. Stale state-in is garbage on every current repack.** `d3_junon.state` on `work/hooktest10`
and `work/hooktest16` Disc 3 (`qa_gatehook_si0`, `qa_gatehook_si16`): state word `2492` at f120,
then 348 samples of `0000`, clk frozen, no EP. The state carries the capturing build's code and
disc layout; current repacks shift member offsets (the pack writes names - a longer stem moves
every file behind it), so restored RAM code matches nothing the rebuilt image expects. Every
state-in episode measurement on a current build is void - including the 2026-12-15
`qa_chord_held`/`qa_chord_ctrl` retest, which the status already downgraded to hook-free
controls.

**3. Build-shape audit: which hooktest carries the current cave.** Decompress `BATTLE/BATTLE.X`
from each built bin (`psxkit.iso.listing` + `read_file`, gunzip the 8-byte-header member) and
compare the engine-offset `0x51E78` span against `ffwd_skip.assemble_cave()` (64 bytes):
`hooktest10`/`hooktest16` match (site `9ec70308` = `j 0x800F1E78`, cave == current);
`hooktest17`/`hooktest20` carry the guard-first old plan (cave head `0f80013c` = `lui at,0x800a`).
The `qa_gatehook_boot2` trajectory run rode hooktest20 - the wrong shape - and is void. Rule:
before trusting any hooktest run, match its disc bytes to the module that produced it.

**4. GV span polling during credits is meaningless.** BATTLE.X loads per scene: before any
battle, `0x800F1E78` holds another module's bytes (`cc0220ed`/`62f014ba` observed through
credits), not cave corruption. Span residency is only meaningful in-battle.

**5. probe_capture.lua fixes (2026-12-17).** The battle gate needs menu word 0 (the title-menu
context also reports mode 2 with menu `4444`; a false BATTLE at f301 led to a mid-boot
`save_state` and the `0xC0000005` crash); the EP gate needs mode==2; the NAV cycle presses
up-then-start with `NAVHOLD` (default 6; 380 = near-continuous; the 6-frame tap overlapped the
START slot at long holds until the cycle became `hold+400`); mid-hold `PAD` word logging tells
an unseen press from a no-effect one.

**6. Verdict and next.** The hook stays out of the ship pipeline. Playtest set built:
`work/duckqa_ffwd` (3 discs, stem "+ ffwd-skip test"), hook bytes verified in all three (site
`j 0x800F1E78` + `site+4` nop, cave == `assemble_cave()`). The ship-target proof is a
DuckStation playtest - limit break and summon, L2+R2 held vs not - because the credits skip and
the playtest both live in the user's environment. Checks before these doc edits: pytest 221
passed (tools + psxkit), ruff clean, mypy tools clean.

## Session 13 (2026-12-17): per-build capture voids session 6's restore-hang; the hook is safe again
## but the chord never met a real cinematic; menu, confirm and charge facts; the saved zones are
## encounter-less
Harness: `tools/qa/probe_epcapture.lua` (save a mid-episode state FROM the build under test,
first frame the episode word 0x80095DD4 reads 4 in a 18000-26000 window), `probe_epwatch.lua`
(post-restore watch, 1500 frames), `probe_epamp.lua` (chord held on a restored episode),
`probe_limtrig.lua` (boot-start legit trigger: wait -> fight mash -> menu nav -> chord),
`probe_limitstate.lua` (party-struct limit words: forced vs earned).

**1. Session 6's "every clock-preserving shape hangs a mid-episode restore" is void.** Its state
was captured on build X and restored on build Y; a PCSX-Redux state carries the 2 MB of RAM
including the loaded EXE text, so every Y-run executed X's cave bytes and the shape bisect
measured nothing. Per-build capture kills the confound: set A self-restore
(`qa_selfrest_cap` -> `qa_selfrest_run`) and hook-build self-restore (`qa_hookcap2` ->
`qa_hookrest`) both run clean - 150 log lines, clock +1/frame retail pace, episode word and mode
transition normally, no hang in either. The load-free store shape of session 8 survives restore;
the session-6 hang class was stale-state-on-rebuilt-image (the 2026-12-10 gotcha), not the cave.

**2. The chord is still inert where it was tested - but never in a real cinematic.**
`qa_hookamp` (hook build, self-captured mid-episode state, L2+R2 held f50-f1200): clock +1/frame,
no amplification. The shot at post-restore +500 (`qa_hookrest/post_restore_500.png`) is the
**results window** ("Earned EHP and AP"), not the limit cinematic: the route_ext episode word 4
at ~f21567 is the battle-end results episode. Wrong class, not a refutation of the hook.

**3. Command-menu facts (opening battle, hook build, `qa_limtrig2/3`, `qa_diag`, `qa_charge4`).**
Natural menu rows are Attack/Magic/Item with the cursor resting on Attack - no Limit row at bar
0x7A = 122/255 (`menu_settled.png`); limitforce run12 saw the row at 0xFE, so the entry gate lies
in (122, 254]. The confirm button is **circle**: a cross mash left the menu word 0001 parked for
8000 frames (`qa_diag`) because cross is not confirm in the command menu. The limit bar is the
party-struct +0x0F byte (display matches) and charges **+8 per opening battle** once attacks are
circle-confirmed (7A -> 82, `qa_charge4` END f19659); a mash that stops at menu open stalls the
battle because an open menu waits for input by design.

**4. The saved states cannot feed the harness a legit cinematic.** `d3_limit_mid` reads bar=FF +
ent=FF: forced-state artifact class (limitforce run6/8), triggering it reproduces the orphan
window, not a cinematic. `d3_junon_hook2` (coastal, rocket-town-like) and `d1_after_open` are
**encounter-less zones**: 30k and 43k frames of four-direction walking produced zero encounters
(`qa_limtrig`, `qa_charge5`); input was verified live first (`qa_move`: the party walks). A
pre-hook state (`d3_junon`, `d3_battle`) cannot test the hook at all: restoring it overwrites the
EXE text in RAM and erases the hook - hook tests must boot-start on the hook build.

**5. Verdict.** Safety: the shipped load-free shape survives its own mid-episode restore on
PCSX-Redux (session 6 closed as confound). Function: the chord has still never amplified a real
limit/summon cinematic, and the harness cannot reach one: the entry gate needs a bar above 122,
charging is +8/battle, and every saved zone is encounter-less. The doors left are the session-12
one (DuckStation playtest in the user's environment) plus either a user save from a mid-battle
state in an encounter zone with a high limit bar, or an RE pass over the BATTLE.X gate/charge
code. The hook stays out of the ship pipeline.

## Session 14 (2026-12-17): the gate hook is proven inert by counters - the gate function runs ~100
## beat-driven calls around episode setup and ZERO during the cinematic; the clock-race lever is
## dead on every resident site
Harness: `tools/qa/probe_limcin.lua` (fork of probe_limtrig: party limit bars poked to 0xFF at
the first battle frame - a data poke the menu builder reads from RAM every frame, proven visible
by limitforce run5/12 - so the LIMIT row is reachable without an encounter farm; after the
Braver confirm the chord is held f1000..2999 of a 4000-frame window with the beat word,
episode-mode halfword, decoded pad word and clock logged every 10 frames), run on the count
diagnostic build (`tools/sac_atb.py --ffwd-skip --ffwd-skip-count`, `work/hookcnt`; counters at
CAVE+96/CAVE+100 inside the dead gap).

**1. The limit episode class is reachable in-harness and its words are known.** Boot-start
opening battle, poked bar, circle-confirm Braver: `CONF f18766 st=0002 ep=0002` and both words
hold through a 4000-frame cinematic (`work/qa_limcin1/2`). The v2 cave's guards match this
class (episode-mode halfword == 2, pad&3 == 3 while the chord is held: `pad=00030003`). The
results-class episode of session 13 (`st=4`, `ep=1`) is a different class, which is why the
earlier chord tests read inert.

**2. Counters settle the v2 question.** `ENT` (gate entries) reads 0x64 = 100 at the confirm
and stays 100 for the entire cinematic; `AMP` (calls past both guards) never moves. The gate
function `0x800A1158` is called ~100 times in ~875 frames around episode setup (v19's
"beat-driven, not per-frame", re-confirmed on the current shape) and not once while the
cutscene plays - with `ep=2` held the whole time. The hook cannot pace what it never runs in.
The clock slope is +1/frame in every chord window of the run.

**3. The clock-race lever is now dead on every resident candidate.** v1 (boot-EXE dispatcher
store `0x8003D854`): traced never executing during the episode (session 10). v2 (gate
prologue `0x800A1158`): counters prove zero calls in-episode (this session). The cutscene clock
`0x80051568` writer itself: full-RAM store census empty, DMA/scratch alias suspected
(session 10). No resident code site runs per frame during a cutscene that has been found yet;
the pacer lives outside the resident image.

**4. Next RE target, named by elimination.** The beat/callback machine is the only resident
structure known to run around episodes: callback `0x8001155C` (5-state phase machine reading
`0x80095DD4`, jump-table dispatch, one handler calling BATTLE.X `0x800D8D78`; session 5). If a
handler or the machine itself ticks per frame during the cinematic, hooking it (EXE image,
different cave span) doubles the beat rate - a speed-up by repetition rather than a clock race.
Whether it ticks in-episode is unmeasured: the interpreter's cutscene frames cost tens of
seconds each (session 6 harness limit), so the measurement needs a resident-side counter (the
ENT pattern above) in the callback, not a watchpoint.

**5. Verdict.** The hook stays out of the ship pipeline; the v2 gate shape is closed as inert
(counters, this session), not merely unproven. Feature #2 stays open under the never-shelve
ruling; the clock-race family of levers is closed, and the beat-repetition family is the only
shape with a named resident site left to measure. Checks before these doc edits: pytest 221
passed, ruff clean, mypy tools clean.

## Session 15 (2026-12-17): the last two resident doors close without a build - script-VM pump inert, st-poke silent

Recipe: `tools/routes/limcin_wcamp.txt` (235 steps, disc-1 menu -> opening battle, probe takes
over at f17000) with `tools/qa/probe_wcamp.lua`: three script-VM slots (cursor+counter halfwords
at `0x8015184C`, stride 4) plus st/ep/clk logged every 10 frames over a 4000-frame window past
the Braver confirm.

**1. Control: the script VM is frozen on this class.** Slot-0 cursor pinned at `0x00C`, wc=0,
st=2/ep=2 held, clk +1/frame for the whole window; no RESET/END. The `0x0c->0x5d` climb
`qa_ffwd_script` observed is a different recipe/episode (field mine), not the opening-battle
limit class.

**2. Pump arm inert.** `PUMP=1` zeros the wait counter (`0x8015184E`) every frame inside the code
window: behaviour byte-identical to control (cursor frozen, no early end, same clk slope). The VM
is not pacing this episode class; the wait-counter lever is dead here.

**3. st-poke closes the beat machine without a build.** `tools/qa/probe_stpoke.lua` writes 0 to
the beat state word `0x80095DD4` at f19550 (mid-cinematic), frame-exact for 120 frames then every
10: the poke holds (no per-frame writer to st), ep stays 0002, clk slope unchanged, no RESET/END,
no word or visual reaction. The callback machine `0x8001155C` reads st every tick (session 5); a
held st=0 with zero reaction means it does not tick in-episode in any way that matters. Session
14's planned EXE-image ENT-counter build is therefore not needed: the door closes by poke.

**4. Scratchpad/IRAM census is harness-unreachable.** `tools/qa/probe_spdump.lua` tried to read
`0x1F800000`/`0x1F801000` mid-cinematic through the emulator API: PCSX-Redux Lua exposes main
RAM only (`getMemPtr` 2 MB; no scratchpad reader - `readMemory` returns nil). The only remaining
route to scratch-resident code is save-state blob parsing (format RE) or a DuckStation-side
debugger. Door stays open, not walkable from this harness.

**5. Verdict.** Every resident lever named so far is now closed by evidence: dispatcher store
(traced inert, s10), gate prologue (counters inert, s14), clock-writer store census (empty, s10),
script VM (pump inert, s15), beat/callback machine (poke silent, s15). The cutscene-clock pacer
lives outside every image and census the harness can reach. Feature #2 stays open under the
never-shelve ruling; remaining doors: DuckStation-side watchpoint RE on `0x80051568` in-episode
(the ship target; manual or debugger automation), PCSX-Redux state-format RE for a scratchpad
census, or new RE findings. No shipped-code change this session: diagnostics, routes and docs
only.

## Session 16 (2026-12-18): the episode is 502 frames, the clock race shortens it by a fixed 68, and the old "4000-frame cinematic" was a misread

**1. Episode-end semantics corrected.** The command-menu word `0x800F3896` reads `FFFF` while
closed and `1` while open; the beat-state `0x80095DD4` and episode-mode `0x8009C560` words never
reset after an episode ends (both hold `0002` forever in-episode and after). Sessions 14/15 read
their held `st=2 ep=2` as "cinematic in progress" and measured a 4000-frame window; the real
opening-battle Braver episode is 502 frames end-to-end from the confirm (control arm, three
reproductions, `work/qa_clockj0`, `qa_clockv2900`, `qa_clockv4400`). Every session-14/15 negative
result taken inside that window is still valid (the words were silent because nothing paces them),
but the window itself was wrong and the shots at +1500/+2500 show the command menu, not a
cutscene.

**2. The clock race is real, reproducible, and magnitude-saturated.** `tools/qa/probe_clock.lua`
(fork of probe_limcin; the chord replaced by a raw per-frame add to `0x80051568`, episode end
detected on the menu word): control +502 frames; K=50 and K=200 both +434 (three reproductions
each, `work/qa_clockj0/_50/_200`, `qa_clockv5700`, `qa_clockv7500`). The jump ends the episode
exactly 68 frames early at any magnitude - the signature of a fixed delta budget (~70 counts)
consumed at +1/frame by a post-episode transition wait, not of a rate-paced pacer. The cinematic
body itself is frame-paced: cin_100/cin_300 shots are byte-identical across arms. This matches the
Dec-17 CLOCKAMP data-poke on the longer episode class (f~4800 -> f~4424 at K=2, saturating at K=6,
`qa_clkamp_ctrl/_k2/_k6`): the lever works; the body does not care.

**3. Script-VM inertness extends to every slot.** `WZ=1` zeros the cursor+counter pair of all
three script-VM slots (`0x8015184C`, stride 4) every frame inside the episode window: +502,
byte-identical to control (`work/qa_clockwz`). Session 15's slot-0 result generalizes.

**4. DuckStation pad injection is dead for automation; Qt hotkeys are not.** RawInput pad keys
never reached the DuckStation window from any context tested (o2 background job and foreground
bash, PostMessage and global SendInput, with/without foreground steal - `work/bgprobe*.png` show
the cursor unmoved while an F10 screenshot of the same press cycle renders fine), while the F10
hotkey fires in every context. The title menu was reached once by RETURN taps during the credit
roll and then frozen on Continue for every later injection attempt. The DuckStation door for
feature #2 stays a user-playtest door, not an automation door.

**5. Interpreter watchpoint trace: the dispatcher store is the per-frame in-episode writer.**
The store census was empty because JIT cannot hold watchpoints inside an episode (handoff), and
the interpreter's clean 1590-frame opening-battle trace stopped just short of the episode.
`tools/qa/probe_clktrace.lua` (read+write breakpoints on `0x80051568`, writes per hit, reads
aggregated per frame; first two attempts burned their hit caps on a battle-start busy-wait
reader of ~2000 hits/frame at f17000) runs the interpreter over the window under `--debugger`
in 144 s per run (`work/qa_clktrace3/_4`): **every write hit is pc `0x8003D854`** - the boot-exe
dispatcher store edit 8 hooks - 2600 hits, one per frame, in-episode included (f18800+). Session
10's "dispatcher store never executes during an episode" was poke-based evidence and is void per
the handoff rule; the v1 site is resident and per-frame during episodes, and the v2 gate site
(0x800A1158, ~100 beat-driven calls around setup, zero in-cinematic per session 14) cannot host
a per-frame race. Readers are the dispatcher loop itself (`0x8003D82C`, `0x8003D85C`,
`0x8003D09C`, plus `0x8003CF20/CF88/CFE8/D034` around battle setup) - no episode-resident
consumer outside the EXE dispatcher showed up.

## Session 17 (2026-12-18): the dispatcher-phase guard is blind by phase; the EP word leaks from boot; the force knob proves the hook is resident

**1. The force knob hangs at boot, and that hang is the proof the hook is resident.** The force
shape (`--ffwd-amp-force`: ship cave bytes plus one `J` over the guard to the amplify label,
target verified in the packed image at CAVE+0x24) amplifies the cutscene clock +4 from frame 1:
the game idles at 0.2% CPU with an empty probe log - an early-game wait on the clock that +4
steps never satisfies. Two readings fall out of the single run: the hook and the cave are
resident and executing from boot (otherwise no +4 and no hang), and clock amplification is only
ever safe inside the episode window, so the force shape can never double as a ship-shape
discriminator.

**2. Ship-shape slope +1 with a proven-resident cave means the guard reads st != 2 at the store
phase.** The VBlank boundary probe reads 0002 every frame in-episode (and after, Session 16),
while the amplified path never runs (slope +1, 502-frame episode). With the cave executing, the
only consistent reading is that the beat-state word `0x80095DD4` is cleared before the dispatcher
store phase and set after it within each frame - the set site runs late in the main loop. Session
16's "never resets after an episode" is a boundary-phase observation and cannot see the
pre-clear window. No guard placed at the dispatcher (`0x8003D854`) can ever see the episode
flag; the guard-word choice is irrelevant at this phase.

**3. The EP-word guard hangs at boot too: EP is not episode-gated pre-episode.** `--ffwd-amp-ep`
(guard reads `0x8009C560`) idles the same way as the force shape: the episode-mode word already
holds 2 before any episode, so amplification fires outside the safe window. EP is unusable as a
guard word at any phase.

**4. Neither word has a static writer.** Exhaustive immediate census (sw/lw/addiu with imm
0x5DD4/0xC560, lui 0x8009/0x800A decompositions, page-carry forms) across the EXE and every
Disc 1 module tree: zero hits; a pointer-table scan for the two addresses as data words: zero
hits. Both words are written through runtime-formed pointers. Locating the set/clear sites needs
a dynamic trace the harness cannot take in-episode (handoff: hardware watchpoints and JIT are
mutually exclusive; the interpreter crawls on episode/restored states).

**5. Fixes shipped with this session.** A guard-word knob (`state_word` parameter on
`assemble_cave`/`patch_exe`, QA flag `--ffwd-amp-ep`) plus a real address bug the knob exposed:
load offsets >= 0x8000 sign-extend, so the lui must carry the extra page (0x8009C560 is
lui 0x800A + lhu -0x3AA0, not lui 0x8009 + lhu 0xC560). The mini-MIPS test caught it
(`test_guard_reads_the_configured_state_word`).

**6. Doors left open (never-shelve ruling).** (a) Hook at a post-set phase - VBlank handler
entry or a late main-loop site - with a register-safe cave (push/pop t8/t9 around the body,
restore before resume); (b) RE the episode body's pacing constant in BATTLE.X: a
behavior-changing lever with no window constraint, but a different QA contract than clock
amplification; (c) the DuckStation user-playtest door for window confirmation (Session 16 #4:
pad injection is dead there, F10 hotkeys are not).

## Session 18 (2026-12-18): the dispatcher decodes clean; the documented set-sites are stale; every static writer form is closed

1. **Dispatcher fully decoded** (`work/colorfix_tree_d1/SCUS_941.63`, LE-serialized image,
   capstone 5.0.7 with `CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN`; file offset = RAM - 0x80010000
   + 0x800): prologue saves s0/s1/ra; `s0 = 0x80051548` (8-slot callback table); clk+1 formed at
   `0x8003D84C` (`addiu`), stored at `0x8003D854` (the hook site); reload; loop over the 8 slots
   (`lw` slot, `beqz` skip, `jalr` slot, `s1 < 8`); epilogue. There is **no threshold table in the
   dispatcher** - the callbacks read clk themselves, so the pacing lever is the clk delta the
   callbacks see, consistent with the CLOCKKAMP K=2 result (fixed 68 saved on the 502-frame class).
2. **The documented set-sites `0x800144A0` / `0x800B3828` are stale for this image**: zero `jal`
   callers, zero data-word pointers, zero lui+addiu/ori formation pairs across the EXE and every
   Disc 1 module (decompressed). The handoff's addresses do not name this build's writer.
3. **The dispatcher itself has no static caller either**: zero `jal` targets, zero data pointers,
   zero formation pairs anywhere (EXE + modules). It is entered through a runtime-formed pointer
   (`jalr`), so caller discovery by static census is blocked - the same wall §3 records, now with
   positive evidence on both ends.
4. **Static-writer closure, strengthened and re-run correctly.** The Session 17 census silently
   scanned a nonexistent module-tree path (`work/arb_tree_d1`); the real trees are
   `work/atb_tree_d1` and the decompressed `work/*_dec.bin`. Re-run on the correct inputs: the
   immediate census (imm 0x5DD4/0xC560) is still zero; new forms closed this session:
   field-relative register-flow scan (`sw/sb/sh` with offset in {-8,-4,0,4} preceded within 8 words
   by `lui 0x8009`): 13 candidates, all disassembled, all false (generic copy loops, stride-0x108
   OR loops, halfword writes to the neighbouring 0x800967xx struct, `sh` to 0x80095DBC); and a
   pointer-global scan for data words in 0x80095D00-0x80095E00: zero. The beat struct
   (0x80095D80-0x80095DDC) is demonstrably live - EXE cluster 0x800354EC-0x800361F8 touches its
   fields - but st (0x80095DD4) is only ever reached as -8 from the 0x80095DDC base, and that base
   is passed as arg a2 to BATTLE.X `0x800A460C`, which disassembles to a UI-word writer
   (0x80163758/66/68), not to an st write. Conclusion stands in strengthened form: **st is written
   only through runtime-formed pointer chains**; a dynamic trace remains the only locator.
5. **Module image format**: the trees hold raw module files - 8-byte header + gzip
   (BATTLE.X header words 0x538AC = decompressed size); the decompressed copies live at
   `work/*_dec.bin` (`battle_x_dec.bin` = 342188 bytes). BATTLE.X RAM base 0x800A0000 anchored by
   the gate prologue `0xAFBF0034` at decompressed offset **0x1164** (the handoff's 0x800A1158 is
   off by eight). The module region at 0x800A0000 reads zero at f60 and f1500 on the opening route.
6. **Ship build leaks nothing after the episode, trivially**: `work/qa_ampship_ep` C-lines from
   f18776 on run +1/frame - the ship guard never fires anywhere (blind at the dispatcher phase),
   so the no-leak is vacuous. The leak question stays live for any future late-phase guard: st
   holds 2 after the episode (Session 16 VBlank reads), so `st == 2` alone is **not** a sufficient
   window; a late-phase hook needs an episode-active gate as well.
7. **Consistent phase model**: per frame = [main-loop head: clear st to 0] -> [dispatcher: store
   (guard sees 0), then callbacks: set st to 2] -> [VBlank: reads 2]. This is the only ordering
   consistent with the blind guard plus VBlank-2. It makes the setter one of the 8 callbacks:
   a runtime dump of the table (`tools/qa/probe_cbtbl.lua`, gated on a live battle clock) plus
   static disasm of each entry locates it, and a register-safe cave at the dispatcher's `jalr`
   (`0x8003D870`, ra := 0x8003D874 literal in the cave) would amplify exactly on the frames the
   setter runs, with no post-episode leak (the setter stops after the episode).

## Session 19 (2026-12-18): the harness stalls hook builds at f400-500 today; the phase model took a hit from an old flowing log

1. **New heartbeat probe** (`tools/qa/probe_pulse.lua`, `PL f%d` every 100 frames): the
 st-view diagnostic build (`work/qa_stview`, `--ffwd-amp --ffwd-amp-st`) logs PL f300, f400
 and then silence for 60 s; the ship-shape control build (`work/qa_ampship`) stalls at the
 same place **today**. The stall is therefore not diagnostic-build-specific.
2. **But runs of the same builds flowed before.** `work/qa_ampship_ep/log.txt` carries
 `C f18776/18786` lines (frames ~18.8k) from the same ship-shape build, and
 `work/qa_limcin1/2` reached f19400. Same route head in `work/qa_ampship_ep/_run.lua`
 (ROUTE_STEPS begins 3000/-, 6/circle, 1200/-, 6/up, ... identical to the current route
 file's head; its tail, truncated in the dump, carries ~40 extra 300-frame waits the current
 file lacks). The stall begins at f400-500, before the route's first input at f3006, so
 route inputs did not cause it. Prime suspect: harness/emulator revision drift since those
 runs (`tools/pcsx/pcsx-redux.main`, `emu.py`), not the patch. Unresolved; first item of the
 next-session plan.
3. **The old flowing log breaks the simple phase model.** Its C lines read
 `st=0002 ep=0002` at f18776-86 - the state word reads 2 at the on-frame phase *after* the
 episode window the old model called f17891-18393. Either the episode window was wrong, the
 word latches, or on-frame and dispatcher-phase reads genuinely differ. The guard-blind
 conclusion (Session 17) was measured at dispatcher phase only; the discriminator question
 must compare the cave's own tested value (st-view `gv` word, dispatcher phase) between
 battle and episode frames, not the probe's on-frame read.
4. **Static closure of the threshold door.** Loose scan (any `lw off 0x1568`, then any
 compare-vs-immediate within 8 words, over the Disc-1 EXE and all `work/*_dec.bin`): exactly
 two hits, both dispatcher-internal (0x8003CF20 loop exit, 0x8003D85C reload cmp). No module
 code compares the cutscene clock against an immediate threshold => the episode body does not
 pace on an immediate clk compare; patching such a threshold (the old door (b)) is closed.
5. `tools/qa/probe_cbtbl.lua` (callback-table dump gated on a plausible in-battle clk value)
 never fired in 700 s - consistent with the stall: battle init is never reached. Not a
 probe-logic bug on its own; re-run only after the stall is explained.
6. Probes added this session: `tools/qa/probe_stview.lua` (guard-tested value every 50
 frames from f1000), `tools/qa/probe_pulse.lua` (heartbeat), `tools/qa/probe_cbtbl.lua`
 (condition-gated table dump). Diagnostic build: `work/qa_stview` (both Disc sets, knobs
 `--ffwd-amp --ffwd-amp-st`); it boots clean (probe_ivt f300-400 in 1.8 s).

## Session 20 (2026-12-18): the f400-500 stall is the Session-17 di/ei pair - both words are
illegal MIPS; removing them fixes the hang and re-opens the real VBlank-clobber problem

1. **Root cause: the Session-17 "interrupt mask" is not valid MIPS.** capstone (MIPS32,
 little-endian - it needs the `CS_MODE_MIPS32` width flag or it silently decodes nothing)
 decodes the cave's old first word `DI = 0x4440003F` and its unmask `EI = 0x4440001F` as
 **UNDECODABLE**. The R3000A has no `di`/`ei` opcode - those are x86 mnemonics; MIPS masks
 interrupts via the CP0 status register. Executing `DI` as the cave's first instruction
 raised a CPU exception and hung every hooked build at its first dispatcher execution: the
 f400-500 stall IS the first cave execution, not harness/emulator drift. This also
 dissolves Session 17's "force knob hangs at boot = proof the hook is resident" reading -
 every Session-17 hooked build carries the same illegal `DI`, so that boot hang was the
 illegal instruction too, not clock amplification.
2. **Timeline confirms it.** Every flowing run (`qa_limcin1/2` Dec 17 18:49,
 `qa_ampship_ep` 04:42, `qa_ampship_clktrace` 04:48) predates Session 17's commit
 `5fd72be` (Dec 18 05:36); every stalled run (`qa_cr_hook*`, `qa_svx_hang`, `qa_pulse_*`,
 `qa_stview`) is post-`5fd72be`. Session 17 shipped di/ei, the cave move (v28) and the
 chord-gate drop (v29) together; only the illegal di/ei can hard-hang, and it is the first
 word the cave executes.
3. **Fix: the di/ei pair is removed** from `tools/ffwd_amp.py` (the `DI`/`EI` constants and
 their emits); the cave now opens with a valid `lui`. Verified with capstone: all four
 variants decode word-for-word with zero undecodable words - plain 68 B / 17 words,
 counters 84 B / 21, st_check 84 B / 21, force 72 B / 18, all inside the 128-byte claim -
 and the plain body is the intended guard -> amplify/skip shape. The cave move and
 chord-gate drop are kept, so an end-to-end rebuild that flows pins di/ei as the sole
 cause. Full project check green: 239 passed, 1 xfailed; ruff and mypy clean.
4. **The clobber test was validating a fiction; the clobber itself is real.** The mini MIPS
 interpreter special-cased the exact `0x4440003F`/`0x4440001F` words as mask/unmask ops and
 only clobbered `$t8` when `not masked`, so `test_interrupt_clobber_cannot_defeat_the_guard`
 could only pass by honoring words silicon rejects. That fiction is stripped (the
 interpreter now clobbers whenever `irq_clobbers` is set). But the clobber is
 hardware-observed (`qa_ampst2`: the guard-tested word read `8008FFFE` while st was
 `0002`), so removing the mask re-opens a real hole: VBlank can clobber `$t8` between the
 state `lhu` and the `bne`, and an in-episode guard then takes the skip path (no
 amplification). The test is now `xfail(strict=True)` with the open problem spelled out;
 `test_mask_covers_the_guard_window` (di/ei positions) is deleted.
5. **Open problem - the clobber, not the hang.** The hang is fixed, but the feature still
 cannot amplify in-episode until the guard window is protected by a VALID mechanism: a CP0
 interrupt mask (correct status-register sequence, not the fake di/ei) or a restructured
 guard that survives the VBlank entry. If st==2 at the dispatcher phase (Session 19 #3's
 open question), the clobber - not Session 17's blind guard - is what sends the episode
 down the skip path. Next harness step: rebuild a hooked build and run past f420; it should
 now flow, but will still take the skip path in-episode until the clobber is solved.

## Session 21 (2026-12-18): the guard-window clobber is deterministic and phase-locked; the
st-check gv word is the clobbered register, not the tested state - the phase view is void as built

1. **Matched A/B, same route and probes, 19400 frames.** Hooked st-view build
 (`work/qa_stview2`, post-di/ei-fix, `--ffwd-amp --ffwd-amp-st`) vs a matched hook-free control
 (`work/qa_ctl2`, same command minus the amp knobs), both `tools/qa/probe_limcin.lua` +
 `tools/qa/probe_stview.lua`, route `tools/routes/disc1-opening-battle.txt`. Battle at f17891,
 limit confirm at f18766 in both; `clk` identical at f18776 (`000047B2`) - the hook perturbs
 no timing.
2. **The control keeps the claim region dead at runtime:** the gv word `0x8004A77C` reads
 `00000000` at every sampled frame f1000..f19350. The v27/v28 census-clean gap is dead at
 runtime, confirmed.
3. **The hooked build's gv word is `8008FFFE` at all 369 samples, constant across every phase,
 pre-battle included.** The st_check store writes on every cave entry (so the cave executes per
 frame and its clock store lands - the C-line slope is the cave's skip path), but the stored
 value is the clobbered `$t8` every single time: VBlank lands inside the `lhu`..`bne` window at a
 phase-locked point every frame. The clobber is deterministic, not a rare race; `qa_ampst2`'s
 "tested word read 8008FFFE while st was 0002" was this every-entry clobber, not one observed
 interruption. The ship-shape in-episode slope +1 now has its whole explanation: the guard's
 tested value is clobbered to nonzero on every entry, so the skip path runs every frame and the
 episode never amplifies.
4. **The st_check/gv knob is void as the phase discriminator (plan item 3).** What it stores is
 the register after the clobber window, never `st-2`: it cannot answer "is st==2 at the
 dispatcher phase". A phase view needs the state halfword stored through a register the handler
 does not clobber, or stored before the window opens.
5. **Next door (plan item 2, unchanged but sharpened):** the fix must survive a clobber that
 lands at a deterministic phase every frame. Two candidate mechanisms remain: a CP0 status
 interrupt mask around the window (PS1: VBlank = IRQ0 per psx-spx; the mask sequence's own
 read-modify-write window must itself be clobber-safe, so the mask registers must be ones the
 handler preserves - an open question), or a guard restructure whose value register the handler
 does not clobber. The handler's clobber set is now the first census: `$t8` proven clobbered
 (value `0x8008FFFE`); `$t9` unproven either way (the clock reload's window may simply never
 overlap the VBlank point). Find the VBlank handler and census its clobbers, or mask via a
 known-safe register.

## Session 22 (2026-12-18): the f421 stall class is entirely stale pre-fix images; every current-toolchain shape flows in ~3 s

1. **Sequential matrix, idle host, 900-frame cap, `--shot-every 50`, per-image last shot.**
   Flow (900 frames in ~2.6 s, shots through f900): base release set, `qa_ctl2`, `qa_stview2`,
   `qa_cv1`, `qa_census`. Stall: `qa_ampship` (built Dec 18 04:54) and `qa_stview` (Dec 17):
   fast-zone shots land f50-f400 inside one second, then silence from f421 = the first
   dispatcher execution, the exact class Session 20 removed.
2. **Both stalling directories predate the di/ei fix (`87c243e`, Dec 18 12:36).** Their caves
   still carry the illegal `di`/`ei` words, so they hang at the first dispatcher execution. The
   Sessions 19-20 leftovers ("stview/ampship stall") and the census stall seen during a slow-host
   window were stale artifacts and host contention, not a live regression: census flows on the
   same matrix, and stview2 (pre-di/ei introduction) always flowed.
3. **Rebuilds with the current toolchain.** `--ffwd-amp` (`work/qa_ship_now`) and
   `--ffwd-amp --ffwd-amp-st` (`work/qa_stview_now`): 900 frames in 2.7 s / 3.2 s, shots through
   f900 (`work/mx_qa_ship_now`, `work/mx_qa_stview_now`). No live stall exists in the current
   toolchain; the item-3 st-view re-run has a flowing build in `qa_stview_now`.
4. **Cleanup.** `work/qa_ampship`, `work/qa_stview` and their `work/mx_*` run dirs deleted
   (proven stale, ~2.2 GB per set); every flowing set kept.
5. Handoff next-session item 1 is closed in both halves: post-fix ship shapes flow (`qa_ampfix`,
   `qa_ship_now`) and every stalling image on disk is identified pre-fix and deleted. The VBlank
   clobber (item 2) remains the feature's real blocker; its session records as Session 23+.

## Session 23 (2026-12-19): the guard-window "clobber" is the MIPS I load delay slot; the model fix lands and the emulator confirms slope +4
**1. The gv word re-diagnosis closes the Session 20/21 "VBlank handler clobbers $t8" reading.**
The cave guard's `addiu` rode the `lhu $t8`'s delay slot: on MIPS I - and in PCSX-Redux, which
models it - the instruction in a load's delay slot reads the OLD register, so the guard tested the
$t8 its own preceding `lui` had left (base 0x80090000). Minus 2 that is exactly `0x8008FFFE`,
Session 20/21's "handler value": the guard failed on every frame and the slope stayed +1. The
first in-episode frame's `gv=FFFFFFFE` is the pre-episode frame's healthy store of 0-2; every frame
after reads `gv=00000000` (the store of 2-2). The Session 21 clobber was never a handler landing
mid-window;
the fix is a nop in the delay slot so the addiu sees the loaded state word (hardware and
PCSX-Redux agree).
**2. The interpreter model now matches hardware.** `tools/tests/test_ffwd_amp.py`: a pending load
applies at the NEXT instruction's execution; the delay-slot instruction reads the old value; a
modeled handler clobber lands after writeback and cancels the pending result (kept as a defence
test for the v30 mask shape, re-labelled Session 24). Regression
`test_load_delay_slot_nop_keeps_the_guard_honest` pins that under a delay-slot-modeling machine the
shipped shape (nop under the lhu) still amplifies in every knob shape; the full amp suite passes.
**3. Emulator confirmation on the st-view build.** `work/qa_amp_st2` (knobs `--ffwd-amp --ffwd-amp-st
--ffwd-amp-nomask`) with `tools/qa/probe_ampdiag.lua`: per-frame clk/st/ent/gv inside the episode
window reads slope +4 (0x44A4 -> 0x44A8 per frame), `gv=00000000`, `ent=00000000` for the whole
window: guard healthy, cave resident, amplified store lands. Session 21's `ent=2/0x42` garbage
closes with the same root cause: the counter's `addiu` rode a load's delay slot and read the stale
register.
**4. But the episode does not terminate under amplification.** The +4 run (`work/st2_long`) held
`st=0002` at f21500 - 3507 episode frames against the ~502-frame slope-+1 episode of Session 16 -
with clk still climbing +4 (0x7B6C at f21500). Amplification executes; episode end never comes.
That is Session 24.

## Session 24 (2026-12-19): amplification is dead end-to-end - steps 2 and 4 hang episode termination through both the in-patch store and a lua poke
**The matrix.** Six runs, two steps, two write mechanisms, one hang each; the slope-+1 control
ends the episode at ~502 frames (Session 16):

| run | build | mechanism | net step | episode frames | outcome |
|---|---|---|---|---|---|
| `st2_diag`/`st2_long` | `qa_amp_st2` | in-patch store | +4 | 3507 | st stays 2, no end (f21500) |
| `st3_diag` | `qa_amp_st3` (AMPLIFY=2 probe) | in-patch store | +2 | 3007 | st stays 2, no end (f21000) |
| `poke3`, `poke1b` | `hookfree22` | lua poke `probe_pokeamp` K=3 | +4 | 3006+ | no EPISODE END (f21000) |
| `poke2` | `hookfree22` | lua poke K=1 | +2 | 3006 | no EPISODE END (f21000) |

**Reading.** Any step >= 2 prevents episode termination, whether the extra counts land mid-frame
from the cave store or at the frame boundary from a lua poke: the harness's write timing is not
the variable. The cinematic's pacing/event logic therefore consumes the clock word
`0x80051568` with a unit-step assumption - equality thresholds or slot-index arithmetic - and
skipping intermediate values skips the event or end trigger, hanging the episode forever. The
"clock amplification" lever as designed is empirically dead on this word; the AMPLIFY knob stays
in the build tree at 4 with this finding noted, unused by any ship shape.
**Lever pivot candidates (next session, cheapest first).**
1. **Episode-gated frame-body speedup.** During the episode window, run the game's frame body N
   times per real VBlank (patch the main-loop vsync wait so the dispatcher re-enters without an
   IRQ): every clock value is still visited, every event still fires, wall-clock is N x. RE
   target: the boot-exe main-loop vsync-wait site; gate on the same state word.
2. **Consumer-side RE.** Census every reader/comparison of `0x80051568` across EXE + BROM.X +
   BATTLE.X; find the equality/slot gates; patch comparisons to range form. High risk, many sites.
3. **Emulator-side speedhack** during the episode (not in-patch): contradicts the in-game-chord
   ruling unless the chord maps to something else; last resort.
**Harness notes from this session.** Probe `L.log` output lands in `<out>/log.txt`, not the
emulator stdout log; lua globals reach probes via `--var NAME=VALUE`, not the host environment;
PCSX-Redux's Lua is 5.1 (no `//` integer division). The limcin route reached the episode in every
session today - the interim "pad dead" reading was a grep-target error plus one truncated log
(`work/poke1/log.txt` holds 3007 P lines). The f400 cave reappearance during the exe-load phase
stays open and benign: the guard is healthy and the hook inert pre-episode.

## Session 25 (2026-12-19): the termination matrix watched a word that never resets; amplification does shorten the episode and the Session 24 verdict is void
**1. Detector fix.** The episode-end signal is the command-menu word `0x800F3896` (FFFF while the
menu is closed, ~1 while open; Session 16 item 1): the beat-state `0x80095DD4` and episode-mode
`0x8009C560` words hold `0002` forever in-episode AND after, so every Session-24 "st stays 2, no
end" line was reading a word that cannot end. `tools/qa/probe_epend.lua` windows the FFFF span and
logs its length; on the limcin route the control episode is 466 frames (`work/ep_qa_plain` and
`work/ep_hookfree22` agree exactly; Session 16's 502 was the same class on the `qa_clock` build).
**2. Retraction + re-measurement, same route and cap (20000 frames).**

| run | build | mechanism | net step | episode frames | vs control |
|---|---|---|---|---|---|
| `ep_qa_plain` | `work/qa_plain` (hook-free) | none | 0 | 466 | - |
| `ep_qa_amp_st2` | `work/qa_amp_st2` | in-patch store | +4 | 358 | -108 (-23%) |
| `ep_qa_amp_st3` | `work/qa_amp_st3` | in-patch store | +2 | 408 | -58 (-12%) |

Amplification SHORTENS the episode, roughly linearly (~28 frames per step); nothing hangs. The
Session-24 "unit-step equality/slot gate" inference is unsupported - the end trigger tolerates
skipped clock values. Session 24's matrix rows and pivot motivation stand retracted.
**3. The guard window is the whole battle, not the episode.** Because st never resets, the
`st==2` guard holds from first onset to battle end: the amp store fires on every clock tick after
onset (slope +4 observed past episode end in the Session-24 D lines). A ship shape must gate on an
episode-scoped predicate instead. Candidates: the menu word's FFFF window (probe-observable, but
the four-circle limit recipe notes an overlay-up episode class where it fails), or an EP-word
transition. RE the in-game episode-active predicate before any ship guard is chosen.
**4. Lever status.** amp = partial shortening (-23% at +4); the K-jump = fixed 68 frames early at
any magnitude (Session 16); a true skip still needs the frame-body N-per-VBlank shape (Session 24
pivot 1) or consumer-side RE (pivot 2). The never-shelve ruling stands; coverage must include
summons, not only limits.
**5. Harness (DS side, 2026-12-19).** The official auto-updater overwrote `tools/duckstation/`
in place after a user click on its popup; the QA fork (MCP server) is canonical at
`tools/duckstation-mcp/` and `dslaunch.py` now boots that tree, with readiness = the spawned pid
owning the GDB port LISTENING row (the port-only probe let the 2026-12-18 "cold" smoke drive a
days-old fork process; `AutoUpdaterDialog = false` in the shared settings.ini stops the popup).
True cold boot-to-battle on the fork tree: 154.4 s wall (menu 16.5 s, confirm 19.5 s, battle at
route cycle 3; `work/smoke_ds2/`).

## Session 26 (2026-12-19): the word census finds no episode-scoped RAM word; episode frames shift per run
**1. The census tool exists: `tools/qa/probe_epscope.lua`.** Per-frame log of clk, beat-state,
episode-mode, command-menu, mode, ent, amp and pad words, plus a bar poke at the first battle
frame and a shot hook (`--shot-every` + `EP_SHOT_LO`/`EP_SHOT_HI` env; shot names carry `.png`
so the driver's `.psx` and emu.py's `*.psx` -> png conversion line up). Two episode classes were
censused: the Braver limit episode (boot + `tools/routes/limcin_wcamp.txt`, window on menu
low-half FFFF, 466 frames) and the overlay-up limit episode (`work/qa_states/d3_junon.state`
resume + `tools/routes/route_ffwd_clock.txt`, recovered from `work/qa_ffwd_clock/_run.lua`,
window on menu `0x0036FFFF`, 329 frames - the overlay byte rides in the menu word's high half).
**2. Visual proof of the episode body.** 76 shots across the Braver window assembled to
`work/epsc2_lim/episode.mp4` (cv2 `mp4v`; the host has no ffmpeg/ffprobe, so `read` on video is
blocked) and a contact sheet `work/epsc2_lim/sheet.png`: fire magic -> slash sweep -> menu
overlay. The episode the words describe is the cinematic the eye sees.
**3. Negative result: no clean episode-scoped word among the censored set.** `st==2 && ep==2`
is contiguous 17994-20000 in the Braver run (episode end AND post-episode idle) and
2457-3875 in the Junon run (pre-episode battle idle AND episode): the conjunction tracks
"beat machine armed-or-playing", not the cinematic. The menu high byte is not a class
discriminator either (Braver windows read 0x00, 0x14, 0x6A across runs; the overlay class reads
0x36 only because its overlay stays up under the cinematic). Menu low-half FFFF alone
false-positives on 6-frame tap flashes. `mode==2` was exclusive inside one 655-frame window but
probe_limcin's whole history reads it as a battle-era gate; the readings contradict across runs.
**4. Episode frame offsets are NOT stable across runs.** The Braver episode sat at f17871 in one
run and f17373-18027 in another; the Junon route produced no encounter at all inside 7000 frames
in one run and a full episode in another, from the same state file. Any predicate or gate must be
derived per-run from words, never from fixed frame offsets, and A/B comparisons must re-run
control and lever arms back to back.
**5. Parse trap that bit this session:** the log's `f` field is decimal while every word field is
hex; a census script that hex-parses `f` yields silent nonsense windows (caught only because the
resulting spans were absurd). Sanity-check spans against a known window before trusting a census.

## Session 27 (2026-12-19): the in-hook menu-span predicate is implemented and model-verified; five model bugs had been hiding shape errors

The Session 26 pivot (predicate in the cave, flag on the first >=30-frame menu-closed span) is
implemented as `--ffwd-amp-menu`: 31 words inside the 128-byte claim, span word in the +128
slack, arm at SPAN_THRESHOLD=30 consecutive menu-closed frames (menu word low half == FFFF),
reset on any menu-visible frame, +4 store while armed. Model-verified: arms exactly at the
threshold frame, stays armed inside the episode, disarms on one visible-menu frame, and the
Junon overlay class (0x0036FFFF) arms on the low half.

Getting there exposed five model bugs, each now pinned by a test - the old suite passed with
all five live, so shape errors could survive to hardware: (1) taken-branch delay slots did not
execute, so any shape riding work into a delay slot mis-modelled; (2) `run()`'s 100-step cap
was cumulative across cave entries, so later frames "failed" at the cap; (3) `$0` held its init
sentinel, so the reset `sw $0` stored the sentinel into the span word; (4) slti/sltiu was
encoded REGIMM-style (op 0x01 + rt 0x0B + dest at bits 11-15), which corrupts the immediate
with the dest field - real encodings are opcode 0x0C (slti) / 0x0B (sltiu), I-format, dest in
the rt field; (5) the span store used `$t8` (the 0x8005 page) as its own value, so the store
base became the span value; `$v1` is the scratch. Checks after the last edit: test_ffwd_amp
22 passed, full suite 279 passed, ruff + mypy clean.

Not done and still the gating door: the DS A/B. Control vs menu-predicate builds, back to back,
limit class first (episode slope +4 in-episode, +1 outside, no stall/hang regression), then
summon class per the never-shelve ruling.

## Session 28 (2026-12-20): the hook stall was a harness false positive; the fixed gates and hybrid taps land the DS A/B: +4 amplification on hardware

The stall door closes as a harness artifact, not hook behavior. Two independent false-positive
classes fed it: (1) the old `menu_hand` gate (static frames + hand bands) passed on the SCEA logo
(logo glyphs land in the hand bands) and on the gray SONY panel (hand + static both pass), and
(2) the confirm launch check (`menu_hand is None`) passed on the logo fade, so "prologue done"
runs had never pressed New Game at all: the route replay then watched the credits roll. The
Session-19-era "hook builds stall at f400-500" and today's scratch arm sitting in credits forever
were both this, with the hook innocent in both.

Gate redesign, every band measured on the calibrated 2026-12-20 shots (`work/calib/`): the sword
blade is a thin bright diagonal at ~17% fill of its band while the SONY panel fills it at 83% and
black logo frames at 0.7%, so a fill-ratio gate separates title blade from flat-bright and empty
frames; the hand glove bands were re-measured (the 2026-12-17 bands sat ~.05 high, measured on a
mislabeled shot); the static-frame gate keeps rejecting scrolling credits; and the launch is
confirmed by the RAM mode word leaving the title's 0xAFAC, which a screenshot cannot do (movie and
credits both read hand None). `menu_hand` is now static AND sword AND hand; verified: title passes,
SONY/logo/credits/boot-logo probe all fail.

Tap injection split the remaining flakiness: Qt keyboard taps registered pad-word flips yet never
skipped the credits in a 150 s window, while MCP pad presses skipped them in calibration. `tap()`
now alternates an MCP press and a Qt tap per call (keys with no MCP pad equivalent, TAB the speed
hotkey, stay on Qt), so a whole-session-dead path still lands on the other; the gates retry around
taps, so one void tap costs a retry, not a run.

The A/B, same harness, same day, back to back, limit class: control arm episode 517 frames,
cutscene-clock slope delta 121 over a 2 s window, clock total 4513; hook arm (scratch cave +
menu-span predicate) episode 445 frames, slope delta 492, clock total 17372. The slope ratio
4.07 is the designed +4 amplifier measured on hardware, and the episode ends ~14% shorter in wall
frames. Both arms now flow identically through the prologue (menu ready +13 s, confirm launch,
ff-on, battle at ff-off ~+210 s), so the comparison is episode-to-episode, not flow-to-flow.

Checks after the last edit: full suite 289 passed, ruff + mypy clean. The gates, the launch check
and the tap alternation are pinned by tests in `tools/tests`. Remaining doors: summon-class
coverage per the never-shelve ruling, and the ship-shape decision (scratch cave vs predicate
build) riding on it.

## Session 29 (2026-12-20): summon coverage reaches the field from the user save; field movement input is the new wall
- The user's `saves/summon.mcr` is installed as the DuckStation memcard
  (`memcards/FF7-Shinra.mcd`), which is what makes Continue live; `ff7save.parse_save`
  confirms Cloud carries Bahamut (0x51) and Neo Bahamut (0x55) equipped. The five save
  zips in `saves/` carry no summon materia equipped, so the .mcr stays the summon source.
- The load path needed three fixes, each verified against real shots and unit tests:
  (1) Continue opens TWO slot screens with no fade between them - the mini panel
  (full-width blue top bar with white text) and the full "Please select a save file"
  screen, whose mid-frame flat panel blue made it read 'other'. `dssummon.load_save`
  is now a sequence state machine: slot-class taps circle; 'other' straight after a
  slot tap is the full screen and taps circle (cap 2); 'other' after the load fade
  (dark) is the field and ends the walk. (2) `dsscreen.scene` slot class = top bar
  blue+white with a black bottom band, OR mid-frame panel-blue fill > 60%; the old
  mid-frame band read both slot screens dark and a blue field interior passed the
  top-bar test alone. (3) `dssummon.run` gates on `ep.pad_alive` and fails fast with
  a "pad dead" marker; the run wrapper retries the whole DS session, because the
  whole-session-dead pad class (0x0 word for a session's life) remains.
- Both A/B arms (control disc and ffwd-amp scratch disc) now load the save and reach
  the field. The spawn is the No.5 Reactor catwalk (slot-preview text), indoors, so
  encounters cannot roll there at all.
- New wall: FIELD MOVEMENT DOES NOT HAPPEN. MCP-only 8 s UP and RIGHT holds - the
  path that lands menu taps in the same session - produce pixel-identical frames from
  the spawn; the Qt path is identical; the pad word `0x80062D78` reads 0x0000 during
  the holds while the pad_alive probe reads 0xAA8A. Menu-level buttons (START skips
  credits, circle confirms slots) land through both paths in the same session, so
  injection is not globally dead: the field-mode pad read either consumes a word
  other than `0x80062D78`, or this save spawns script-locked. `walk_to_battle`
  (600 s of four-direction cycling) therefore cannot reach a battle from this spawn
  by any budget.
- Doors, cheapest first: (a) hold UP via MCP and scan candidate halfwords around
  `0x80062D78` and the `0x800966xx` band for the bit flip (read-only, dynarec-safe);
  (b) if no word flips, a field circle hold against the menu word separates "input
  dead in field" from "movement word unknown"; (c) a user save spawning outdoors, or
  a field save state in an encounter zone. Do NOT re-walk the slot-screen/scene
  fixes: closed with shots and tests (`tools/tests/test_dsscreen.py`,
  `tools/tests/test_dssummon.py`).

## Session 30 (2026-12-20): trigger simplified L2+R2 -> L2 alone

User ruling: hold L2 only. Verified against the official PS1 manual
(secure.cdn.us.playstation.com/manuals/classic/games/final-fantasy-vii-manual-en.pdf):
L2 is N/A on the Battle screen and the Menu screen (Field: World-Map view switch
only), while R2 on the Battle screen toggles the target cursor - so R2 alone is
not unused in combat, and the old "L2/R2 unassigned in both field and battle"
note (Session 17, findings:2035) overstates R2. The cave's pad check is
`ANDI` + subtract against RAW_CHORD, so the change is one constant:
`tools/ffwd_skip.py` RAW_CHORD 0x0003 -> 0x0001 (L2, bit 0 of the decoded pad
halfword). L2+R2 still fires (the L2 bit is what the gate reads); R2 alone is
retail. All QA probes that held the chord now hold L2 only; live docs
(status, handoff, skill-gotchas) state L2. ffwd_amp (the current candidate) is
unchanged: it has been chordless since v29.

## Session 31 (2026-12-21): the shipped cave clobbered $gp - register 28 is not $k0

**Symptom (user report):** starting a new game (non-r07 set) appeared to freeze at the
first battle. Reproduced on DuckStation with `work/qa_freeze_repro.py`: the patched build
held MENU=0xFFFF for ~89 game-seconds (CLK 0x3685 -> 0x4b39) before the command menu
opened; the hook-free control showed MENU=0x0001 at the first poll after battle start.
CLK advanced at the same rate in both - a stall, not a hang.

**Root cause:** `tools/ffwd_amp.py` defined `K0 = 28` with the comment "the mask
sequence's scratch: caller-saved". Register 28 is **$gp** (callee-saved on MIPS o32);
$k0 is register 26. The cave clobbered $gp on every dispatcher call (menu read, and the
CP0 mask sequence in masked shapes). The original dispatcher never uses $gp, so callers
that left it live across the call broke in the battle intro. A red herring along the
way: a raw-sector slice of the disc exe (2352-byte sectors read as contiguous file
bytes) made the cave region look like live code - `iso.unpack` de-interleaves correctly
and the shipped exe was always exactly as designed.

**Fix:** `K0 = 26` (one constant). Rebuilt both sets: menu opens at the first poll on
set A (CLK 0x3630) and set B (CLK 0x360d), matching control. Gates: verify_kernel
1680/1680 x3, verify_final + verify_field_text green, 303 tests + ruff + mypy clean,
`dist/` regenerated, `check_release --roundtrip` 0 mismatches after the doc-table
refresh. Lesson for the census: register-number comments are claims too - verify
against the ABI, not the mnemonic the disassembler prints for the old constant.

## Session 32 (2026-12-21): the summon cast proves the feature end to end on DuckStation - L2 amplifies the Ifrit episode 4x, window closes with the episode

**1. The A/B, clean.** From the field savestate (slot 9, r07 build), `work/qa_state_arm.py`
walks the measured route into battle, casts Ifrit from the Sum submenu, and samples the
cutscene clock (ep.CLK) at 2 Hz for 15 s. Control (no L2): FFFF span open at window end,
27 polls, in-span delta 903, mean 33.4 frames/poll - retail rate. Treatment (L2 held from
cast-fire): FFFF span 10.7 s (19 polls), in-span delta 2544, mean 133.9 frames/poll -
**4.06x amplification**, then the deltas fall back to ~33 while L2 is still held, i.e.
the guard predicate closes with the episode and does not leak into normal battle. This
is the first measured amplification on a summon-class episode; the feature's coverage
now includes summons, not only limits.

**2. The driver bugs that hid it (all in `tools/qa/dssummon.py`).** (a) L2 held during
the submenu makes circle confirms void (3x 36-frame presses, measured) - L2 must go
down only once the cast has fired. (b) A 24-frame hold auto-repeats, moving the menu
hand two rows past the Sum band - nav uses 8-frame holds with glove-centroid feedback.
(c) Submenu confirms are flaky per press (up to 4 void, then a back-out to 0x0001,
then the cast); the loop retries 20 attempts x 4 rounds, nudging DOWN every third
attempt, and requires two consecutive 0xffff reads (a lone FFFF is a menu
transition). (d) The opening circle press is 24 frames; the settled-submenu confirm
needs 36 frames (600 ms).

**3. Not regressions.** `tools/tests/test_dslaunch.py` has two pre-existing failures
(`'NoneType' object has no attribute 'stdout'`, dsinput.py:49) that fail identically
with `dssummon.py` stashed; mypy's single error is the untracked
`tools/tests/test_install_save.py` import. 304 tests pass; ruff clean.

## Session 32 (2026-12-21): the MODE==1 seed gate was wrong - cold-boot casts never armed

The shipped amp-menu hook seeded its span countdown only on a menu-visible frame at
`MODE == 1`, on the Session-30 belief that the mode word flips 2 (load) -> 1 (interactive).
Measured on DuckStation cold boot (`work/qa_coldboot.py`, `work/mode_poll.py`): the mode
word reads **2 throughout a battle** - load, intro, and 40 s of interactive menu - and 0
in field/movie. The seed therefore never fired in battle; the span word decremented from
boot-zero into negative space (`0xf939`, -3175) and never armed, so cold-boot Limit casts
ran retail (~33 clock units per sample) despite L2 held (pad word `0x0001`) and `st == 2`.
Field-seeded savestate arms amplified because `MENU == 0, MODE == 1` on the field seeds
the span before the battle; cold boot has no field phase, so only that path ever worked.

Fix: one constant, `MODE_INTERACTIVE` 1 -> 2 in `tools/ffwd_amp.py` (safe: a load-phase
seed is decremented away by the long FFFF intro before any cast can follow). Pinning
test rewritten (`test_menu_field_mode_never_seeds`: mode 0 never seeds, mode 2 seeds).
Rebuilt both sets; cold boot now seeds at `0x7FFF`, arms after 30 closed frames, and
amplifies the Limit cinematic at ~4x (at-cast-fire deltas 124-136 vs ~33 retail,
`COLD-BOOT FFWD OK`). Gates: verify_kernel 1680/1680 x3 per set, verify_final,
verify_field_text, 312 tests, ruff, mypy, check_release --roundtrip 0 mismatches.

## Session 33 (2026-12-22): the scripted reactor battle disables Sum for every actor - cold-boot summons need a random encounter

Cold-boot summon A/B (`tools/qa/probe_summon_cold.py`, control arm, r07 Disc 1,
fresh `with_card.py` + `saves/summon.mcr` install) reaches the Rear Machine Gun
battle and walks the hand to Sum for all three actors; the confirm walk never
leaves `MENU == 0x0001` for any of them (`work/qa_bahamut_ab_ctrl3/log.txt`).
`attack_turn` cycling works (next actor's menu opens), so the block is the
battle script, not the driver: Sum is disabled battle-wide in the scripted
first battle, exactly as greyed in the screenshot. The earlier
`qa_summon_cold_ffwd` "cast" was a false positive - all 80 polls sat at
`0x0001` and the sampled deltas were normal battle clock.

Consequences: (1) the cold-boot reactor route cannot A/B a summon cast; the
proven summon A/B remains the field-savestate route (Session 32, 4.06x) and
cold-boot Limit casts (Session 32). (2) `cast_summon` now loops actors on the
walk's FFFF outcome (not the grey rendering, which does not discriminate),
passing un-castable actors with `attack_turn`; `_confirm_walk` extracted and
unit-tested. (3) Harness note: `dslaunch.launch` gates on the GDB server,
which never binds in this build (180 s, twice, while MCP binds); direct
spawns hit a fatal pre-logger "Error" dialog. `work/qa_state_arm_launch.py`
therefore spawns via `dslaunch.build_argv` and gates on MCP - but the
slot-1 state restore was not completed this session (MCP bind flaky across
spawns), so the savestate A/B re-run is still open. Do not re-walk the
reactor route for summons.

## Session 20 (2026-12-22): root cause found and fixed - MENU==0 is the episode; the menu dispatch now routes it to the closed path

**1. The summon amp was dead in the episode itself, not in the FFFF window.**
`tools/qa/probe_slot_cast.py --ffwd` on the patched `before_summon_modefix`
state (summon submenu open, Ifrit row) sampled the words every 0.25 s
through a cast: FFFF window amps (clk delta 87-120 per ~0.4 s sample,
span decrementing from 0x7FE1), but every ep=0x0003 frame held at retail
(delta 27) with `menu=0x0000 mode=0x0000 pad=0x0001 span` decrementing
through 0x7F47. L2 was held, the span was armed - the amp gate was simply
unreachable in the episode.

**2. Root cause: the dispatch conflated "menu word in visible range" with
"menu up".** The menu shape branched `MENU < 0x1C -> open` (seed/reseed);
the episode reads MENU=0x0000 (visible range, MODE=0), so every episode
frame took the open branch: retail +1, no span decrement, no pad gate.
Navigation reads nonzero values (1, 0x7, 0x18, 0x1B); hidden reads
0xFFFF. The state word cannot discriminate at the store phase
(Session 17: 0x80095DD4 is cleared before it) - the menu word itself is
the discriminator.

**3. Fix (`tools/ffwd_amp.py`, menu shape only):** MENU==0 joins
MENU>=0x1C on the closed path. The second SLTIU rides the first BEQ's
delay slot, the span load rides the second BEQ's - one extra word
(ship body 144 bytes, force 156; claim 160). Closed-path span
decrements during the episode keep it armed; the pad gate decides.
`test_menu_submenu_mode_1_seeds` updated to the new contract
(menu 0x0000 decrements, L2-held clock amps). The force shape keeps
the single-branch dispatch (its entry J skips dispatch entirely).

**4. Hardware A/B (2026-12-22, `work/qa_cavfix_ffwd/`):** cave installed
offline into the state (disc rebuild alone never reaches a state
captured on an older build - `patch_duckstate.py` lineage, multi-word
variant in the session), r07 Disc 1 rebuilt with
`--ffwd-amp --ffwd-amp-menu`. Result: FFFF window delta 87-120, then
ep=0x0003 menu=0x0000 mode=0x0000 frames delta=108 sustained for the
full 40 s sample (64 x 108, 12 x 120, span 0x7F3C -> 0x76D6, pad held).
**The summon amp fires end to end. Limits already fired via the FFFF
window; the episode-phase fix covers both.**

**5. Checks:** `pytest -q tools/tests psxkit/tests` 323 passed; ruff and
mypy clean. Doors left: cold-boot confirmation of the disc-carried cave
(mask=True shape; the state run used mask=False, same 144-byte body),
a user playtest of the L2 hold through a full summon, and release
packaging (xdelta) once the cold boot is confirmed.

## Session 21 (2026-12-22): both sets built; cold-boot battle acquisition is RNG-gated; ship bytes verified

**1. Both sets rebuilt with `--ffwd-amp --ffwd-amp-menu`.** Non-R07
(`archeology_ctb_chicago_color`) had never been rebuilt with the fix
(its on-disk build predated it). Byte check: both Disc 1 `.bin`s
contain the exact `assemble_cave(menu_check=True, mask=True)` 144
bytes at file offset 0x51688.

**2. Cold-boot summon attempts (R07, `probe_summon_cold --ffwd`):**
reactor route - load scene dark 60 s (slot 1 is a late-game save,
Cloud 54, not the No.5 Reactor save the route expects); overworld
route - 72 walk segments, zero encounters. Battle acquisition from
cold boot is random-encounter gated, not patch related. Both runs
exit 1 before any cast.

**3. Ship bytes (mask=True) verified via state restore instead:**
the 144-byte mask=True cave installed offline into
`before_summon_modefix.sav`, `probe_slot_cast --ffwd` on R07 Disc 1:
ep=0x0003 samples delta=108 (65), 120 (10), 124 (3), 168 (1) - all
amplified, zero retail. The only unproven path is a true cold boot
reaching a battle, blocked by the encounter RNG and the DS
15-minute movie crawl, not by the cave.

## Session 22 (2026-12-22): span runaway past zero - the "part sped up" report; floor hold at the arm level

**1. Root cause.** The closed path decremented the span word unconditionally.
A seeded span counted 0x7FFF down through 0 into 0xFFFFFFFF space; the arm
test (`SLTIU span, 0x7FE2`) then went false for ~28k frames. Hardware proof
(`work/qa_spanword.py`): span frozen at 0xef4d through a menu=0x0000 banner
wait (the hook does not run while the game idles on input), CLK retail
(d~21-24/0.25 s) with L2 held and PAD_WORD=0x0001. A cinematic starting from
such a span ran retail until the next menu seeded it - the user's "a part of
the animation is sped up, not the whole" (Ifrit). Both disc sets had
identical cave bytes, so both were affected.

**2. Fix (`tools/ffwd_amp.py`).** Floor hold: the closed path stores the span
unchanged when it is already at or below the arm level
(`SPAN_SEED - SPAN_THRESHOLD`); the arm test becomes equality with the floor
(`XORI` + `BNE`), since the countdown decrements by 1 from the seed and lands
there exactly. A never-seeded span sits at 0 (below the floor) and never arms;
a seeded span stays armed indefinitely. Body 39 words (156 B, force 168 B);
span word moved to +176, CAVE_LEN 176. Regression test
`test_menu_seeded_span_stays_armed_past_the_seed_count` (33k+ closed frames,
span pinned at the floor, every delta AMPLIFY).

**3. Hardware proof.** Savestates restore the cave bytes resident at save
time, so the new cave was written into RAM after restore
(`work/qa_newcave_cast.py`, before_summon_low_version, R07 Disc 1): landing
seeds 0x7FFF, banner phase counts to the floor 0x7FE1, CLK d=88-92 per
0.25 s from the first menu=0x0000 sample through FFFF/ep=0x0003 - the whole
cast amplified with L2 held.

**4. Checks:** both sets rebuilt (`--ffwd-amp --ffwd-amp-menu`); verify_kernel
1680/1680 x3 (R07), verify_final + verify_field_text green; 324 tests pass,
ruff + mypy clean. Doors left: user playtest needs a savestate saved on the
new build (or cold boot) to exercise the disc-carried cave; release
packaging (xdelta, 3rd-digit bump) once playtested.

## Session 23 (2026-12-22): cold boot verified - disc-carried cave amplifies a real limit

`dsmcp.boot_to_battle` (screenshot-gated credits skip + `set_speed`
acceleration) cold-booted R07 Disc 1 to the opening battle in 110 s
(menu 17 s, confirm 20 s). Limit test on the live disc-carried cave, no
RAM writes: span seeded 0x7FFF at menu open, floored at 0x7FE1 during
the cinematic; L2 held 16/16 episode samples amplified (CLK d=92/0.25 s
vs retail d=19), release drops to retail instantly. The non-R07 Disc 1
carries the byte-identical 156-byte cave at 0x51688.

## Session 33 (2026-12-22): 0x0018 EP gate + AMPLIFY 8 - hardware A/B via cave injection

Two user rulings (2026-12-22): (1) L2 must speed the animation while a menu
reads open (the cast's `MENU == 0x0018` confirm-pending phase reseeded the
span every frame, leaving only the `0xFFFF` tail amplified); (2) double the
factor, 4 -> 8. The cave now counts `0x0018` as closed when `EP_WORD == 2`
(an episode cast) and seeds only when `EP_WORD != 2` (enemy attack, which
keeps the Session-30 disarm). AMPLIFY is 8; the +220 span layout from the
floor-hold fix is unchanged.

Hardware proof, `tools/qa/probe_cave_inject.py` (new): savestates restore
the cave bytes of the build they were saved on, so the driver loads the
Disc 3 slot-1 summon state, verifies the site (retail store or existing J),
writes the current `assemble_cave(menu_check=True)` over the cave, then
fires the open summon submenu. Seed check: span `0x7FFF` on the first
visible-menu frame (MODE reads 1 on dispatcher frames in this state - the
earlier "MODE==0" reading was a pre-restore transient).

| phase | L2 held (ffwd) | no L2 (control) |
|---|---|---|
| `menu=0x0018 ep=0x0002` | delta 200 / 0.25 s poll | delta 25 |
| `menu=0xFFFF ep=0x0002` | delta 200 | delta 25 |
| `menu=0x0000 ep=0x0003` | delta 200 | delta 25 |

Span counts `0x7FEC -> 0x7FE1` mid-cast inside the `0x0018` phase and holds
at the floor in both runs; only the L2 run amplifies. The previously
suppressed confirm-pending phase amplifies from the first armed frame, and
the factor is 8x retail (200 vs 25). Disc 1's `ab_patch` state cannot reach
a Limit row (the row list is a battle-start snapshot; party bytes already
read `0xFF`), so the summon state is the `0x0018` discriminator.

**Checks:** both sets rebuilt (`--ffwd-amp --ffwd-amp-menu`); verify_kernel
1680/1680 x3 (R07), verify_final + verify_field_text green; 325 tests pass,
ruff + mypy clean. Doors left: release packaging (xdelta, 3rd-digit bump)
once the user playtests the new factor.

**Addendum (same day): completion at 8x is not demonstrated by this state.**
300 s ffwd run (`work/qa_inject_summon_complete`): still `menu=0x0000
ep=0x0003` at clk `0xbd76`, L2 hold expiring mid-run (frame-counted press,
emulator faster than realtime). 300 s retail control
(`work/qa_inject_summon_ctrl300`): still `menu=0x0000 ep=0x0002` at clk
`0x67c2` - retail is equally non-terminating here, so the slot-1 state
never completes a cast in either mode (the Circle fire may not launch the
summon, or the episode state is a long idle). No evidence of an 8x-specific
hang; completion at 8x remains unproven for any cast (Ifrit completion was
proven at 4x, Session 22, on a different state). Candidate residual bugs,
ranked: (1) a cast wait on a narrow clock window that 4x lands in and 8x
skips; (2) EP-gate dropout if `MENU == 0x0018` recurs with `EP_WORD == 3`
(the gate counts closed only on `== 2`) or a limit cast holds `0x0018` with
`EP_WORD != 2` - limit casts with the EP gate are untested on hardware (the
Disc 1 state cannot reach a Limit row).

## Session 34 (2026-12-22): disc-carried 8x cave proven from a cold boot (Limit); summon cold-boot blocked by card contents

A playtest reported neither the menu-open amp nor 8x. Checked the
discs first: the cave in all six rebuilt images is a full 220-byte
match of `ffwd_amp.assemble_cave(menu_check=True)` (first 32 bytes
were checked at build time; the EP gate and +8 step sit past byte 32).
So the disc build carries exactly the bytes the injection A/B
(Sessions 22/33) tested. The remaining suspects were a stale
artifact: the only published GitHub release is v1.6.5 (v1.6.6 was
prepped locally, never published), and any savestate saved on an
older build restores that build's cave bytes.

New driver `tools/qa/probe_limit_cold.py`: fresh boot (no save
state) -> `dsmcp.boot_to_battle` (credits START skip -> New Game ->
intro speedup -> route; battle in 110.9 s) -> party limit bars poked
to 0xFF -> `dssummon.cast_summon(summon=False)` with L2 held ->
completion-aware sampling (stop on MENU == 0x0001). Result on the
rebuilt R07 Disc 1, --ffwd: cast samples delta=216 per 0.25 s
(864/s = 8x retail) at menu=0xffff, ep=0x0002, span=0x7fe1,
pad=0x0001 (L2); CAST COMPLETE logged (menu reopens), the battle
then ends and the run falls to field mode at retail delta=27,
pad=0x0000 - an internal A/B in one run. The disc-carried 8x cave
with the EP gate works end to end for Limit casts; the cast
terminates. Menu-open amp on the disc follows from byte identity
with the injection build, where menu=0x0018 sampled delta=200.

The summon cold-boot (`probe_summon_cold.py --ffwd`, completion
window 180 s) never reached a battle: `dslaunch` Continue loads the
fork's Card1Path `tools/duckstation-mcp/memcards/epsxe000.mcr`,
whose slot 1 is a late-game save (Cloud lv54, Bahamut ZERO), not the
No.5 Reactor save the reactor walk expects. Harness/card issue,
not the cave. A summon completion run needs a card whose slot 1 is
a pre-battle field save with a summon-capable actor.

## Session 35 (2026-12-22): the clock lever is frame-gated - 8x clock is 18% wall time; menu-open is by design

User playtest of v1.6.6 (both sets): no speedup with a menu open, and
the amp "did not feel like 8x". Two distinct causes, measured with
`tools/qa/probe_menu_open.py` (disc-carried R07 Disc 1, fresh boot,
limit bars poked, L2 held from before the menu opens, sampled
between every confirm press):

1. **"Doesn't feel like 8x" is a hard ceiling of the clock lever.**
   Same cast, retail vs 8x: clock advanced 474 counts in 8.2 s
   retail (58/s, +1/frame) vs 2,952 counts in 6.7 s at 8x. The
   episode script steps at most once per VBlank: with the clock
   running 8x ahead the script still needs ~470 frames, so wall
   time improves only by the clock-waits it removes. AMPLIFY 4 -> 8
   is therefore nearly cosmetic in felt speed; only advancing the
   script multiple steps per frame (the old ffwd_skip target) would
   feel faster. Set A is byte-identical in the cave (all six bins
   verified), so this is not an R07-vs-A difference.
2. **Menu-open retail is by design for the interactive menu.**
   All 81 samples at menu=0x0001 (L2 held, ep=0x0002) run retail
   with span=0x7FFF: the visible menu reseeds every frame. The
   confirm walk goes 1 -> 0xffff directly on cold boots - 0x0018
   and 0x001a never sampled - so the 0x0018 EP gate is untested on
   a disc-carried cast (only by injection, where it held on
   ep==2). The ep==3 reseed variant remains unobserved on disc.

Summon cold-boot still blocked: `--walk pad` on epsxe000.mcr held
UP/RIGHT/LEFT 300 s without an encounter (Continue's slot is not
the documented pad spawn). A pre-battle field save with a
summon-capable actor is still needed for the disc-carried summon
completion test.

## Session 36 (2026-12-22): AMPLIFY reverted 8 -> 4; unpatched-build trap caught

- Session 35 measurement: 8x clock is only 18% faster wall time
  (4x derives ~16%). AMPLIFY reverted to 4 in `tools/ffwd_amp.py`;
  felt speed unchanged, half the clock-jump size for unit-step
  consumers. Both disc sets rebuilt with `--ffwd-amp --ffwd-amp-menu`;
  kernel 1680/1680 x3, verify_final + field text green, cave byte
  check in all six bins (SITE j -> 0x8004A700, amp addiu +3 present,
  +7 absent), cold-boot probe: cast deltas 116/152 vs retail 27,
  CAST COMPLETE.
- Trap: a rebuild without the `--ffwd-amp --ffwd-amp-menu` flags
  silently ships no amplifier (bin names lack the ffwd-amp suffix;
  probe ran retail). AGENTS.md already carries the flags; the probe
  is the arbiter, not the build log.
- The skip-frames question (driver advancing several steps per frame
  when behind) is documented, not started: `docs/ffwd-driver-skip-plan.md`.
