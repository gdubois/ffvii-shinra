# ffwd skip / animation RE — handoff (fresh-session entry point)

> **Read this first if you are picking up the "speed up / skip the limit-break & summon animation"
> investigation (feature #2, the L2 ffwd hold; L1+R1 until the 2026-12-15 playtest ruling, L2+R2 until 2026-12-20).** This document is the organized reference: the
> verdict, the complete dead-end evidence map, the address/structure map, the harness constraints,
> and the reproduction toolchain. It synthesizes; the raw chronological evidence lives in
> `docs/ffwd-re-findings.md` (the live RE record, ~3000 lines), the phase log in `docs/history.md`,
> and the shipped-build state in `docs/status.md`. Do not re-walk the dead ends in §3 — each is
> closed with hardware or static evidence.

> **2026-12-21 latest: Session 32 proves the feature end to end on DuckStation for summons:
> from the field savestate, the Ifrit cast amplifies 4.06x under L2 (in-span delta 2544 vs
> control 903) and returns to retail rate when the episode ends (findings Session 32). The
> trigger is L2 alone (Session 30), and the shipped cave's `$gp` clobber is fixed (Session 31).
> A fresh session picks up at `## Next-session plan (2026-12-21, after Session 32)` at the
> very bottom; read it before §3. Earlier pointers are superseded; their plans remain below
> as history.**

**State as of 2026-12-14 (commit `f735ca3`), superseded by a user ruling the same day:** the
RAM-lever investigation is closed — no safe RAM-resident mechanism exists and every candidate is
empirically dead on hardware. **But the feature is NEVER shelved: a user ruling (2026-12-14)
forbids shelving the animation speed-up / skip.** It stays an active work item. **2026-12-17: the
2026-12-15 pull reason (12-variant hang bisect) is confounded and dissolved** - the bisect ran 12
rebuilt images against one captured state, whose full-RAM restore overrode 11 of the 12 builds'
code. The cave site is now `0x80062390` (128-byte zero run between the 4-byte and record tables;
old sites were live data / credits-read), per-build screening is green across credits, battle,
limit, field and episode on `work/hooktest4`, and what remains unproven is the verdict path
end-to-end on a clean site plus a DuckStation playtest (history Session 9). **2026-12-15 (updated
same day): the code hook went live in both shipped sets and was pulled the same day** (hook
safety closure, §10) - `tools/ffwd_skip.py` edit 7 (boot-EXE dispatcher store `0x8003D854` ->
cave `0x8004B97C`, L2+R2 hold amplifies the cutscene clock K=2) was applied by `sac_atb` and
pinned like every other edit from that morning until the pull; `sac_atb`/`verify_final` no
longer apply or pin it, both sets rebuilt hook-free (the released v1.6.2 bytes), and the disc
stem lost "+ L2+R2 accel". Its first cold-boot QA found a
real contract bug in the cave (both exits left the reloaded clock value in `$v0`, but the body's
first instruction past the hook is `lw $v0, 0x1568($v0)`, which needs the delay slot's
`0x80050000` base; fixed by re-establishing it before the resume, regression test
`test_resume_leaves_v0_as_the_page_base`). The same QA's "cold-boot opening stall" was retracted:
the opening advances on the patched image; the missed battle window was frame-schedule drift on
an uncapped emulator, now driven speed-independently by `tools/qa/probe_opennav.lua` (START and
CIRCLE on alternating 600-frame beats). Session 5 hardened the cave: the D_ENT/D_GATE/D_TO
counters are removed because their region is live game string data at runtime (qa_nav1), and the
QA arena is bounded on this host: the opening is wall-clock paced (~470 guest frames per wall
second; credits persist past f300000, `work/qa_nav6_1`/`_0`; the stock base image behaves the
same, `work/qa_base_open`), and a saved state loaded on a rebuilt ROM carries the old code and
text pointers so scene-resume states idle instead of resuming (`work/qa_nav4_1`/`_0`): episode
QA must run on states captured from the image under test mid-episode - and the full-opening
route to such a moment is dead on this host (`work/qa_nav7`: credits at f800000, ~28 min wall).
Baseline observation from the same day: on a
pre-hook image, holding L1+R1 through a limit episode fast-forwards it natively (553 vs 2339
frames, `work/qa_chord1`/`qa_chord0`), so the shipped hook amplifies an already-responsive
lever. **2026-12-15 retest on the rebuilt image: that claim does not hold in the resumed limit
scene - the hooked store is dormant there and the native chord path is the live lever (section
8).** The go-forward is the §7 path -
the episode-end writer is now identified (BATRES.X `0x801B0964`, base `0x801B0000`; findings
"Session 2 (2026-12-14, continued)") **and its caller gate is mapped statically** (2026-12-15
session 3, findings "Session 3 (2026-12-15)": EXE mode-5 dispatch `0x80014710`-`0x8001471C` ->
`jalr` via `0x80014658` -> BATTLE.X gate `0x800A1158` -> static `jal 0x801B0000` at `0x800A172C`;
the writer's store base is a static `lui` immediate, and there is no RAM pointer store to trace),
so the EXE-side trigger is mapped too (2026-12-15 session 4, findings "Session 4 (2026-12-15)":
the C560 scene-phase handshake - BROM.X-owned phase words, condition-driven, no frame counter);
the remaining open question is the BATTLE.X-side per-frame episode pace under a legitimate recipe;
then decide the hook - **greenlit** rather than opt-in. The earlier
"register-resident step index" premise is corrected: the beat position is the RAM word
`0x80095EA8`, **dormant** in the tested recipe (findings "qa_beat verdict"). A hook is still not
shippable without hardware proof of safety (that verification bar stands; it is not a reason to
shelve).

---

## 1. The question, and the verdict

**Goal.** Let the player hold L2 in battle to fast-forward or skip the limit-break and summon
cutscene animations, with the damage numbers still shown and the battle resuming cleanly
afterward. **Coverage requirement (user, 2026-12-15): the solution must be usable for summons,
not only limit breaks.** Both classes are beat-driven episodes, but they are not the same scene
path: a QA pass that exercises only the four-circle limit recipe proves nothing about a summon
episode, and the retarget must land on a lever both classes share (or on a per-class gate that
the QA exercises for both). Originally designed as `tools/ffwd_port.py` "edit 5" (a 91-word cave at BATTLE.X
`0x800D152C` that pumps the battle clock 9× while the chord is held). Shelved 2026-12-10 when the
pump was never cleanly observed; the deep-RE push (2026-12-11 → 2026-12-14) then tried to find a
*safe* mechanism and closed every avenue.

**Verdict (superseded 2026-12-14; open question moved to §7).** The episode's wall-clock was
attributed to a frame-locked beat/display machine "whose step index is register-resident". That
premise is corrected: the beat position **is** a RAM word (`0x80095EA8`), but it is **dormant** in
the tested episode family — its start path never arms the beat loop — and this episode is paced
BATTLE.X-side. Every RAM-resident timer, accumulator and script state that was
candidate-identified runs **parallel** to the critical path: pumping it moves the counter and
leaves the episode byte-identical. The one RAM word that *is* on a shared path - the battle tick -
**desyncs the battle** when pumped. Conclusion for the shipped build: **no safe skip/accelerate
lever found yet**; the caller gate of the identified BATRES.X episode-end writer is mapped
statically (2026-12-15), and the EXE-side trigger is mapped too (session 4: the C560
scene-phase handshake is condition-driven - §7), so the open question is the BATTLE.X-side
per-frame episode pace (§7).

**What did ship (the real win).** v1.6.2 makes **limits and counters pause the battle clock** during
their animations (`tools/atb_port.py` edit 4, a 148-byte rewrite of the ATB pause-check at BATTLE.X
`0x32C0`). That kills the worst symptom — "limits and counters keep running for minutes" (the last
player-visible piece of CTB Wait Plus). The animation still plays; it just no longer drains the ATB
clock while it does. Unit-tested and pinned byte-for-byte in all six images by `verify_final`.

```mermaid
flowchart LR
    subgraph gated["Episode wall-clock — pacer (corrected 2026-12-14: BATTLE.X-side)"]
        BEAT["Beat / display machine<br/>RAM word 0x80095EA8, DORMANT in tested recipe<br/>pace lives BATTLE.X-side (0x800B37EC)"]
    end
    subgraph parallel["Run in PARALLEL — not the pacer"]
        VM["Script VM 0x800BCB1C<br/>blob f5 NN f4 · wait 0x8015184E"]
        TMR["Beat cluster 0x800F7F50-FA4<br/>sawtooth 0x800F7F04"]
        BLD["Builder accumulator 0x800D3544/46"]
    end
    subgraph separate["Separate subsystem"]
        TICK["Battle tick 0x800F39E4"]
    end
    BEAT ==>|"sets episode duration"| EP["Episode end / battle resume"]
    VM -.->|"race 18×, episode unchanged"| EP
    TMR -.->|"pump, episode unchanged"| EP
    BLD -.->|"pump, episode unchanged"| EP
    TICK ==>|"pump = battle DESYNC"| BL["Battle logic / ATB"]
```

---

## 2. The mental model — what actually paces the episode

Three subsystems are easy to confuse. Keep them separate:

1. **The beat/display machine (the pacer).** A boot-EXE dispatcher `0x8003D828` adds +1 per call to
   the cutscene clock `0x80051568` and fires the 8 callbacks in table `0x80051548`. The one live
   callback, `0x8001155C`, is a 5-state phase machine reading halfword `0x80095DD4` and
   jump-table-dispatching to per-phase handlers (one calls BATTLE.X `0x800D8D78`). This machine
   decides *when each beat ends*. Its beat position **is** a RAM word (`0x80095EA8`, gp+0x168; the
   "register-resident" claim is corrected 2026-12-14, findings "Beat machine decode") — but it is
   **dormant** in the tested episode family: the start path that arms the beat loop never runs
   there, so the word is not the skip-to-end write target either. The "stream pointer / repeat
   counter" story was the BATTLE.X display builder's, which is stateless per-frame output
   (dead-end #16).
   The BATTLE.X half was completed 2026-12-14: the "caller struct walk" is the party-member
   iteration (stride-`0x74` display structs `0x8015120C`, stride-`0xB9C` state structs `0x80151909`),
   and all five previously unmapped builder call sites are stateless per-frame emitters (§4.2;
   findings "Display-emitter map"; dead-end #16).

2. **The cutscene script VM (a parallel setup path).** A script interpreter at `0x800BCB1C` walks a
   data blob of `f5 NN f4` wait pairs (op `f5` = `0x800BD248` loads one duration byte into the wait
   counter `0x8015184E` + slot; op `f4` = `0x800BD29C` burns it down, moving the cursor `0x8015184C`
   + slot only at zero). Three script slots are driven. This VM is real, live and pumpable — but
   `qa_waitpump` proved that pinning its wait counter to 0 races the cursor ~18× while the episode
   window and 33/34 screenshots stay byte-identical. **The script arrives early and waits; the
   display keeps playing on the beat machine's clock.** It is not the wall-clock pacer, so
   patching the blob's `NN` duration bytes cannot help either (holds=0 is the extreme of
   compression).

3. **The battle tick (a separate clock — do not touch).** The ATB/battle accumulator `0x800F39E4`,
   accumulated behind the `bnez` gate on the current-actor word `0x800F39E0`, stored at
   `0x800A3864`. It is the battle's own clock, decoupled from the cutscene. `qa_ffwd_u` proved that
   pumping this one store runs the clock ~107/frame for ~120 frames, then the clock stops, the menu
   never reopens, and the battle ends in victory mid-fight. **Every variant that pumps this store is
   dead** (hold-to-skip, key-skip, any always-on clock multiplier).

The cutscene's *visuals* ride a per-frame **display-rebuild path**: a sprite-record array at
`0x800782F4–0x80078388` (~20-byte stride) plus the `0x80096xxx` sprite/GPU descriptor records
(stride `0x108`), rebuilt every frame during the episode. The writer reloads the array base from the
pointer variable `0x80062F24` on every write — **runtime-computed, never an immediate, never a static
pointer** (Findings 1–3 + container/deep sweeps). This is display *output*; it is driven by state not
reachable by any static reference scan.

---

## 3. Dead ends — DO NOT RE-INVESTIGATE

Every lever below is closed. The "why" column is the reason a fresh session should not spend an
emulator run or a Ghidra session re-opening it. Addresses are the injection point each test attacked.

| # | Lever | Address | Probe / evidence | Verdict | Why it's dead |
|---|-------|---------|------------------|---------|---------------|
| 1 | Battle-tick pump | `0x800F39E4` (store `0x800A3864`) | `qa_ffwd_u` | **DESYNC** | Clock runs ~107/f for ~120 f, then stops; menu never reopens; battle ends mid-fight. The 91/f store is not the only tick path. |
| 2 | Episode beat cluster | `0x800F7F50–FA4` | `qa_pump` vs `qa_pump_ctrl` | **PARALLEL** | Pump races ramps ~40–80 f ahead, yet cutscene 3576 / climax 4533 / resume 4862 byte-identical. Ramps ≈27% of episode; speedup contributes ~0%. |
| 3 | Episode-locked ramp | `0x800F1998` | `qa_pump_words` | **PASSIVE** | Pumps to +9/f and resets at resume, but reached 12634 while the episode still ended at 4533 — not a gate. |
| 4 | Global accumulator | `0x80062D18` (D18) | `qa_pump_words` | **GAME-OWNED** | Game rewrites it every frame (absolute store at `0x800462C8`); injected +8 is clobbered before the next sample. |
| 5 | Sawtooth beat-duration timer | `0x800F7F04/F1C/F2C/F44` | `qa_saw` | **PARALLEL** | Remaining countdown pinned to floor, elapsed races (1757/2973), episode byte-identical; feeds only intra-episode beat-reload schedule. |
| 6 | Episode-locked countdowns | 95-word sweep | `find_countdown.py` | **NONE** | Only DOWN bucket member is `0x800785D8`, a 4-event display word (modal step −31). No per-frame countdown gates the hold. |
| 7 | Static injection (built immediate) | array `0x800782F4` | Findings 1–2 + container sweep | **ZERO** | No built-immediate access lands in `0x80078000–0x8007dfff` across the boot exe or any of 14 decodable modules; 318 other files are non-code asset containers. |
| 8 | Static injection (base pointer) | array `0x800782F4` | Finding 3 | **ZERO** | No static/aligned pointer to the array in exe data, `.X` data, or the 2 MB RAM dump. Writer is runtime-computed. |
| 9 | Writer trace (hardware watchpoint) | `0x800782F4` | tracing characterization | **HARNESS-BLOCKED** | `--debugger` freezes ~f2200 (Junon); JIT reaches the episode but cannot watchpoint. The two halves live in mutually exclusive modes. |
| 10 | Early-out on delay helper | `0x8003D03C` (`slt`→`addiu $v0,$zero,0`) | `qa_earlyout*` | **INERT** | All three arms byte-identical (`t0=3414 consumed=true clk_end=0000453c`); the wait is not what paces the episode. |
| 11 | Display-builder accumulator pair | `0x800D3544/46` | `qa_ffwd_acc` | **DEAD-END TALLY** | Rate-matched pump doubles the climb (~2600 vs ~1500/f), lands and is read back, yet episode window moves zero frames and 44/44 screenshots byte-identical. Consumed by neither pacing nor display. |
| 12 | Script-VM wait counter | `0x8015184E` + slot | `qa_waitpump` | **PARALLEL** | Pinned to 0, cursor races ~18× (0x0c→0x5e in ~50 f vs ~900 f), episode window + 33/34 screenshots byte-identical. Display is frame-locked. |
| 13 | Script-blob duration bytes | blob `f5 NN f4` | implied by #12 | **NO PAYOFF** | holds=0 (#12) is the extreme of duration compression; a milder `NN` patch is a maneuver already shown ineffective. |
| 14 | Dispatcher / phase pump | `0x8003D828` / `0x8001155C` | mechanism ruling (disasm `0x80022BF0–DE0`) | **DISPLAY-SIDE** | Every dispatcher-written field is display/sub-phase (`gp+0x214` 0/1 toggle, `gp+0x94` 5-value cycle, `gp+0x2A8` wrapping byte); none is the episode beat position. |
| 15 | ffwd_amp dispatcher amplifier | cave on `0x8003D828` | `qa_ffwd_amp` + mechanism | **DEAD, PULLED** | Empirically no acceleration (limit never triggered in any arm); mechanistically amplifies exactly the dispatcher #14 condemns. Module stays committed as a record; build applies no edit 6. |
| 16 | Display-emitter caller chain | builder call sites `0x800BA3EC`/`0x800BA9C4`/`0x800BAC9C`/`0x800BB240`/`0x800C149C` | static map 2026-12-14 | **STATELESS EMITTERS** | All five mapped to per-frame member/sprite emitters reading current battle state and writing the display list at `[0x801517C0]+0x70` (chained via `[0x80163C74]`); none holds an episode step or frame counter. The BATTLE.X half of §7 is closed. |
| 17 | Beat-word force | `0x80095EA8` (gp+0x168) | `qa_beat` ctrl/f1/f3 | **DORMANT** | The word is RAM-resident but the beat loop never runs in the tested recipe: `delta` = 0 (the start path gated on `0x80062D7C` never arms it), state 2 dwells the whole episode, the state-3 exit ignores beat; EPEND 4864 + 44/44 shots identical across arms. The machine paces a different episode family. |
| 18 | Gate-handshake pump | `0x800F1990` / `0x800F8368` | aligned-word xref 2026-12-14 | **MIRROR** | `0x800F1990` is a mirror of `0x800F8368`: sync routine `0x800D90B0-0x800D90E8` re-stores the source on mismatch. The source has no direct-form writer in EXE or BATTLE.X (pointer-resident wall, same as #9/#17 path). No located word to pump. |

**Also closed (structural, no single injection point):** the writers' caller chain (drawer
`0x80026F44`, display driver `0x80044AC0`, state dispatcher `0x800212A8`, base-pointer setter
`0x80026B14`) is display *output* only — no frame counter to pump; the driver's `0x80062C04/06`
globals are clamp bounds, the current frame/position is register-resident (corrected 2026-12-14:
the phase machine's beat position is the RAM word `0x80095EA8`, findings "Beat machine decode";
dormant in the tested recipe - #17). The all-module sweep
found the boot exe's only episode-adjacent code is a display-side sprite-frame sequencer (slot
counter `0x80062D04` mod 64 over stride-96 slots at `0x8009AD40`) — no lever. The handler-level
decompilation (Ghidra, `work/qa_ffwd_clock/ffwd_phase2.java`) corroborates: episode progression
lives in the resettable 5-value sub-phase word, GP-relative struct fields and bounded resetting
display counters — all display-side.

---

## 4. Address & structure map (the RE knowledge base)

### 4.1 RAM map

| Address | What | Role in the investigation |
|---|---|---|
| `0x800F39E4` | battle tick accumulator | The battle clock. Pump = desync (§3 #1). Single copy in RAM. |
| `0x800F39E0` | current-actor word | Gates tick accumulation (`bnez` at `0x800A3840`); zero while no actor acts. |
| `0x800F39E8` | scene4 counter | +1/4 frames (15 fps). Ran continuously through the episode — not a per-episode clock. |
| `0x800F1998` | scene1 counter | +1/frame, battle scene. Passive (#3). |
| `0x80062D18` | global accumulator (D18) | +1/frame, runs past victory. Game-owned absolute write (#4). |
| `0x800F7F50–FA4` | episode beat cluster | Paired +2/−2 ramp counters + phase flags. Parallel (#2). |
| `0x800F49D0–EC`, `0x8009DCA4` | climax ramp | Late-phase effect accumulator, not the main driver. |
| `0x800F7F04/F1C/F2C/F44` | sawtooth beat-duration timer | Per-beat remaining/elapsed pairs, ~4 f/unit. Parallel (#5). |
| `0x800782F4–0x80078388` | sprite-record array | Display-rebuild target, ~20-byte stride. Rebuilt every frame during the episode. |
| `0x80096xxx` (stride `0x108`) | sprite/GPU descriptor records | The visible animation; rewritten per frame. |
| `0x80062F24` | display-array base pointer | Reloaded from here on every writer store — the runtime-computed base. |
| `0x80062C04/06` | clamp bounds | Display-driver globals; current frame/position is a register temporary. |
| `0x80062D04` / `0x80062D08` | sprite-sequencer slot counter / threshold | Boot-EXE display-side sequencer, mod 64. No lever. |
| `0x8009AD40` | 96-byte slot base | Indexed by the sequencer counter (`counter*96`). |
| `0x800F50AC` | dest struct base | Cluster `0x800F50B0–C` = its +4..+0x14 fields; +0x18 = `0xE6000000` VRAM tag. |
| `0x800965F8` / `0x80096604` | flags / `0xE1`-tagged pointer | Read-modify-write entity words (`0x80048630/0x800486B8`). |
| `0x80051568` | cutscene clock | Dispatcher +1/call; free-running, decoupled from animation. |
| `0x80051548–0x80051564` | 8-entry callback table | Fired by the dispatcher; only slot0 live in this state. |
| `0x80051534` | controller object | Vtable object; slot +0x14 = `set_callback` `0x8003D8A0`; +8 = registration handler. |
| `0x80095DD4` | 5-state sub-phase word | Read by callback `0x8001155C`; zeroed by 7 init sites, set at `0x800144A0`/`0x800B3828`. Episode-end (`2->4`) writer identified 2026-12-14: BATRES.X `0x801B0964` (`sh $t0, 0x5DD4($at)`, base `0x801B0000`), value from a stack slot; `==4` hands off to EXE `0x80022DE4`; cleanup `4->0` at `0x80022C34`. Caller gate mapped 2026-12-15: EXE mode-5 dispatch `0x80014710`-`0x8001471C` -> `jalr` (`0x80014658`) -> BATTLE.X gate `0x800A1158` -> static `jal 0x801B0000` at `0x800A172C`; the store base is a static `lui` immediate (`0x801B0960`), not a RAM pointer. The open question is the EXE-side trigger timing. |
| `0x80062D44` | boot-EXE gp base | Second gp struct, set at `0x80011140-44`; distinct from the phase machine's `0x80095D40`. |
| `0x80062E10-E18` | 8-slot beat-event ring | Index `gp+0xD4` mod 8, push `0x80014B54`, wrapper `0x80014BE4` (no static callers), reset `0x80014C64`. Irregular 1-11 f intervals: input-coupled. |
| `0x80062EA8` | episode-end countdown | 100 at episode end (`0x80024B48`/`0x80022EA8`), -3/frame. |
| `0x80062FF4` | rate word | -3 written with the countdown init (`0x80024B50`/`0x80022EC8`). |
| `0x800D3544/46` | builder accumulator pair | Halfwords `s7`/`fp`; read at entry / stored at exit of every `0x800D29D4` call. Dead-end (#11). |
| `0x8015184C` / `0x8015184E` | script cursor / wait counter (per slot) | Script VM state, 3 slots. Wait counter pumpable but parallel (#12). |
| `0x1F800020` / `0x1F800024` | script control block | Episode-active flag / blob-base pointer. Not main RAM; mapping unconfirmed. |
| `0x801A0000` | script-blob pointer table | 64 entries; blobs are coherent `f5 NN f4` scripts. |
| `0x80163C7C` | display-mode word (0-6) | Read by mode dispatcher `0x800B8438` (jump table `0x800A0614`). Battle display mode; not episode state. |
| `0x80163C74` | display-list chain head | Builder return stored here after every emitter call; feeds the next call's `a3`. |
| `0x8015120C` / `0x80151909` | member display / state structs | Stride `0x74` / `0xB9C`; the per-member walk arrays of the display emitters (findings "Display-emitter map"). |
| `0x800F3896` / `0x800F7DE8` / `0x800F7DAA` | menu / pause / mode words | Battle-state words the QA probes log every frame. |
| `0x8009C560` | C560 scene-phase handshake | Values 1=idle, 2=episode-end requested, 3=transient, 4=in progress. All writers mapped 2026-12-15 (findings "Session 4"): director, helper #2, BROM handler, gate tail. Condition-driven; not a pacing knob. |
| `0x800965EC` | C560 detail mirror | Written alongside C560 (0xC / 0xa / 3 / 2 paths of director block B). |
| `0x80095DDC` | director flags | bit29 / bit14 gate director block A (subphase drain spin). |
| `0x8009D274`-`D286` | episode snapshot block | Helper #1 fills from the member table, helper #2 writes back to BATTLE.X-side words, reset `0x80011BB4` zeroes. |
| `0x80071E28` | episode-end request word | Director block B switches on it; `==1` -> C560=2. Writer unresolved (pointer/memset suspected). |
| `0x800707BE` | episode-end pending | BROM handler reads it (`!=0` -> C560=2); director writes `[0x800707BE]=0` on bit29. |
| `0x8009D588` | reset flag | `$s6`; reset `0x80011BB4` sets it to 1. |

### 4.2 Code map

| Address | Module | Function |
|---|---|---|
| `0x80044AC0` | boot exe | Per-frame animation DISPLAY driver (reads source anim-def struct, writes dest `0x800F50AC`). Render callers only; advances nothing. |
| `0x8003D828` | boot exe | Beat dispatcher: +1 to clock `0x80051568`, fires 8 callbacks. |
| `0x8003D7D0` | boot exe | Init/reset: zeroes clock + callback table, registers dispatcher. |
| `0x8003D0F0` | boot exe | Registration thunk → controller object `[0x80051534]` slot +8. |
| `0x8003D8A0` | boot exe | `set_callback(index, fn)` vmethod (controller vtable +0x14); no direct `jal` reaches it. |
| `0x8001155C` | boot exe | Live callback: 5-state phase machine on `0x80095DD4`, jump table `0x80010000`. |
| `0x800144A0` | boot exe | State-word writer thunk (`*(u2*)(at+0x5DD4) = v0`). |
| `0x80022B5C` | boot exe | Phase-machine core (`gp=0x80095D40`); writes `0x80095DD4=0` at phase 5. |
| `0x8003D024` / `0x8003D03C` | boot exe | Delay helper (wait-on-clock loop) / early-out patch site. Inert (#10). |
| `0x80026C5C` | boot exe | Per-frame display writer (contains writers `0x80026E18/E28/E5C`). |
| `0x80026F44` | boot exe | Drawer: record-list renderer, 43 call sites. Advances nothing. |
| `0x800BCB1C` | boot exe | Script-VM step player (3 slots; dispatch table `0x800A0674`). |
| `0x800BD248` / `0x800BD29C` | boot exe | Op `f5` duration loader / op `f4` wait decrementer. |
| `0x800D29D4` | BATTLE.X | Per-frame display-list builder (prologue load `0x800D2A04/08`, epilogue store `0x800D3274`). Writes the list at `[0x801517C0]+0x70`, chained via `[0x80163C74]`. |
| `0x800BA360` | BATTLE.X | Generic record emitter (builder call `0x800BA3EC`): scratchpad `0x1F800320` descriptor -> builder; ~48 dispatch sites in `0x800B9568`. |
| `0x800B9568` | BATTLE.X | Sprite-record type dispatcher (table `0x800A065C`); called every frame from `0x800B8438`. |
| `0x800B8438` | BATTLE.X | Display-mode dispatcher: mode word `[0x80163C7C]`, absolute jump table `0x800A0614`. |
| `0x800B83C4` | BATTLE.X | Party-HUD gate; calls the member walks `0x800BA40C` (members 0-2) / `0x800BA4C8` (members 4..N+3). |
| `0x800BA598` / `0x800BB030` | BATTLE.X | Per-member renderers (three of the five builder call sites); flag-gated layers. |
| `0x800C14C0` -> `0x800C1394` | BATTLE.X | Per-member texture/palette setup -> builder call `0x800C149C`. |
| `0x800B7FDC` | BATTLE.X | Display driver; 17 call sites from scene functions `0x800B30E4`/`0x800B33A4`/`0x800B6D6C` (last reached from `0x800A3404`/`0x800A4B0C`). |
| `0x800D8D78` | BATTLE.X | State-2 handler (callback table[2], reached by `jal` from `0x800115AC`): gates on `[0x800F1990] == [0x800F8368]`; equal path `0x800D8E58` toggles `[0x800F1994]` per frame; unequal path does per-frame member-struct display work + `0x800D8B60`. |
| `0x800B37EC` | BATTLE.X | Episode START: byte 4 -> `0x80162094`, helper calls `0x800D8A78`/`0x800E15D8`/`0x800D9E0C`, then `sh 2, 0x80095DD4` - state 2 is entered from BATTLE.X. Ungated; its single caller `0x800B31A4` is the battle-scene init `0x800B30E4` (spin-wait `state==0` at `0x800B3190-C`), i.e. battle start, not the limit gate. |
| `0x80014B54` / `0x80014B70` / `0x80014BE4` / `0x80014C64` | boot exe | Ring push / table-base / wrapper / reset of the `0x80062E10` ring; wrapper has no static callers (pointer-table wall). |
| `0x80024B48` / `0x80022EA8` / `0x80024B50` / `0x80022EC8` | boot exe | Episode-end countdown set / rate -3 companions. |
| `0x80011140` | boot exe | Sets boot-EXE gp `0x80062D44` (second gp struct). |
| `0x800D8B60` / `0x800D8E58` | BATTLE.X | State-2 handler locals: mask-word writer (`0x800FF098`/`0x8010318C`) / equal-path blink toggle of `[0x800F1994]`. |
| `0x800A0000` | BATTLE.X | Module load base (gunzipped size `0x538AC`). |
| `0x80014658` | boot exe | Mode dispatch helper: segment-setup triple (`0x80014578`/`0x800145BC`/`0x80015CA0`), then `jalr` the fn passed in `$a1`; mode-5 arm calls it with the gate `0x800A1158` (built inline at `0x80014710`-`0x8001471C`), mode-3 arm with `0x800A00CC`. |
| `0x800A1158` | BATTLE.X | Episode-end gate (span to `0x800A1790`): segment-setup triple at `0x1700`-`0x1728` (handler `0x800A3354`), then `jal 0x801B0000` at `0x800A172C`. Scene-dispatcher cases `0x800D0DF0`/`0x800D0E10` also enter `0x801B0000` per-frame with member args. |
| `0x80090000` | BROM.X | Module base of the shared phase words (text to `0x800906CC`, data `0x80094078`, BSS = `0x80095xxx`/`0x8009C560`/`0x8009D2xx`). Owner of the phase-word band; writers are cross-module. |
| `0x800900CC` | BROM.X | Episode-end handler: spin subphase==0 -> reinit battle module -> C560=2/1. Caller pointer-resident (the last one in this subsystem). |
| `0x80011160` | boot exe | Trampoline: stack switch, `jal 0x80042990`, `jal` director, `break 0,1`. Task-style scene entry. |
| `0x80011C1C` | boot exe | Scene director: block A (flags `0x80095DDC`), block B (switch on `[0x80071E28]`), tail dispatch on the scene-status byte `$s3`=`$s0`-61. All C560 writer sites except the gate/BROM/helper-#2 ones. |
| `0x800111E4` | boot exe | Scene body (64 KiB frame; director calls `0x80011F70`/`0x80012090`): convergence loop `0x800146A4` - C560==2 -> zero subphase + episode-end gate path; ==4 -> drain + cleanup `0x800A00CC`. |
| `0x800119E4` / `0x80011AEC` / `0x80011BB4` / `0x800112E8` | boot exe | Director helpers: #1 snapshot sync (member table -> `D27A`-`D286`), #2 writeback (snapshot -> BATTLE.X-side words, C560<-`[D278]`), reset (zero snapshot), block-B companion. |

**Module bases:** boot exe `SCUS_941.63` loads `0x80010000` (text file offset `0x800`,
little-endian). BATTLE.X loads `0x800A0000`. BROM.X loads `0x80090000` (owner of the shared
phase-word band). The `0x800Dxxxx` trace PCs are BATTLE.X.

---

## 5. Harness constraints — what can and cannot be observed

These are the walls that shaped the investigation. They are measured facts, not opinions; re-testing
them burns emulator hours for nothing.

- **`--debugger` (interpreter) hard-freezes at ~f2200 on the Junon battle state** (`d3_junon`).
  This is Junon-specific, not general: Disc 1's opening-battle region traces fine under `--debugger`
  (`qa_ffwd_battletest`, 1590+ frames clean). But the opening battle has no limit cinematic, so it
  cannot trace the cutscene writer. The freeze is not avoidable by dropping watchpoints (the 0-wp
  run freezes too) and is not host contention (idle host, `qa_ffwd_rerun`/`qa_ffwd_nowp`).
- **JIT/dynarec reaches the episode but cannot set hardware watchpoints.** The two halves of the
  writer-trace requirement — reach the episode (~f3568), watchpoint a word there — live in mutually
  exclusive PCSX-Redux modes. This is the harness block behind §3 #9.
- **Watchpoint cost is per-hit, not per-register.** Per-frame watchpoints (e.g. GPU word
  `0x8009665C`) drop throughput to ~1.3 fps — the episode is never reached. Rare-address watchpoints
  (e.g. `0x800782F4`, quiet pre-episode) run at ~138 fps, near the 155 fps baseline.
- **Poke evidence is VOID.** PCSX-Redux's dynarec does not invalidate cached blocks against raw RAM
  pokes: a poked `jal` fires only when a block is retranslated, while original code keeps running
  from cached blocks. Every "site never executed" conclusion from pokes is void; **the only valid
  kind of hook evidence is a hook baked in at build time.**
- **Restored-state `--debugger` runs crawl, they do not hang.** A zero-watchpoint per-frame probe
  (`qa_ffwd_trace0b`) logs ~6 cutscene frames before a wall-clock timeout — cutscene frames run at
  tens of seconds each under `-interpreter` (battle frames idle). Dynamic per-frame RE to the holds
  is a days-long proposition. The frame-1 reserved-opcode crash in `qa_ffwd_trace0` was
  non-deterministic (a fragile restore+debugger interaction), not the cutscene.
- **`emu.py` forces the `-debugger -interpreter` pair with no passthrough**, so a bare
  `-interpreter -no-debugger` control cannot be run through the harness.
- **Forcing the episode-end word desyncs** (`qa_ep_skip`, 2026-12-14 session 2): writing state=4 ten
  frames into an episode makes the display freeze at 000C with the state stuck at 4 and the battle
  never resuming - the end sequence is machine-driven, so early termination is not a lever.
- **The state=4 store's base is not a RAM-resident absolute pointer** (`qa_ep_ptr`, 2026-12-14
  session 2): a word scan of `0x80000000-0x80200000` for `0x80095DD0..E0` at the transition frames
  returns zero hits; the base register is materialized through an untracked chain. Static encodings
  are exhausted: the full-module census (both discs, kseg0 + kseg1 alias, `lui`/`ori`/`addiu`/
  `move`/`addu` chains) finds 13 access sites, none storing 4; the only constant-materialization
  hits build `0x80095DDC` as an argument, not a store. **Superseded 2026-12-15:** the writer's base
  is the static `lui` immediate at `0x801B0960` (`0x80090000` + `0x5DD4`), confirmed live on the
  hit (`$at` = `0x80090000`); the `qa_ep_ptr` scan looked for a RAM-resident pointer word and so
  missed the lui form - the store is directly statically addressable.

**Practical consequence:** any future hook can only be verified **coarsely** — JIT-run screenshots and
save-state diffs of the `qa_limitrun3-5` limit scenario — never proven desync-safe by tracing. Given
the §3 #1 desync lesson, shipping an unverifiable cutscene-clock hook is not defensible.

---

## 6. Toolchain & reproduction

### 6.1 Committed vs ephemeral artifacts

**`work/` is fully gitignored** (`.gitignore:23`). Everything under `work/` — the boot exe, the
BATTLE.X raw pull, the 2 MB RAM dump, the QA states, every QA run's log/screenshots — is
**ephemeral**: present on this machine, absent from a fresh clone. What is committed (and therefore
survives) is:

- **Docs:** `docs/ffwd-re-findings.md` (chronological evidence), this handoff, `docs/history.md`
  (phase log), `docs/status.md` (shipped state + Open list).
- **QA probes:** `tools/qa/probe_ffwd_*.lua`, `probe_earlyout.lua`, `probe_limitpause.lua`,
  `probe_setlimit.lua`, and routes `tools/qa/route_ffwd*.txt`, `route_earlyout.txt`,
  `route_limitrun*.txt`. Plus `tools/qa/analyze_ffwd.py`.
- **Shelved modules (kept as records, applied by no build):** `tools/ffwd_port.py` (edit 5),
  `tools/ffwd_amp.py` (edit 6, pulled). Their unit tests stay committed:
  `tools/tests/test_ffwd_port.py`, `tools/tests/test_ffwd_amp.py`.
- **Disassembly helper:** `tools/psx_disasm.py` (+ `tools/tests/test_psx_disasm.py`).
- **Shipped ATB work:** `tools/atb_port.py`, `tools/cfgwait.py`, `tools/dmgcap.py`,
  `tools/sac_atb.py`.

### 6.2 Regenerating the ephemeral RE artifacts

| Artifact | Path (ephemeral) | How to regenerate |
|---|---|---|
| Boot exe (original) | `work/colorfix_tree_d1/SCUS_941.63.orig` | Extract from a Disc 1 image (`psxkit.iso` / the prepare pipeline); it is the PS-X EXE `tools/psx_disasm.py` and `tools/cfgwait.py` patch. |
| BATTLE.X raw pull | `work/ffwd_re_battle.bin` | Gunzip the BATTLE.X container (8-byte prefix, then one gzip member) from the disc; decode with `tools/psx_disasm.py --base 0x800A0000`. |
| 2 MB RAM dump | `work/qa_ffwd_ramdump/ram.bin` | `emu.py --state-out` on a d3_junon run (d @ ~f10). |
| QA states | `work/qa_states/d3_junon.state`, `save57_fully_prepared.mcd` | The user's endgame memory card; **recreate the state from a clean boot after any ISO change** (an older state carries old-build pointers — gotchas 2026-12-10). |
| Disc images | `archeology_ctb_chicago_color_r07/` (set B), `archeology_ctb_chicago_color/` (set A) | `python tools/prepare_inputs.py` then `tools/sac_atb.py` (see AGENTS.md / README "Reproducing the images"). Gitignored. |
| PCSX-Redux | `tools/pcsx/squashfs-root/usr/bin/pcsx-redux` | **Not in the repo** — fetch with the skill's `fetch_emu.py pcsx` (plus `pcsx psx-bios` for `tools/bios/scph*.bin`). |

### 6.3 Disassembly

- **`tools/psx_disasm.py`** — `<image> <ram_addr> [--len N] [--xrefs] [--base RAM]`. Auto-detects a
  PS-X EXE (load base + text offset from the header), takes a raw gunzipped image with `--base`, and
  `--xrefs` resolves `lui`(+`ori`/`addiu`)+memory pairs to absolute RAM addresses. Little-endian
  MIPS. This is the bulk tool; use Ghidra for decompile/xref.
- **Ghidra 12.2** at `C:\Ghidra` (WSL2 `/mnt/c/Ghidra`). **There is no JRE on the WSL side** — drive
  the Windows headless analyzer through interop: `cmd.exe /c C:\Ghidra\support\analyzeHeadless.bat
  ...` (the shell `support/analyzeHeadless` needs a WSL JRE, absent here). `cmd.exe` interop is
  confirmed. Precedent script: `work/qa_ffwd_clock/ffwd_phase2.java` (handler decompilation).
- **capstone 6.0.0** / **objdump** on the WSL side for scripted bulk disassembly.

### 6.4 QA harness (emu.py)

The skill harness is `.agents/skills/translate-retro-game/scripts/emu.py` (resolve the skill folder
with `python tools/skill.py`; note: on this Windows host the working interpreter is `python`, the
`python3` name is a broken WindowsApps alias). Interface:

```
python "<skill>/scripts/emu.py" "<disc .cue>" \
  --emu "<abs path to pcsx-redux>" \
  --out work/<run_dir> \
  --route tools/qa/route_ffwd_clock.txt \
  --state-in work/qa_states/d3_junon.state \
  --sav work/qa_states/save57_fully_prepared.mcd \
  --script tools/qa/probe_ffwd_acc.lua \
  --var PUMP=1 --var EP_LO=3600 --var EP_HI=4900 \
  --timeout 900 [--debugger] [--smoke]
```

- `--route` is the input timeline; `--script` is a Lua probe appended after the driver (repeatable);
  `--var NAME=LUA` sets a probe global before the scripts. `--emu` must be an **absolute** path
  (`emu.py` resolves a relative `--emu` against the skill's own directory). A route's idle line is
  `<frames> -`.
- **The legitimate-limit trigger (the "four-circle recipe"):** from the command menu, four circle
  presses 150 frames apart; the fourth confirms the limit (~f3568). Menu words: `0003` command-menu
  idle → `0001` LIMIT row selected → `0018`/`0000` submenu states → confirm → cinematic. During a
  limit episode the menu word never reaches `ffff` (the menu overlay stays up under the cinematic),
  so a menu-hold verdict alone cannot attribute a freeze. `route_ffwd_clock.txt` is this recipe
  minus the Start press, for the wide RAM diff. Probes additionally poke the LIMIT gauge bytes to
  `0xFF` and re-assert mode 2 (Wait).
- **A Start press is rejected as the skip key** (`qa_limitrun5`): it raises the engine's native
  Pause badge and stalls the episode (word pinned `0001`, pause pinned 1). A skip hook must not
  reuse the engine's Start path.
- **Recorded baseline for the d3_junon limit episode** (control runs): cutscene start ~F3576, climax
  ~F4533/4535, battle resume (EPEND) ~F4862/4864. Use these to check a run reproduced the episode.
- **Episode screenshots for byte-comparison:** probes capture `ep_f<frame>` PNGs every 30 frames;
  md5-compare control vs experiment over the episode window (the `qa_waitpump`/`qa_ffwd_acc`
  pattern). Real cutscene content (the limit energy-sphere over the battle HUD) confirms the
  comparison is not vacuous.

### 6.5 Build / gate commands

From the repo root (`python -X utf8` for anything that prints Japanese; use `python`, not `python3`,
on this host):

```
python tools/prepare_inputs.py                    # inputs -> work/sac, work/r06g
DMGCAP=32000 python tools/sac_atb.py --font --dat work/colorfix_r07_dats --members work/r07_ov --out archeology_ctb_chicago_color_r07
for N in 1 2 3; do python tools/verify_kernel.py "archeology_ctb_chicago_color_r07/*[Disc $N].bin" work/r07_dumps; done   # expect 1680/1680
python tools/verify_final.py && python tools/verify_field_text.py
python tools/check_release.py --roundtrip         # tables vs artifacts, deltas back to base
```

Check hook (per clone: `git config core.hooksPath tools/hooks`): docs-only commits run
`tools/check_release.py`; code commits run `pytest tools/tests psxkit/tests` + `ruff` + `mypy`. The
shelved ffwd modules' tests are part of `tools/tests` and stay green.

---

## 7. The only remaining path — and its risk

If a future session genuinely wants to revive the feature, this is the whole of what is left, and it
is **not a small job**:

**Target (revised 2026-12-14, findings "qa_beat verdict").** Not the phase machine's step index:
the beat word is RAM (`0x80095EA8`) but **dormant** in the tested recipe (§3 #17) - the EXE beat
loop paces a different episode family. The remaining path is the **BATTLE.X-side episode pace**:
identify the episode-end state=4 writer (identified 2026-12-14; its caller gate mapped 2026-12-15 -
see findings "Session 3"; the EXE-side trigger mapped session 4 - condition-driven C560 handshake,
no pacing knob; what remains is the BATTLE.X-side per-frame pace, watchpoint on `0x80095DD4` under
`--debugger` on the Disc 1 opening-battle recipe, which traces fine), and/or pump-test the
member-struct animation bytes `[0x801517C0]`+0x19/1A/1B the state-2 handler `0x800D8D78` feeds to
`0x80043F6C` - killed pre-flight 2026-12-14: `0x80043F6C` packs them into an RGB word for a
virtual color setter, not a counter - and the gate handshake `0x800F1990`/`0x800F8368`, also
killed pre-flight: `0x800F1990` is a mirror re-synced from `0x800F8368` (`0x800D90E0`), which has
no direct-form writer (§3 #18). The display output path stays closed (findings
"Display-emitter map"; §3 #16): output, not pacing.
**Watchpoint run 2026-12-14 (`qa_watch_d1`, findings "qa_watch_d1"):** the Disc-1 recipe
tolerates `--debugger` (24978 frames, no freeze - the Junon freeze is recipe-specific); the
state-word writers are enumerated (BIOS init, BSS clear, zero sites, thunk, battle start
`0x800B3828`), but the opening battle hosts **no episode** - no state=4 write to route end - and
the forced-limit recipe is a vanilla artifact (SAC base identical: UI yes, cinematic never). The
watchpoint is armed but recipe-less: an episode needs a legitimate limit (user save state or
progression). That is the named blocker.

**Why it is hard.**
- The candidate writers are **pointer-resident** — the episode-end state=4 store goes through a
  RAM-loaded pointer, so no static xref or address scan reaches it (Findings 1–3, container/deep
  sweeps, plus the 2026-12-14 thunk/`jal`/pointer word scans). Locating it needs a **hardware
  watchpoint** on `0x80095DD4` in a recipe that tolerates `--debugger` (Disc 1 opening battle), or
  **Ghidra pointer-provenance analysis** of the BATTLE.X episode code. Open-ended, uncertain payoff.
  **Superseded 2026-12-15 (twice):** the writer is located (BATRES.X `0x801B0964`), its store base
  is a static `lui` immediate, and the caller gate is mapped statically (EXE mode-5 dispatch ->
  `jalr` -> BATTLE.X `0x800A1158` -> `jal 0x801B0000`; findings "Session 3"). Session 4 then
  mapped the EXE-side trigger itself: the C560 scene-phase handshake (director / helpers / BROM
  handler / gate tail; findings "Session 4") is condition-driven - no frame counter, no pacing
  knob. What remains open-ended is the BATTLE.X-side per-frame episode pace under a legitimate
  recipe (blocker: no recipe), not pointer provenance and not the trigger.
- Poke evidence is void under dynarec (§5), so any lever found by poking can only be validated by a
  built image plus the coarse verification bar below.
- The hardware trace that would confirm the site was **harness-blocked** (§5): `--debugger`
  freezes pre-episode on Junon, JIT cannot watchpoint. Superseded 2026-12-14: the Disc-1 recipe
  tolerates `--debugger` (`qa_watch_d1` ran 24978 frames under the interpreter with a Lua write
  hook) - what blocks the trace now is the missing recipe, not the harness. The hook could only
  ever be checked **coarsely** (JIT screenshots + save-state diffs), never proven desync-safe by
  tracing.
- **Residual desync risk.** The §3 #1 lesson governs: a wrong guess desyncs the battle. Any hook that
  advances the cutscene clock must also keep the post-cinematic battle state (damage applied, actor
  positions, menu) consistent — the same hazard that shelved the key-skip family. A skip-to-end
  variant additionally must reconstruct the battle's post-state, which needs the same script RE.

**Verification bar before any build claim.** A legitimate limit episode (four-circle recipe on
d3_junon, control vs hooked, identical state/route/disc) must still **trigger, complete, hand back to
battle cleanly** (damage numbers shown, menu reopens, no victory mid-fight), with the episode
visibly shorter/faster. Anything less is the `qa_ffwd_u` failure mode.

**Disposition (user ruling 2026-12-14): do NOT shelve.** The user has ruled the animation speed-up /
skip is never shelvable and wants a solution found, so the deep-RE investment above is greenlit:
budget it as open-ended Ghidra pointer-provenance RE with a coarse-verification playtest gate, and
do not ship it as a patch feature without hardware proof it is desync-safe. The former "shelve"
recommendation is withdrawn; the dead-end evidence in §3 stands and must not be re-walked.

---

## 8. Chord QA retest (2026-12-15): no amplification; two earlier claims retracted

- Rebuilt image (L2+R2 chord, `tools/ffwd_skip.py` `RAW_CHORD 0x0300`) QA'd on d3_junon +
  save57 memstick with the four-circle limit recipe, `probe_chord.lua` CHORD=1 vs 0
  (`work/qa_chord_held` / `qa_chord_ctrl`): episode lengths identical (EP_START f2457,
  EP_END f3876 both arms) - no amplification. What the word trace (`qa_chord_held2`) does
  establish: pad word `0x80062D78` = `0x20032003` with bits 8/9 low (the pad override reaches
  the game's own pad word), state word `0x80095DD4` live (0002) through the episode, clk
  `0x80051568` advancing at retail rate (+6 per 10 f).
- RETRACTED (a): "the native chord path fast-forwards". `qa_chord1`'s held arm ends the episode
  at **state=0000** (EP_END f3010) while the control ends state=0004 (f3876): the L1+R1 escape
  chord ABORTS the episode in this class; the 553-vs-2339 gap is an abort, not a clean
  fast-forward. There is no demonstrated native accelerate lever here.
- RETRACTED (b): "the dispatcher store is dormant". The traced word `0x8003D854` = `0xAC221568`
  is the dispatcher's INSTRUCTION word - the encoding of `sw $v0, 0x1568($at)` at that address -
  constant by construction; reading it as a data "gate word" was a probe bug and proves nothing
  about execution. Whether the dispatcher (`0x8003D828`, +1 per call, store at `0x8003D854`)
  runs during this scene class is UNPROVEN: clk moves +0.6/frame, consistent with conditional
  dispatcher calls, but no execution trace exists.
- Open question (the re-scoped entry point): find what actually advances clk `0x80051568` during
  a limit episode - dispatchers, callers, and any other module's writers - and land the
  amplification on the live pacer. The §3 dead ends stand; the §7 verification bar and the
  2026-12-14 never-shelve ruling govern.
- Session 5 update (2026-12-15, findings §"Session 5"): the pacer question is answered - a writer
  census under `--debugger` (`work/qa_clkwrite_a`, state-in d3_cap3600) shows `0x8003D854`
  writing clk every frame of a beat episode (+1/frame, state 0002): the dispatcher store is the
  pacer and the hook's injection point. The patched byte is in shipped RAM (clean-boot probe reads
  `0x08012e5f` = `j 0x8004B97C` at that address). The chord-QA "no amplification" result is a
  stale-code artifact: that run restored a Dec-10 state, so the pre-hook code ran. What is missing
  is only the verification run: a mid-episode state captured on the image under test. Clean-boot
  capture is blocked on the opening credits (210k+ frames, no button skip; base-image control in
  flight to rule out a movie regression). Probes: `tools/qa/probe_navdiag.lua` (word/shot nav
  diagnostic), `tools/qa/probe_capture.lua` (nav taps -> encounter walk -> limit recipe ->
  mid-episode `L.save_state` + finish).
- **Coverage requirement (user, 2026-12-15): the solution must be usable for summons, not only
  limit breaks.** Both are beat-driven episodes but not the same scene path; QA must exercise a
  summon episode (command menu -> magic/summon from the endgame save) alongside the four-circle
  limit recipe before any proof claim.

---

## 9. Pointers / artifact index

- **`docs/ffwd-re-findings.md`** — the live RE record: full chronological evidence, disassembly
  listings, every probe's setup and result, the banner revision history. ~1900 lines.
- **`docs/history.md`** — the phase log; the ffwd entries are `qa_ffwd26` onward through
  `qa_ffwd accumulator pair pump` (2026-12-10 → 2026-12-14). Its TOC block at the top is the one
  maintained region.
- **`docs/status.md`** — shipped-build state; the Open section carries the full shelved-feature
  record and the resumption recipe.
- **`docs/skill-gotchas.md`** — PS1/ff7tools/emulator traps (incl. the dynarec poke-void and
  stale-state gotchas cited above).
- **Commits:** `f735ca3` (investigation CLOSED — every RAM lever empirically dead; v1.6.2 ships
  without it), `bd22ea3` (restart handoff), `d90a7b6` (ffwd_amp pull), `6daaeb8` (handler
  decompilation), the 2026-12-14 display-emitter map closeout (subject "ffwd RE:
  display-emitter map ..."), and the qa_beat verdict + pre-flight closeout (`f558b6d`, `fc62bc7`,
  `a14e8e4`; see `git log --oneline`).
- **Shelved modules (records, applied by no build):** `tools/ffwd_port.py`, `tools/ffwd_amp.py`,
  `tools/ffwd_skip.py` (edit 7 pulled 2026-12-15, §10; the module, its unit tests and the probe
  routes stay in tree as the record and the probe source).
- **Key probes:** `probe_beatforce.lua` (beat-word force, qa_beat), `probe_ffwd_acc.lua`
  (accumulator pump), `probe_ffwd_pump.lua` (cluster pump),
  `probe_ffwd_saw.lua` (sawtooth), `probe_earlyout.lua` (delay-helper early-out),
  `probe_ffwd_clock.lua` (wide RAM diff), `probe_limitpause.lua` (the shipped pause confirmation),
  `probe_ffwd_capture_trace.lua` (the writer trace). Routes: `route_ffwd_clock.txt`,
  `route_limitrun3/4/5.txt`, `route_earlyout.txt`.
## 10. Hook safety closure (2026-12-15): edit 7 pulled; the one door left

The §8 retraction left one question open: is the hook safe to ship at all? Answer on the QA
emulator: no. Twelve shapes of the dispatcher cave were run against the mid-episode restore
`work/qa_ffwd_capture/d3_cap3600.state` on PCSX-Redux (JIT; the shipped shape also under the
interpreter). Every shape that preserves the dispatcher's clock semantics (store `+1`, or
`+1+K` behind the L2+R2 gate) hangs inside the first post-restore frame; the survivors are only
the degenerate shapes that clobber the clock word on purpose (min/M2/M3) or the control that
never executes the cave. Stack-save shapes hang with net-zero register clobber; branchless
stackless shapes hang with `$v0` re-established at resume. No mechanism fell within budget.
Full variant table and reasoning: `docs/ffwd-re-findings.md` "Session 6: hook safety closure".

Ship decision (two facts, not one): (1) a hook that hangs the repo's own QA emulator on a legal
save-state load is a defect regardless of DuckStation tolerance; (2) the amplification was never
observed end-to-end through the code path - the chord QA image traced the retail site word
`0xAC221568`, i.e. carried no hook, so its "identical episode lengths" measured nothing (the
clock slope in the held arm was retail). The clock lever itself remains proven by direct poke
(`work/qa_clkamp_ctrl` vs `qa_clkamp_k2`: K=2 triples the clock-gated fraction, victory frames
byte-identical).

Therefore: **edit 7 pulled** - `sac_atb.py` no longer calls `ffwd_skip.patch_exe`,
`verify_final.py` no longer pins it, the disc stem lost "+ L2+R2 accel", both sets rebuilt
hook-free on the v1.6.2 stack (gates green; not byte-identical to the published record -
`sac_atb` builds are not byte-reproducible, skill gotchas), the v1.7.0 reservation lifted.
The skip/speed-up item stays open under the 2026-12-14 never-shelve ruling and must cover
summons, not only limits (user, 2026-12-15). The safety door is closed on PCSX-Redux as of
session 13 (2026-12-17): session 6's restore-hang was a stale-state confound - a state captured
on build X and restored on build Y runs X's RAM code (the state carries the EXE text) - and with
per-build capture the shipped load-free shape survives its own mid-episode restore clean. What
remains open is the functional door, not safety: the chord has never amplified a real
limit/summon cinematic and the harness cannot reach one (the LIMIT-row entry gate needs a bar
above 122, charging is +8/battle, and every saved zone is encounter-less). The doors left are a
DuckStation playtest in the user's environment (session 12's), a user save from an encounter-zone
battle with a high limit bar, or an RE pass over the BATTLE.X gate/charge code. The module, its
unit tests and the probe routes stay in tree.
**Session 14 (2026-12-17) closes the harness-reach door and the clock-race family.**
`tools/qa/probe_limcin.lua` pokes the party limit bars to 0xFF at the first battle frame and
reaches a real limit cinematic at boot-start (`st=2 ep=2`, chord held, 4000-frame window). On the
count-diagnostic build the gate-entry counter never moves past its ~100 beat-driven setup calls:
`0x800A1158` is not called while the cutscene plays, so the v2 hook is inert by counter evidence.
v1 (dispatcher store) was traced never executing in-episode, and the clock `0x80051568` writer is
not a resident store (DMA/scratch alias suspected) - every clock-race site is dead. The remaining
named resident site is the beat/callback machine `0x8001155C` (5-state phase machine, session 5)
as a beat-repetition hook; whether it ticks in-episode is unmeasured and needs a resident-side
counter (the ENT pattern), not a watchpoint. Full evidence: findings Session 14.
**Session 15 (2026-12-17) closes the last two resident doors without a build.** Script-VM pump
A/B on the opening-battle limit class (`tools/qa/probe_wcamp.lua` + route `limcin_wcamp.txt`):
zeroing the wait counter every frame inside the cinematic window is behaviour-identical to
control - the VM does not pace this class. st-poke (`tools/qa/probe_stpoke.lua`): forcing the
beat state word `0x80095DD4` to 0 mid-cinematic holds with zero reaction across words and
screen - the beat/callback machine `0x8001155C` does not tick in-episode, so session 14's
EXE-side ENT-counter build is unnecessary. The scratchpad/IRAM census is harness-unreachable
(PCSX-Redux Lua exposes main RAM only; skill gotchas). The cutscene-clock pacer is therefore
outside every resident image and census the harness can reach; remaining doors: DuckStation-side
watchpoint RE on `0x80051568` in-episode, or PCSX-Redux save-state-format RE for a scratchpad
census. Full evidence: findings Session 15.
**Session 17 (2026-12-18) kills the dispatcher-phase guard class; the phase question replaces the
word question.** The force knob (`--ffwd-amp-force`, guard bypassed) hangs the game at boot at
0.2% CPU with the cave verified resident in the packed image: the hook executes from boot, and
clock amplification is only safe inside the episode window. The ship shape, cave proven resident,
still runs slope +1 through the 502-frame episode while VBlank reads 0002: the beat-state word is
cleared before the dispatcher store phase and set after it per frame, so no guard at
0x8003D854 can see the episode flag. The EP-word guard (`--ffwd-amp-ep`) hangs at boot the same
way (EP holds 2 pre-episode). No static writer or pointer table exists for either word (exhaustive
immediate census + data scan across EXE and all Disc 1 module trees). Remaining doors: a hook at
a post-set phase (VBlank handler entry or late main-loop site, register-safe cave), a BATTLE.X
episode-pacing-constant RE (behavior-changing lever, no window constraint), or the DuckStation
playtest door. Session 16's interpreter trace stands: the dispatcher store is the per-frame
in-episode writer; it is simply the wrong phase for a guard. Full evidence: findings Session 17.

**Session 20 (2026-12-18) root-causes and fixes the f400-500 stall; the VBlank clobber is the real
blocker.** The Session-17 "interrupt mask" di/ei pair (0x4440003F / 0x4440001F) is not valid MIPS:
capstone decodes both UNDECODABLE (the R3000A has no di/ei opcode - those are x86 mnemonics; MIPS
masks interrupts via the CP0 status register), so executing `DI` as the cave's first instruction
raised a CPU exception and hung every hooked build at its first dispatcher execution. Timeline
confirms it: every flowing run (`qa_limcin1/2`, `qa_ampship_ep`, `qa_ampship_clktrace`) predates
Session 17's commit `5fd72be`; every stalled run (`qa_cr_hook*`, `qa_svx_hang`, `qa_pulse_*`,
`qa_stview`) is post it. The di/ei pair is removed - the cave now opens with a valid `lui` and all
four variants decode word-for-word with zero undecodable words (plain body 68 B / 17 words). The
hang is fixed, but the feature still cannot amplify in-episode: the VBlank handler clobbers `$t8`
in the guard's `lhu`..`bne` window (qa_ampst2: tested word read 8008FFFE while st was 0002), and
the removed mask was an invalid attempt to stop that. A valid CP0 mask or a restructured guard is
the next door. The mini-interpreter's clobber test was validating the fake mask words and is now
xfail(strict) with the real problem spelled out. Full evidence: findings Session 20.

## Next-session plan (2026-12-18, after findings Session 22)

Read findings §Session 19-21 first (all appended 2026-12-18). Session 20 root-caused and fixed the
f400-500 stall - the Session-19 plan's item 1 is closed - and opened the real blocker, the VBlank
clobber. Session 21 ran item 3's discriminator on a post-fix build and voided its gv view while
proving the clobber deterministic and phase-locked. Then, in order:

1. **DONE (2026-12-18): the hang fix is confirmed end-to-end.** Fresh ship-shape build
   (`sac_atb --font --dat work/colorfix_r07_dats --ffwd-amp`, `work/qa_ampfix`, all disc gates
   green) + the heartbeat probe (`tools/qa/probe_pulse.lua`, route `disc1-opening-battle.txt`,
   FRAMES=2000, `work/qa_ampfix_pulse`): `PL f100` through `PL f2000`, exit 0 - the f400-500
   stall is gone and di/ei is pinned as its sole cause; the cave move (v28) and chord-gate drop
   (v29) are not implicated (the stall-branch bisect never fired).
   **Session 22 closes the tail:** the only directories still stalling on the 900-frame matrix
   (`qa_ampship` Dec 18 04:54, `qa_stview` Dec 17) predate `87c243e` and are deleted; ship and
   st-view shapes rebuilt with current tools (`qa_ship_now`, `qa_stview_now`) flow 900 frames in
   ~3 s, so no stale image remains on disk to re-confuse a future session.
2. **Solve the VBlank clobber - the feature's real blocker.** The guard window (`lhu $t8` ->
   `bne $t8`) is clobbered when the VBlank handler lands mid-window (qa_ampst2: tested word read
   8008FFFE while st was 0002), so an in-episode guard takes the skip path and the episode never
   amplifies. The removed di/ei pair was an INVALID attempt to mask this (both words illegal
   MIPS). A valid fix is a CP0 interrupt mask (correct status-register sequence around the
   window) or a guard restructure that survives VBlank entry. Until this lands the feature cannot
   amplify in-episode regardless of the phase answer in item 3. **Session 21 sharpens this:** the
   clobber is deterministic and phase-locked - the gv word is the clobbered `$t8` on all 369
   samples while a matched hook-free control reads 0 (findings Session 21 #3) - so the guard
   window loses on every frame, not occasionally; the first census is the VBlank handler's
   clobber set (`$t8` proven, value `0x8008FFFE`; `$t9` unproven either way).
3. **Get the phase discriminator.** RUN 2026-12-18, VOID AS BUILT (Session 21 #4): the gv word
   is the clobbered register after the window, never `st-2`, so it cannot answer the phase
   question; re-run only after item 2's fix lands and the knob stores a handler-safe register
   (or stores before the window opens). Original plan, kept for that re-run: run
   `tools/qa/probe_stview.lua` on the st-view build
   (`--ffwd-amp --ffwd-amp-st`; cave stores its own guard-tested value at `0x8004A77C` per
   dispatcher entry; flowing build on disk: `work/qa_stview_now`, Session 22). The gv word is the
   dispatcher-phase value; compare gv at battle frames vs
   episode frames vs post-episode. That comparison - not the probe's on-frame read of
   `0x80095DD4` (Session 19 #3 shows on-frame and dispatcher-phase can differ) - is the
   discriminator. Note the clobber (item 2) can itself perturb gv, so treat item 2's fix as the
   confound control. This resolves Session 17's "guard is blind" vs Session 19 #3's "st reads
   0002 at the on-frame phase".
4. **If gv differs between phases:** parameterize the guard offset (replace the `STATE_EPISODE`
   constant in `tools/ffwd_amp.py` with a knob, e.g. `--ffwd-amp-stval N`; mini-MIPS machine in
   `tools/tests/test_ffwd_amp.py` already covers lui/lw/lhu/sw/addiu/bne/j, add a test for the
   new offset), rebuild both sets, verify slope +1+K in-episode and +1 outside, THEN the full
   safety suite (mid-episode restore on PCSX-Redux; the DuckStation user-playtest door for window
   confirmation) before anything ships.
5. **If gv is the same in every phase:** next discriminators, cheapest first: callback-table slot
   contents at dispatcher phase (re-run `tools/qa/probe_cbtbl.lua` with its clk gate relaxed to a
   heartbeat from f3000 instead of a RAM condition); the suspected scratch alias word census
   (`work/clk_alias_census.py`, Session 10); or a windowless shape with an explicit leak analysis.
   Do NOT re-walk §3 dead ends; poke evidence is void on dynarec.
6. Record results as findings Session 23+ and refresh the state line at the top of this file
   (Sessions 21-22 already recorded).
   The never-shelve ruling (2026-12-14) stands and coverage must include summons, not only
   limits.

## Next-session plan (2026-12-19, after findings Sessions 23-24)

> Premise update: the "amplification is dead end-to-end" paragraph below was retracted by
> Session 25 (the matrix watched a word that never resets; with the menu-word detector the
> +4/+2 arms end at 358/408 frames vs 466 control). The pivot list below still stands, minus
> the "do NOT rebuild an AMPLIFY>1 ship shape" line - amp works, partially.

Read findings §Session 23-24 first. Closed since the last plan: the Session-20/21 "VBlank
clobber" was the MIPS I load delay slot (model fixed in `tools/tests/test_ffwd_amp.py`,
`test_load_delay_slot` regression; st-view build emulator-verifies slope +4 with `gv=0`), and the
clock-amplification lever is dead end-to-end: net steps +2 and +4 hang episode termination
(3000+ episode frames vs the ~502-frame slope-+1 episode) through BOTH the in-patch cave store and
a frame-boundary lua poke (`tools/qa/probe_pokeamp.lua`), so write timing is not the variable -
the cinematic consumes `0x80051568` with unit-step assumptions (equality/slot gating). Do NOT
rebuild an AMPLIFY>1 ship shape; it cannot terminate.

Then, in order:

1. **Lever pivot decision, cheapest evidence first: episode-gated frame-body speedup.** The one
   mechanism that preserves unit-step semantics (every clock value visited, every event fires) and
   still gives wall-clock speedup: during the episode window, run the game's frame body N times per
   real VBlank. RE target: the boot-exe main-loop vsync wait (the site that blocks until the VBlank
   IRQ flag), gated on the same state word `0x80095DD4 == 2`. Evidence to collect before building:
   static locate of the wait loop in the EXE (IRQ-poll or CP0-compare shape), and a lua poke test
   of the hypothesis "extra frame bodies per vsync accelerate the cinematic without skipping
   events" - simulate by poking the frame-body entry counter? Not directly pokable; instead verify
   on the slope-+1 build that the episode end is frame-count-driven, not vsync-driven (a run with
   vsync throttled 2x should stretch the episode ~2x in frames if vsync-keyed; Session 16's 502
   frames suggests frame-keyed: confirm cheaply with a slow-emulation run before building).
2. **If (1) fails: consumer-side RE census.** Static scan of EXE + BROM.X + BATTLE.X for every
   read of `0x80051568` (lui 0x8005 + lw/lhu 0x1568 pair census, as Session 18's writer census);
   classify each consumer equality vs range vs delta; the end-trigger consumer is the one to
   patch. This is the high-risk door; only enter with (1) closed.
3. **Last resort: emulator-side speedhack during the episode.** Not in-patch; contradicts the
   in-game-chord ruling unless the chord is remapped; needs an explicit user ruling.
4. Record results as findings Session 25+ and refresh the state line at the top of this file.
   The never-shelve ruling (2026-12-14) stands and coverage must include summons, not only
   limits.

## Next-session plan (2026-12-19, after Session 25)

Read findings Session 25 first. The Session-24 termination matrix is VOID (it read `0x80095DD4`,
which never resets); with the menu-word detector (`tools/qa/probe_epend.lua`, window on
`0x800F3896`) the control episode is 466 frames and amplification shortens it: +4 -> 358,
+2 -> 408. So amp is a working partial lever, and the open problem is no longer "does the
episode end" but "gate the lever on the episode, not the battle".

Then, in order:

1. **RE an episode-scoped active predicate** - the prerequisite for every ship lever. `st==2`
   holds for the whole battle (Session 25 item 3), so the cave guard and any amp gate must move
   to a word that is true only while the cinematic plays. Candidates: the menu word's FFFF
   window (fails for the overlay-up limit class, four-circle recipe notes), an EP-word
   transition, or the director-helper snapshot words (`0x800119E4` family). Validate against
   BOTH episode classes with an epend-style probe before building.
2. **Episode-gated frame-body speedup** (old plan item 1, unchanged): N frame bodies per real
   VBlank preserves unit-step semantics and gives true wall-clock speedup. Cheap first test:
   a 2x-slow-emulation run - if the episode stretches ~2x in frames it is vsync-keyed; Session
   16's frame-keyed reading says it will not.
3. **Consumer-side census** (old plan item 2) only if (2) fails; its target moves from
   equality gates (the end trigger tolerates skipped values, Session 25 item 2) to whatever
   paces the frame body.
4. **Summon coverage** per the never-shelve ruling (2026-12-14).
5. Record results as findings Session 26+ and refresh the state line at the top of this file.

## Next-session plan (2026-12-19, after Session 26)

Read findings Sessions 25 and 26 first. Session 26 closed the "observe a RAM word" route for the
guard: inside the censored set there is no episode-scoped word (`st==2 && ep==2` tracks
beat-machine-armed-or-playing, the menu high byte shifts per run, menu low-half FFFF includes
6-frame tap flashes), and episode frame offsets shift per run - every A/B must run control and
lever arms back to back and derive its windows from words, never from fixed offsets.

Then, in order:

1. **Move the predicate into the hook, not into a word.** The cave hook already runs at the
   store phase; have it read the menu word itself: set a resident flag on the first FFFF span of
   >= 30 frames, clear it at span end, and allow amplification only while the flag is set. The
   6-frame tap flashes cannot set it; the overlay-up class (menu `0x0036FFFF`) sets it as-is.
   Validate on BOTH classes with the `tools/qa/probe_epscope.lua` census (per-run windows), then
   run the amp A/B back to back in one session.
2. **If in-hook state does not fit the cave budget:** the director-helper snapshot family
   (`0x800119E4` / `0x80011AEC` / `0x80011BB4` / `0x800112E8`) is the second candidate; census it
   before building.
3. **Episode-gated frame-body speedup** (unchanged from the Session-24 plan): N frame bodies per
   real VBlank preserves unit-step semantics and gives true wall-clock speedup; cheap
   2x-slow-emulation test first.
4. **Consumer-side census** only if (3) fails.
5. **Summon coverage** per the never-shelve ruling (2026-12-14).
6. Record results as findings Session 27+ and refresh the state line at the top of this file.

## Next-session plan (2026-12-19, after Session 27)

Session 27 executed item 1 of the plan above: the predicate lives in the cave hook
(`--ffwd-amp-menu`; arm the +4 amplifier on a 30-frame menu-closed span, reset on menu return)
and the interpreter model caught five shape bugs the old suite had been hiding (findings
Session 27). Model suite green: 22 tests; full repo check 279 passed, ruff + mypy clean.
Hardware proof is the only open door, in order:

1. **DS A/B on the limit class, back to back.** Build control (no knob) and `--ffwd-amp-menu`
   sets from the same base with `tools/sac_atb.py`. Expect in-episode clock slope +4, +1
   outside the episode, episode end earlier than control, and no stall/hang regression (the
   Session 19 f400-500 stall has not reproduced since; if it returns, diagnose before
   trusting any arm). Episode windows per-run from words, never fixed offsets (Session 26).
2. **Summon class per the never-shelve ruling.** The summon cast is reachable from the user's
   Disc-2 save via the dsinput keyboard-tap channel (`work/qa_sum` drivers); trace the arm
   during the summon animation the same way.
3. **If the predicate false-positives on hardware** (a menu-hidden phase >= 30 frames outside an
   episode arming the amp): raise SPAN_THRESHOLD or add a second qualifier word from the
   `tools/qa/probe_epscope.lua` census. Do NOT reopen the RAM-word route (closed Session 26).
4. Record results as findings Session 28 and refresh the banner at the top of this file.

## Next-session plan (2026-12-20, after Session 28)

1. **Summon-class coverage (never-shelve ruling).** `tools/qa/dssummon.py` drives
   walk-to-battle, summon cast and clock trace, but its `load_save` loop treats
   `menu_hand is None` as "left the title", which also fires on the save-slot screen
   (static and dark: no sword blade, no glove). Gate the slot-screen departure on the
   mode word or the slot-panel pixels before walking, then run the summon trace on
   both arms (control vs hook) and record slope and wall frames for the summon class.
2. **Ship-shape decision.** The scratch cave shape is the one A/B-proven today; the
   `--ffwd-amp-menu` predicate build is the ship candidate (episode-scoped arming).
   Re-run the A/B on the predicate build; if it matches the scratch slope (delta ~4x,
   episode shorter), wire it into the release build behind the ffwd-skip chord and run
   the full safety suite (mid-episode restore, user playtest) before anything ships.
3. Do NOT re-verify the prologue flow: the gates are calibrated on `work/calib/` shots
   and pinned by tests. If a new screen class false-positives, add its measured
   band/ratio to `dsscreen` with a synthetic test, per the 2026-12-20 pattern.

---
## Next-session plan (2026-12-20, after Session 29)

Context: Session 28 landed the limit-cinematic A/B (+4 amplification on hardware). The user
pivoted coverage to SUMMONS: `saves/summon.mcr` (Bahamut + Neo Bahamut equipped) is installed as
the DS memcard, both A/B arms load it to the field (Session 29), but field movement input does
not move the party (findings Session 29 - MCP-only holds give pixel-identical frames; pad word
`0x80062D78` reads 0x0000 during holds while the pad_alive probe reads 0xAA8A; menu-level taps
land in the same session). The No.5 Reactor spawn is indoors, so no walk budget rolls an
encounter there anyway.

1. **Pad-word scan (read-only, dynarec-safe):** hold UP via `dsmcp.MCP.press("Up", 300)` and
   sample halfwords around `0x80062D78` (e.g. `0x80062D60`-`0x80062DA0`) and the `0x800966xx`
   band at ~30 Hz; a bit flip identifies the word the field loop actually consumes. Do NOT use
   pokes - poke evidence is void on dynarec.
2. **If no word flips:** hold circle in the field against `dsepisode.MENU`-class words to
   separate "field-mode input is dead entirely" from "movement word unknown". A dead field
   input with live menu input points at the DS pad mapping/profile for field mode, not at
   injection.
3. **Once movement lands:** the Reactor-5 spawn still cannot roll encounters (indoors). Either
   ask the user for a save spawning outdoors (the slot-preview text names each save's location
   cheaply before committing a run), or capture a field save state inside an encounter zone.
   Then: `tools/qa/dssummon.py` cast_summon + `sample_clock` A/B exactly as the limit path runs.
4. Record as findings Session 30 and refresh the state line at the top of this file. The
   never-shelve ruling (2026-12-14) stands and coverage must include summons, not only limits.

## Next-session plan (2026-12-21, after Session 32)

The summon A/B is closed: L2 alone amplifies the Ifrit episode 4.06x on DuckStation and
the guard closes with the episode (`work/qa_state_arm.py --ffwd` vs control, findings
Session 32). Remaining work, in order:

1. **Limit-class A/B on the same driver.** The driver now casts summons; the Limit path
   (hand on Limit, submenu 0x001b) uses the same confirm loop. Run `--seconds 15` with
   and without `--ffwd` on the non-summon path and record the deltas.
2. **Pre-release safety suite.** Mid-episode restore on PCSX-Redux; DuckStation user
   playtest for window confirmation; rebuild both disc sets with the Session 31 K0 fix
   and re-run verify_kernel (1680/1680), verify_final, verify_field_text.
3. **Fix the two pre-existing test failures** (`tools/tests/test_dslaunch.py`,
   `dsinput.py:49` NoneType stdout) and the mypy import error in the untracked
   `tools/tests/test_install_save.py` before release.
4. Do NOT re-walk the §3 dead ends. Poke evidence is void on dynarec.
