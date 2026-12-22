# status - ffvii-shinra (current, 2026-12-22)

**ffwd feature: 0x0018 EP gate + AMPLIFY 8 landed 2026-12-22 (findings Session 33), rebuilt, hardware-verified; playtest + release packaging pending.** Holding L2 now amplifies the whole cast, including the `MENU == 0x0018` confirm-pending phase (the EP gate counts it closed when `EP_WORD == 2`, seeds only on enemy attacks), at 8x retail instead of 4x. DuckStation A/B on the Disc 3 summon state via cave injection (`tools/qa/probe_cave_inject.py`): delta 200 vs 25 per 0.25 s poll in every phase (`0x0018`, `0xFFFF`, `0x0000`) with L2 held, retail without. Both sets rebuilt with `--ffwd-amp --ffwd-amp-menu`, verify_kernel 1680/1680 x3, verify_final + verify_field_text green, 325 tests + ruff + mypy clean. **Playtest note:** savestates saved on the old build restore the old cave bytes - save a fresh state (or cold-boot) to exercise the new cave. Next: user playtest, then xdelta release (3rd-digit bump).
**ffwd feature SHIPPED in the v1.6.4 build (release-ready, awaiting publish go-ahead).**
Fixed 2026-12-21 after the user reported a first-battle freeze on new games: the cave
clobbered `$gp` (register 28 mislabelled `$k0`); now register 26. Both sets cold-boot
into the first battle's menu at the first poll. Hold
**L2** during a limit break or summon cinematic and its cutscene clock runs at 4x; releasing L2
stops instantly. The hook is a cave in the boot exe reading the decoded pad word, amplifying only
while the battle menu is closed inside an armed episode. Proven end-to-end on DuckStation
against both sets' builds: patched cast deltas ~124-128/sample vs ~31-32 on control, clean
completion, 1x on release. Both release sets rebuilt with `--ffwd-amp --ffwd-amp-menu`,
`verify_kernel` 1680/1680 x3, `verify_final` + `verify_field_text` green,
`check_release --roundtrip` 0 mismatches. Evidence: `docs/ffwd-re-findings.md` Sessions
20-30. The trigger is L2 alone (2026-12-21 playtest ruling); L1+R1 / L2+R2 are not bound.

**ffwd Session 28 (2026-12-20): the DS A/B landed - the hook amplifies the cutscene clock +4 on
hardware and the episode ends ~14% shorter; the "hook stall" was a harness false positive.**
Control arm: limit episode 517 frames, clock slope delta 121. Hook arm (scratch cave + menu-span
predicate): 445 frames, slope delta 492 - ratio 4.07, the designed +4. The prologue false-positives
(SCEA logo and SONY panel passed the old hand gate; the launch check passed on the logo fade) had
meant every "stalled" run never launched New Game. Gates rebuilt on calibrated shots (sword
fill-ratio, re-measured glove bands, static gate, RAM mode-word launch check) and taps now alternate
MCP press / Qt per call. Evidence: findings Session 28. Doors: summon-class coverage per the
never-shelve ruling; ship-shape decision riding on it.

**Harness fix (2026-12-19, after Session 27): pad taps were truncated by the immediate release;
cold boot-to-battle now 111 s on the ctrl arm.** `dsmcp.press` sent `release_button` right after
`press_button`, cutting the hold to ~1 frame; the game silently dropped every such tap (the
"60-frame face taps" folklore was this truncation artifact: with the release held back for the
duration, 6-frame taps move the field walker - pixel diff 7496 vs 1716 idle drift). `press` now
waits the hold out, then releases; the offscreen park (`activate=False`) holds. Measured cold run
on the control discs: menu 17.3 s, confirm 19.9 s, battle word on route cycle 1, total 110.9 s,
exit 0. The patched arm (`--ffwd-amp --ffwd-amp-menu`) builds to `work/qa_ab_patch` for the A/B
door.

**ffwd (2026-12-19, Session 27): the episode predicate moved into the cave hook
(`--ffwd-amp-menu`: arm the +4 clock amplifier on a 30-frame menu-closed span, reset on menu
return) and is model-verified; five interpreter-model bugs fixed and pinned by tests (22 pass;
full check 279 pass, ruff + mypy clean). Open door: the DS A/B (control vs predicate, limit
class then summon class) - no hardware proof yet.**

**Summon pivot + harness gaps (2026-12-19, later in day): the user's Disc-2 save loads into the
Icicle Area over MCP and the party can summon: `tools/ff7save.py` (new, tested) parses the
exported memcard and shows Cloud/Shiva, Barret/Ramuh+Kujata, Cait Sith/Ifrit+Bahamut equipped -
summon invocation is reachable in any battle from this save. Harness state: the fork's
`press_button` latch bug is fixed in `dsmcp.press` (release always sent); MCP reads work in field
and battle; one-client sequential discipline is mandatory (concurrent calls jam the server with
HTTP 400). Pad-word observability from game RAM is a measured dead end on a live scene
(`tools/qa/padmap.py`: every button yields the same animation diff); injection is verified
emulator-side via `get_controller_state`. Battle entry root-caused: the save point is INSIDE the
Icicle Lodge - indoor, encounter-free - and padmap's Start press had left the field menu open, so
every later direction tap navigated the menu cursor instead of walking (190 taps, zero encounters,
MODE word pinned). Open: walk out of the lodge and into an encounter zone (probe running), then
the summon-animation clock trace + ffwd lever test; the limit-path guard discriminator and the
f400-500 stall regression (handoff next-session plan) remain untouched.**

**DuckStation QA harness (2026-12-19): cold boot-to-battle re-proven at 154.4 s on the QA fork
tree (`tools/duckstation-mcp/`, the only install `dslaunch.py` boots after the official updater
clobbered `tools/duckstation/`); readiness is now pid-owned so a stale instance can never satisfy
the probe again. FFWD (2026-12-19, Session 25): the Session-24 termination verdict is VOID - it
read `0x80095DD4`, a word that never resets; on the menu-word detector (`tools/qa/probe_epend.lua`,
window on `0x800F3896`) the control episode is 466 frames and clock amplification shortens it
(+4 -> 358, +2 -> 408): a working partial lever. Session 26: the word census
(`tools/qa/probe_epscope.lua`) found no episode-scoped RAM word - `st==2 && ep==2` tracks
beat-machine-armed-or-playing, the menu high byte shifts per run, menu low-half FFFF includes
6-frame tap flashes - and episode frame offsets shift per run, so arms must run back to back.
Pivot: an episode flag inside the cave hook (set on the first >=30-frame FFFF span). Open:
episode-gated lever (in-hook predicate), frame-body speedup shape, summon coverage; handoff plan
refreshed.**
**DuckStation QA harness (2026-12-18): the MCP control plane makes cold boot-to-battle a 150-second
operation; state-resume remains the episode-QA entry. The PCSX-Redux f421 stall class is closed
(Session 22): the only stalling images were stale pre-di/ei-fix builds (`qa_ampship` Dec 18 04:54,
`qa_stview` Dec 17 - deleted); every current-toolchain shape (ship, st-view, census, cv1, control,
base) flows 900 frames in ~3 s, so each knob has a flowing build on disk (`work/qa_stview_now` for
the st-view discriminator).**
The QA fork ships an MCP server (Streamable HTTP, 127.0.0.1:2346) and `tools/qa/dsmcp.py` drives
the whole cold sequence over it: reset, START-spam the credits, gate the title menu on hand glyph +
sword blade, self-correcting New Game confirm, 6x intro, route-cycle until the battle word reads 2.
Proven cold run 2026-12-18: menu 12.4 s, confirm 15.3 s, battle at route cycle 3, 150 s total.
Every MCP tap landed across the session's runs: the per-session dead-pad flakiness (0x0 pad word
while Qt hotkeys fire) is specific to PostMessageW injection, not to DuckStation input itself.
Measured traps pinned in `psxkit/docs/duckstation-qa.md` and `docs/skill-gotchas.md`: the boot
logo's white glyphs false-positive the hand gate (blade-band discriminator), the title menu
ignores input while fading in, a stray Continue confirm lands on the save-select screen (Start
bails), screenshot paths must be absolute, MCP sessions expire between runs.
DS boot-to-battle at native speed is a ~15-minute movie crawl on retail AND patched builds
(opening movie presents at 14.95 fps on both; credits phase 29.9 fps on retail and on the
translated base), so speed-1 cold-boot QA stays impractical - but DS save states restore in seconds: `save_states/limit available.sav`
(Dec 15 limit QA capture, mid-battle with LIMIT ready) loads straight into the patched build and
lands in the battle menu, which is the DS episode-QA entry point (`tools/qa/dsepisode.py
--in-battle` resumes from it without the credits/menu/route phases; its episode watch is a
`sample_clock` poll because a gdb write watchpoint on the clock word never stops under DS's
dynarec). Pad injection, by contrast, is NOT reliable: it is flaky per session, not per tap -
three sessions read a 0x0 pad word for their whole life (Qt hotkeys F1-F4 still fire, so saves
and loads work while every pad tap is void), one of them aborting with a misleading "title menu
never came up". `dsepisode.pad_alive` now gates every run: hold Up, read the pad word, fail fast
after three probes instead of tapping into the void. Two further DS facts shape the QA plan:
winning the state-resumed battle freezes the post-battle screens (two sessions: the gained-gil
screen ignores input; in the other the field reads a dead pad), and with session 13's finding
that the saved zones are encounter-less the state route can never reach a second battle; and the
opening battle never arms the beat machine (st stays 0), so the hook's gate is closed there by
design - a DS chord A/B needs a beat-armed battle (Junon class), which no unattended route
reaches yet. Two standing observations remain, both narrowed but not explained: (1) the menu
screen presents 0.00 fps (frozen, no glow animation) on the translated base (v1.0.5+CTB image)
and on r07, vs 59.88 fps on retail - the static menu is therefore translation-base-level, not a
recent edit; (2) battle presents 14.95 fps on the patched build with no retail battle baseline
(retail battle is unreachable on DS without the movie crawl). Together these are the likely
shape of the user's "the game is very slow on DuckStation" report. The open door is unchanged:
a DuckStation playtest of the hooktest3 build (cave moved to 0x8005238C) holding L2+R2 through
a limit or summon episode in a beat-armed battle - with a pad-alive gate first.

**v1.6.3 (2026-12-16): the hook-free rebuild is the published record.** The 2026-12-15 rebuild
(both sets, hook-free on the v1.6.2 stack) was playtested - cold-boot Wait confirmed, issue 1
closed - and published as v1.6.3 (tag `v1.6.3`): `dist/` deltas regenerated from it, README and
`dist/release_notes.md` tables re-pointed at it, gates re-run on 2026-12-16 (verify_kernel on all
six discs, verify_final, verify_field_text, fixedc, release_patch, check_release --roundtrip).
The ffwd hook stays pulled; its work item continues below.

**v1.6.2: limits and counters pause the clock.** SAC's native "ATB animation pause check" queued a
pause only for normal attacks (move type 6), so limit breaks (type 5) and counters left the battle
clock running through their animations - the "limits and counters keep running for minutes"
complaint, the last player-visible piece of CTB Wait Plus. `tools/atb_port.py` edit 4 replaces the
whole function at BATTLE.X 0x32C0 (148 bytes) with the CTB Wait Plus module's own rewrite (source
`work/atb_module/BATTLE.X`, sha1 85fdff594041 - the same provenance as the timer hunk): a limit
queues a pause, a counter queues unless one is already pending (it reads the pause-state word
0x800F39E0 first), and the function's opening mode gate is nopped inside the port so the queuing
runs for every mode - subsuming v1.6.1's standalone 0x32CC gate nop. Unit-tested (all four
edits and per-site drift rejection) and pinned byte-for-byte in all six images by `verify_final`.
The forced-limit QA (`work/qa_limitforce`, runs 1-12 + the sacbase control) shows the LIMIT row and
submenu appearing on the patched build AND on SAC v1.0.5, with the missing limit cinematic a
forced-state artifact present on vanilla too - ship gate PASS, no regression; positive on-screen
confirmation of the pause still needs a user save state at a legitimate limit point. Riding on it,
the full stack: **v1.6.1's Wait-by-default** (a new game starts on Wait: `tools/cfgwait.py` flips
the boot exe's config-default immediate 0x41 -> 0x81, so the mode word is 2 from the first battle;
Options -> ATB mode still toggles, existing saves untouched - proven headless, `work/qa_cfgwait_a`),
**v1.6.0's timer/Haste rebalance** (Haste speeds status timers 1.5x not 2x, Death Sentence /
Slow-numb tick with Battle Speed - 4x / 1.34x / 0.79x on the three settings; Haste 1.5x +
DS-rate landing confirmed empirically, `work/qa_timerrate`), and **v1.5.0's CTB Wait fix** (in
Wait mode the clock stops while any menu is open, including the main command menu - user
playtest 2026-12-08). The user asked
to port as much of RoSoDude's "Comprehensive ATB Enhancement" / CTB Wait Plus as lands cleanly on
SAC; triage (`work/atb_triage.py`) classifies every hunk. `tools/atb_port.py` `patch_engine` is
the single source of truth for all four engine edits (0x1B4 Wait retarget, 0xEA04 timer/Haste
hunk, 0x3870 menu-hold gate, 0x32C0 pause rewrite), shared by the build (`sac_atb.py`) and the
gate (`verify_final.py`); each edit asserts the SAC base is at retail bytes before writing, so a
drifted base fails the build instead of mis-patching. Both sets rebuilt, all gates green, all six
deltas round-trip byte-for-byte. Disc names and image sizes are unchanged from v1.5.0 - the edits
are in-place - so only the sha1s and delta hashes move. Hashes, sizes, apply commands and the two
expected-output tables: README "Release". Each `.cue` names its own `.bin`.

Scope note (updated 2026-12-09 for v1.6.2): the images carry SAC's native ATB + the one-word
Wait-mode fix + Wait-by-default (boot exe) + the timer/Haste hunk + the limits/counters pause
rewrite + the BATINI damage cap. They still do NOT carry the rest of RoSoDude's module - the
menu-hold "pause on any menu" hunk (0x3868/0x3888), the "CTB Wait Addon", the layout tables -
because that block black-stalls at the first battle load on SAC's battle assets and never loaded
in any shipped release; the cleanly-portable arithmetic (timer/Haste) and the self-contained
pause-check rewrite (0x32C0) are in, the stall-adjacent menu-hold machinery is out by design
(edits 1+3 give that behavior with SAC's own native rules instead).

## Verification status

What ships, how each piece is pinned, and how far the proof goes. Mechanism detail: README
"What the patch rewrites"; proof detail: the Open section below and docs/history.md.

| ships | mechanism | pinned by | proven how |
|---|---|---|---|
| CTB Wait: the clock freezes while any menu is open | BATTLE.X edits 1+3 (0x1B4 retarget, 0x3870 even-mode gate), `tools/atb_port.py` | `verify_final` engine pin; `test_atb_port` | user playtest; menu-hold route + `flow_check` PAUSED verdict |
| Wait-by-default for a new game | boot exe config default 0x41 -> 0x81, `tools/cfgwait.py` | `verify_final` (boot exe) | headless run `work/qa_cfgwait_a` |
| Haste 1.5x; Death Sentence / Slow-numb ticks with Battle Speed | BATTLE.X edit 2 (0xEA04 hunk) | `verify_final`; `test_atb_port` | Haste 1.5x + per-speed gauge increment + DS-rate landing empirical (`work/qa_timerrate`: PHASE-C/E runs E0/E128/E254) |
| Limits and counters queue a pause | BATTLE.X edit 4 (0x32C0 rewrite, module bytes) | `verify_final`; `test_atb_port` | ship gate PASS (`work/qa_limitforce`); **positive on-screen pause confirmed** from the user's endgame save (`work/qa_limitrun3/4`: frozen through a legitimate limit episode in Wait; mode-1 attribution 90/91 samples frozen, the one running frame = the confirm->queue gap) |
| Damage cap 32000 | BATINI.X 4 bytes, `tools/dmgcap.py` | `verify_final` | cap-8 proven in RAM; a legitimate endgame limit put 9699 on screen (`work/qa_limitrun3`) - the 5-digit display path is still static-only (Open) |
| R06g text colors on field text | colorfix pools, `tools/colorport.py` | the dump-level audit (`work/color-audit.md`) | user playtest confirmed colors present; the systematic name-color gate is a playtest (Open) |
| Chicago font | WINDOW.BIN member merge, `tools/winfont.py` | `verify_final` | renders clean on the QA routes |
| R07 kernel wording (set B) | INIT/KERNEL.BIN, `tools/r07_kernel.py` | `verify_kernel` 1680/1680 | image-level |
| Field wording, both sets | the FIELD *.DAT passes | `verify_field_text` | image-level; disc 2/3 on-screen needs a save state (Open) |

## Gates that stay green

- After any image build, in this order: `tools/verify_kernel.py` per disc (must print `1680/1680`),
  `tools/verify_final.py [IMAGEDIR] [DATBASE]` (defaults: set B and `work/colorfix_r07_dats`; set A:
  `archeology_ctb_chicago_color work/colorfix_dats`; also pins all four engine edits (the 0x1B4
  Wait retarget, the 0xEA04 timer/Haste hunk, the 0x3870 menu-hold gate, the 0x32C0
  limits/counters pause rewrite) and the boot exe's Wait default),
  `tools/verify_field_text.py`, `tools/fixedc`,
  then `tools/release_patch.py` and `tools/check_release.py --roundtrip`. The README tables are the
  published claim; `check_release` re-derives every one of those numbers from the files.
- On-screen Wait verdicts: `python3 "$(python3 tools/skill.py)/scripts/flow_check.py" SHOTDIR --band 112,174,180,194`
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

Several items below need the same input the scripted routes cannot reach. The user's endgame save
arrived 2026-12-09 (`work/qa_states/save57_fully_prepared.mcd` + state `d3_junon.state`): a random
battle from it reaches a legitimate limit break, which closed #1's on-screen confirmation (Open
list below). Hand-off for new points: save in game, drop the file in `work/qa_states/` naming it,
and it runs as the AGENTS.md boot-QA command plus `--state-in work/qa_states/<file>` (a memory
  card: `--sav <file.mcd>`); `--state-out DIR` snapshots a run for later replay. A state older than
  the image it loads carries the old build's pointers - recreate it from a clean boot after any ISO
  change (gotchas 2026-12-10).

- **Clean boot to menu and into gameplay is scriptable on PCSX-Redux (2026-12-17):**
  `tools/routes/disc1-title-menu.txt` (wait 5000, circle 300, wait 1200, up 300, wait 300, circle
  300, wait 4000) skips the endless credits, moves the hand to New Game and confirms with
  **circle** (START/CROSS are ignored on the menu). Verified `work/qa_route1`: menu f5600, hand on
  New Game f6900, starfield f7800, prologue Aerith scene f11000, zero human input. This voids the
  2026-12-16 "menu out of reach" harness gap in the playtest-report item below - the credits are
  endless but take injected input from past the FF7 logo (~f2500); gotchas 2026-12-17 corrects the
  "credits input is blind" entry.

- **User playtest report (2026-12-15): three fixes, dispositions below.** (1) ATB Wait "not the
  default at game start": **verdict - session artifact, no code bug.** The patched default writer
  (boot EXE `0x80026258`, immediate pinned 0x81 in every image, `verify_final`) runs on the
  new-game path (callers `0x80011D7C`/`0x80011DAC`; the RAM watchpoint that first caught its
  store is history 2026-12-09), and a loaded save or DuckStation state carries the saved config
  word instead - the playtest session loaded `save_states/limit available.sav`, so settings showed
  the old mode by design ("existing saves untouched"). A clean-boot headless probe could not be
  scripted on this host: the opening credits are wall-clock-paced (still crawling at f20000 with
  cross mashed), so the menu - and with it the writer - is out of reach; the user-facing check is
  a cold-boot new game -> Triangle -> settings must read Wait. **CONFIRMED (2026-12-16):
  user cold-boot playtest of the hook-free rebuild - "playtest OK, default ATB is wait".**
  (2) Chord inert at the limit: the
  candidate under test read the chord over the SIO0 bit-bang, which collides with the game's
  BIOS-delegated pad transaction on DuckStation during an episode - the 2026-12-15 RAM-word
  rewrite (`PAD_WORD 0x80062D78`) removes that class.   Retest on the rebuilt image
  (`work/qa_chord_held`/`qa_chord_ctrl`, 2026-12-15): the hook is still inert in the d3_junon
  resumed limit episode - both arms f2457 -> f3876. Two claims first drawn from that retest are
  RETRACTED same day: (a) "the native chord path fast-forwards" - `qa_chord1`'s held arm ends the
  episode at state=0000 (EP_END f3010), i.e. the escape chord ABORTS the episode, it does not
  fast-forward it cleanly; (b) "the dispatcher store is dormant" - the traced word
  `0x8003D854` = `0xAC221568` is the dispatcher's INSTRUCTION word (`sw $v0, 0x1568($at)`), not a
  data word; constant by construction, it says nothing about execution. What the trace does
  show: pad word `0x80062D78` = `0x20032003` with bits 8/9 low (the override reaches the game's
  pad word), state word live (0002), clk `0x80051568` advancing at retail rate - yet no
  amplification, so the dispatcher's store at `0x8003D854` is not this scene class's pacer (or
  the cave's gate fails on an untraced path). **Closed 2026-12-15 (hook safety closure): the
  hook is pulled, not re-scoped** - a 12-variant bisect on a mid-episode restore shows every
  clock-preserving cave shape hangs PCSX-Redux inside the first post-restore frame, and the
  amplification was never observed end-to-end through the code path (findings Session 6,
  history same-title entry). The clock lever itself stays proven by direct poke (`qa_clkamp_*`);
  the item stays open under the never-shelve ruling, and **the solution must cover summons, not
  only limits** (user, 2026-12-15). Handoff section 8.
  **Session 17 (2026-12-18), the dispatcher-phase guard class is dead:** the ship-shape slope is
  +1 per frame even though the force knob (guard bypassed, cave verified resident in the packed
  image) proves the cave executes from boot - so at the dispatcher store phase the guard reads
  `st != 2` while the VBlank boundary reads 0002 every frame: the beat-state word is cleared
  before the dispatcher and set after it, per frame, and no guard placed at 0x8003D854 can ever
  see the episode flag. The EP-word guard (0x8009C560) hangs at boot the same way (EP is already
  2 pre-episode, so amplification fires outside the safe window), and an exhaustive immediate
  census plus a pointer-table scan across the EXE and every Disc 1 module tree finds no static
  writer for either word - they are written through runtime-formed pointers. Remaining doors:
  a hook at a post-set phase (VBlank handler entry or a late main-loop site, register-safe
  cave), a BATTLE.X episode-pacing-constant RE (behavior-changing lever, no window constraint,
  different QA contract), or the DuckStation user-playtest door. Findings Session 17.
  (3) Wrong chord: **fixed in code - L1+R1 is the native hold-to-escape chord in battle**
  (the playtest's "leaves battle" is that native binding, not a hook artifact) and Triangle is the
  in-battle character switch; the hook now reads **L2 alone** (`tools/ffwd_skip.py` `RAW_CHORD
  0x0001`, simplified 2026-12-20 from L2+R2: L2 is N/A in battle and menu per the official
  manual, while R2 toggles the target cursor). Disc stems and the QA
  recipes moved with it; rebuilt 2026-12-15 with gates green (verify_kernel 1680/1680 x3,
  verify_final ALL VERIFIED, field-text ok). The chord segment left with the hook: on
  2026-12-15 the stem lost "+ L2+R2 accel" and both sets rebuilt hook-free on the v1.6.2
  stack, gates green on the rebuild (not a byte-return to the published record: `sac_atb`
  builds are not byte-reproducible, skill gotchas - the published v1.6.2 bytes stay the
  published deltas + SHA256SUMS).
- **2026-12-17: the hook's cave got a site that survives every scene - and the old pull reason
  dissolved.** The pull (2026-12-15) rested on "every clock-preserving cave shape hangs a
  mid-episode restore"; that bisect was confounded - the 12 shapes ran against one state captured
  from a single build, so restored RAM code overrode 11 of the 12 rebuilt images and the "shape"
  differences measured nothing. Re-screened per-build on `work/hooktest4` (cave moved twice:
  0x8004B97C is live game data - words 3/6 overwritten in the New Game intro, the DuckStation
  black screen; 0x8005238C is write-zero but the credits scene READS it through a neighbouring
  16-bit table overrun - hang at f~4800): the new site 0x80062390 is the 128-byte zero run
  between the 4-byte and record tables, write-zero in all five monitor runs. Screening (all exit
  0, `work/qa_hook4_*`): cold credits with the hook LIVE pass (code loads f400, constant), and an
  injected mid-episode run (probe_inject + d3_junon.state + limit recipe) keeps the cave intact
  30k frames with no hang. Correction (same day): the battle/limit/field screens used
  `--state-in`, and a state restore carries the capturing build's code - the baked hook never
  survives it - so those three runs were hook-free controls and prove nothing about the hook;
  only injected runs (or cold boots) run the hook under state-in. The hook is no longer pulled
  for safety on PCSX-Redux; what is still unproven is the verdict path end-to-end (chord hold +
  live episode -> amplified clock) on the new site - the 2026-12-15 "misread loads" negative was
  measured on the old clobbered site - plus a DuckStation playtest, the ship target. The one
  open failure: the injected verdict recipe route hard-hangs at f2440 in menu state
  (menu=ffff/pause=0001, clock pinned, hook word and cave intact, no frames after; the control
  arm on the identical route runs clean). **RESOLVED same day (Session 10):** the injector was
  missing the delay-slot nop the shipped patch applies at `HOOK+4`, so the original base-leaving
  instruction ran as the injected `j`'s delay slot and pinned the clock word before the cave;
  with the nop the verdict route passes menu and episode at the control's exact rate, exit 0
  (`work/qa_hook4_injfix`). **But the amplified verdict is now proven NEGATIVE on PCSX-Redux for
  this site:** chord-hold, no-chord and control arms share an identical episode clk rate (+1/frame)
  with the hook live and the cave's pad gate passing in-episode - the dispatcher store never
  executes during the episode, so the clock-race lever through it cannot pace episodes (findings
  Session 10). Remaining doors: the episode clk writer (not a resident-code store - full-RAM store
  census empty; DMA/scratch alias suspected), a gate-condition patch (the `0x800A1158` gate fn
  residency disagrees with Session 3's record - re-verify against a live trace before patching),
  and the DuckStation playtest, the ship target.
  Summon coverage is static-only: limit and summon
  cinematics are the same cutscene episode class (findings 2026-12-12 census), so the beat-state
  gate should cover them, but no summon test run exists yet. Unit tests 23 passed;
  `verify_final` not yet run against a hook-free rebuild (hooktest4 is a test build, not the
  release).
- **2026-12-17 (later): code caves are a shared, tested tool with a persisted map file.**
  `psxkit/psxkit/cave.py` (CLI `python3 -m psxkit cave find|check`) gives zero-run search, a
  reference census (pointer words, `lui`+offset pairs, `j`/`jal` targets, six-word context each),
  span validation and the `CaveMap` claim registry; `tools/sac_atb.py` `gate_caves` registers
  every active hook cave per hooked build, validates the span against the patched exe, and
  repopulates `cave_map.json` at the repo root - one entry per module image, recording which
  patch's function lives at which address. Same-name re-claim moves the recorded span; a
  cross-name overlap or a dirty span raises at build time. Census `lui` page extraction was
  wrong (bits 16-31, opcode+rt, instead of the 16-bit immediate); fixed and pinned by test.
  Checks: pytest 206 passed (tools + psxkit), ruff clean, mypy tools clean; `gate_caves`
  smoke-tested (idempotent rerun, overlap raise, dirty-span raise).
- **2026-12-17 (later): the v2 gate hook's site is resident and its cave is census-clean on every
  disc engine; the census caught its own endian blind spot.** Session 11 re-verified the BATTLE.X
  episode gate `0x800A1158` word-for-word against the mid-episode RAM dump
  (`work/qa_hook4_epdump/ram_dump.bin`): the gate is a resident, per-frame, in-episode call site
  (episode-mode halfword `0x8009C560` reads 2), so the v2 hook - test build only, the shipped
  sets stay hook-free - replaces its prologue pair with `j CAVE` + nop, and the cave adds K=2 to
  the cutscene clock `0x80051568` per gate tick while L2 is held and the beat state `0x80095DD4`
  reads 2: the CLOCKAMP lever session 10 validated by direct poke. The census then caught two
  defects in the old selection: the cave head `0x800D152C` is live code (two `jal 0x800D1530`
  target run+4), and `gate_caves` validated spans with `endian="big"` while these file images
  carry words little-endian per word - the big-endian decode saw a non-`jal` opcode and passed the
  invalid cave. Fixed to `endian="little"` and pinned by test; the cave moved to `0x800D1D2C`
  (census clean on all three engines incl. the +/-128 guard window), `cave_map.json` regenerated,
  `tools/qa/probe_gatehook.lua` updated. Open: write-zero screening of the span per build before
  shipping, the v2 episode QA (chord hold -> amplified clk), and DuckStation - the ship target.
  Checks: pytest 214 passed (tools + psxkit), ruff clean, mypy tools clean.
- **2026-12-17 (Session 12): the cave moved to `0x800F1E78`, and the PCSX-Redux harness closes -
  the playtest set rides DuckStation.** The `0x800D1D2C` span fails at runtime: the hook-free
  episode dumps (`work/qa_reldump`, frames 2000/3000/5000) show the game writing its own data
  into it (48 of 64 bytes nonzero at f2000), so every hooked shape froze on corrupted code
  (qa_gate_v12-v16 bisect: cave-only with the site untouched also froze). The new span, engine
  offset `0x51E78` (guest `0x800F1E78`), is zero in the engine image and in all three hook-free
  dumps and census-clean. Harness closures, all 2026-12-17: credits input is blind on
  PCSX-Redux (pad word `0x80062D78` reads 0 through 6-frame taps and 380-frame near-continuous
  holds while the clock ticks +1/frame - `qa_credits_pad`, `qa_credits_hold`; DuckStation honors
  the gamepad START skip, so it is an emulator-side asymmetry), which closes the clean-boot
  capture chain here; stale state-in is garbage on every current repack (`d3_junon` on
  hooktest10/16 Disc 3: state word `2492`, clk frozen - states carry the capturing build's code
  and pack layout); and the build-shape audit voids hooktest17/20 runs (guard-first old cave -
  only hooktest10/16 carry the current 64-byte replay-first plan; match disc bytes to the module
  before trusting a run). Playtest set built: `work/duckqa_ffwd` (3 discs, "+ ffwd-skip test"
  stem), hook bytes verified in all three (site `j 0x800F1E78` + nop, cave == `assemble_cave()`).
  The ship-target proof is the DuckStation playtest: limit break and summon, L2 held vs not;
  the hook stays out of the ship pipeline until that verdict. Checks before these doc edits:
  pytest 221 passed (tools + psxkit), ruff clean, mypy tools clean.
- **2026-12-17 (Session 13): per-build capture confirms the hook survives restore; the legit
  cinematic is still out of harness reach - menu, confirm and charge facts; saved zones are
  encounter-less.** Self-restore runs (state captured FROM the build under test, then restored on
  that same build): set A clean (`work/qa_selfrest_cap` -> `qa_selfrest_run`) and hook build clean
  (`qa_hookcap2` -> `qa_hookrest`) - 150 log lines, clock +1/frame, no hang; the session-6
  restore-hang class is fully explained as stale-state-on-rebuilt-image. The chord retest on a
  self-captured mid-episode state (`qa_hookamp`, L2+R2 held) shows no amplification but its
  post-restore shot is the results window, not the limit cinematic - wrong class, not a
  refutation. Opening-battle menu facts (`qa_limtrig2/3`, `qa_diag`, `qa_charge4`): natural rows
  Attack/Magic/Item with the cursor on Attack, no Limit row at bar 0x7A = 122/255 (limitforce
  run12 saw the row at 0xFE, so the entry gate is in (122, 254]); confirm is circle (an 8000-frame
  cross mash parked the menu); the limit bar is party-struct +0x0F and charges +8 per opening
  battle once attacks are circle-confirmed (7A -> 82, `qa_charge4` END f19659). The saved zones
  cannot feed a legit cinematic: `d3_junon_hook2` and `d1_after_open` are encounter-less (30k/43k
  frames of four-direction walking, zero encounters, input verified live by `qa_move`), and a
  pre-hook state erases the hook on restore. Doors left: DuckStation playtest (ship target), a
  user save from an encounter-zone battle with a high limit bar, or an RE pass over the
  BATTLE.X gate/charge code. Findings Session 13.
- **2026-12-17 (Session 14): counters prove the gate hook inert in the cinematic; the clock-race
  lever is dead on every resident site.** `tools/qa/probe_limcin.lua` pokes the party limit bars to
  0xFF at the first battle frame (the menu builder reads the bar from RAM every frame), reaches the
  LIMIT row at boot-start, circle-confirms Braver and holds L2+R2 through a 4000-frame cinematic
  (`st=2 ep=2` held the whole window - the limit class, unlike session 13's results class). On the
  count-diagnostic build the gate-entry counter reads 100 at the confirm and never moves again:
  `0x800A1158` is called ~100 beat-driven times around episode setup and zero times while the
  cutscene plays. The v2 shape is closed as inert, not unproven. With v1 (dispatcher store, traced
  never executing) and the clock writer (store census empty, DMA/scratch alias suspected) also
  dead, the clock-race family of levers is closed; the one named resident site left to measure is
  the beat/callback machine `0x8001155C` (session 5) as a beat-repetition hook. Findings Session 14.
- **2026-12-17 (Session 15): the last two resident doors close without a build; the pacer is
  outside harness reach.** Script-VM pump A/B (`tools/qa/probe_wcamp.lua`, route
  `tools/routes/limcin_wcamp.txt`): zeroing the wait counter every frame inside the cinematic
  window is behaviour-identical to control - the slot-0 cursor is frozen at `0x00C` on this
  episode class, so the script VM is not the pacer. st-word poke (`tools/qa/probe_stpoke.lua`):
  forcing `0x80095DD4` to 0 mid-cinematic holds with zero reaction across words and screen - the
  beat/callback machine `0x8001155C` does not tick in-episode, closing session 14's counter-build
  door by poke instead of a build. Scratchpad/IRAM census attempt: PCSX-Redux Lua cannot read
  scratch (main RAM only), so that door needs state-format RE or a DuckStation debugger. Every
  named resident lever is now closed by evidence; feature #2 stays open (never-shelve) with the
  remaining doors named in handoff §10. Findings Session 15.
- **USER RULING (2026-12-14): the animation speed-up / skip (feature #2) is NEVER shelved.** Every
  "shelve / closed for good" disposition in these bullets is overridden: the RAM-lever evidence
  stands, but the feature stays active and the §7 code-hook path (handoff) is greenlit, with
  findings documented as they are made. Record: history "User ruling: the animation speed-up and
  skip feature is not shelvable (2026-12-14)".

- **qa_beat (2026-12-14): the beat-word lever is dead in the tested recipe.** The phase machine's
  beat word `0x80095EA8` is RAM-resident (the "register-resident" premise is false) but DORMANT in
  the d3_junon four-circle recipe: `delta` = 0 (the episode-start path never arms it), state 2
  dwells the whole episode, and forcing beat changes nothing (EPEND 4864, 44/44 shots identical
  across control + two force arms). The pace is BATTLE.X-side (episode start `0x800B37EC`, state-2
  handler `0x800D8D78`); the episode-end state=4 writer is unidentified (pointer-resident store).
  Of the ranked follow-ups, the member-byte pump and the gate handshake died pre-flight same day
  (color-setter input; mirror re-synced from `0x800F8368`, no located source word - findings
  "qa_beat verdict", handoff #18). What remains is the Disc-1-recipe watchpoint on `0x80095DD4`
  under `--debugger` - **run 2026-12-14 (`qa_watch_d1`)**: the recipe tolerates the interpreter
  (24978 frames, no freeze) and the state-word writers are enumerated (BIOS init, BSS clear, zero
  sites, thunk, battle start), but the opening battle hosts **no episode** - no state=4 write to
  route end - and the forced-limit recipe is a vanilla artifact (SAC base identical: UI yes,
  cinematic never). An episode recipe needs a legitimate limit: user save state or progression.
  Blocker named; feature stays open per the ruling.
- **Session 2 continued (2026-12-14): the episode-end writer is identified - BATRES.X `0x801B0964`
  (base `0x801B0000`, a module outside the census set); its gate sits behind the runtime-pointer
  wall.** The watch recipes closed the recipe question: menu-mashing tails never win the opening
  battle (the cursor parks on the Item row), while the proven-victory route
  (`work/qa_limitforce/route_ext.txt`) completes the Disc-1 episode lifecycle - `2->4` at f21567
  from BATRES.X (`lhu $t0, 0x10($sp)`; `sh $t0, 0x5DD4($at)`; `==4` -> EXE `0x80022DE4`), cleanup
  `4->0` at f24443. No static `jal` or pointer word into the writer's function exists in any
  Disc-1 code module: the caller is a runtime-built pointer, so the next avenue is a RAM-side trace
  of the pointer store, not a code census. Feature stays open per the ruling. Detail: findings
  "Session 2 (2026-12-14, continued)", history same-title entry.
  **Superseded 2026-12-15:** that census was a decode-formula error (BE word reads, module-base
  relative `jal` targets); the gate is statically mapped - see the session 3 bullet below.
- **Session 3 (2026-12-15): the caller gate is mapped statically - no RAM pointer store exists.**
  On-write capture at the writer store (BATRES.X `0x801B0964`, victory route, build-dir image) hit
  once at f26047 with `$t0`=4 and the base `$at`=`0x80090000` - the store base is a static `lui`
  immediate, not a RAM pointer. The chain: EXE mode-5 arm `0x80014710`-`0x8001471C` builds the gate
  pointer inline (`lui`+`addiu` `0x800A1158`), `jalr`s it via `0x80014658`; the gate (BATTLE.X
  `0x800A1158`-`0x800A1790`) runs the segment-setup triple and `jal 0x801B0000` at `0x800A172C`.
  The pointer-word censuses missed an inline immediate; the RAM-trace avenue is void. A corrected
  LE census also found scene-dispatcher entries `0x800D0DF0`/`0x800D0E10` into `0x801B0000` and the
  per-member BATRES clusters. Verdict unchanged: the gate's trigger timing is EXE-side (handoff §7
  territory); forcing it is the `qa_ep_skip` desync. Feature stays open per the ruling. Detail:
  findings "Session 3 (2026-12-15)", history same-title entry, gotchas endianness entry.
- **Session 4 (2026-12-15): the EXE-side trigger is mapped - the C560 scene-phase handshake, and
  it is condition-driven.** The open question session 3 left ("trigger timing of the mode-5
  dispatch") is answered statically: BROM.X (base `0x80090000`) owns the shared phase-word band;
  C560 (`0x8009C560`) is the scene-phase handshake with every writer mapped (EXE scene director
  `0x80011C1C` + helpers `0x800119E4`/`0x80011AEC`/`0x80011BB4`, BROM episode-end handler
  `0x800900CC`, BATTLE.X gate tail `0x800A1760`); the EXE scene body's convergence loop
  `0x800146A4` fires the episode-end gate on C560==2. The trigger is condition code (episode-end
  request word `[0x80071E28]==1`, BROM `[0x800707BE]` flag, `0x80095DDC` bits) - no frame counter
  anywhere in the chain, so there is no new pumpable lever; forcing C560=2 early is the
  `qa_ep_skip` desync, already empirically demonstrated. Verdict unchanged; the static map is now
  complete across every layer. Remaining deep-RE target per the ruling: the BATTLE.X-side per-frame
  episode pace under a legitimate recipe (blocker unchanged: no recipe). Detail: findings
  "Session 4 (2026-12-15)", history same-title entry.

- The L1+R1 hold-skip hook (`tools/ffwd_port.py`, engine edit 5) was **shelved as of
  2026-12-10** (superseded by the 2026-12-15 hook bullet below): its neutral path is QA-clean
  (`qa_ffwd36/39`), but the tick
  pump was never cleanly observed on hardware - every code hold overlapping the walk killed the
  scripted battle trigger, six runs (history `qa_ffwd27-42`). The module, unit tests, probes and
  routes stay committed; `sac_atb`/`verify_final` no longer apply or pin edit 5, and the rebuild
  returns both sets to the released v1.6.2 bytes. Resumption recipe: history `qa_ffwd27-42`.
- **2026-12-15: the code hook went live and was pulled the same day - `tools/ffwd_skip.py` edit
  7** (boot EXE dispatcher store `0x8003D854` -> cave `0x8004B97C`; L1+R1 hold adds K=2 to the
  cutscene clock `0x80051568` while the beat state word `0x80095DD4` is nonzero), applied by
  `sac_atb` and pinned by `verify_final` from that morning until the pull at the end of this
  bullet. Its first cold-boot QA caught
  a real contract bug in the cave: both exits left the reloaded clock value in `$v0`, but the
  body's first instruction past the hook is `lw $v0, 0x1568($v0)`, which needs the delay slot's
  `0x80050000` page base - so the body reloaded from a garbage base. Fixed by re-establishing
  `$v0 = 0x80050000` before the resume; regression test `test_resume_leaves_v0_as_the_page_base`,
  skip suite 12/12. The same QA's "cold-boot opening stall" attribution was retracted the same
  day: the opening advances fine on the patched image (credits scroll at f30000,
  `work/qa_plain_long`); the "never-valid" battle words were probes sampling during the
  credits, and the fixed-press routes missed the menu window because the emulator runs
  uncapped and this host burns opening frames faster than the 2026-12-10 tuning host
  (`work/qa_routeext_today`, `work/qa_hooklive1b`: zero confirms). The replacement driver is
  speed-independent: `tools/qa/probe_opennav.lua` taps START and CIRCLE on alternating 600-frame
  beats until the mode word says battle (a circle-only tap never left the title, qa_nav1).
  Both sets rebuilt after the contract fix; kernel 1680/1680 x6, `verify_final` ALL VERIFIED,
  field-text gate ok. Baseline from the same day: on a pre-hook image the native L1+R1 hold
  appears to fast-forward a limit episode (553 vs 2339 frames, `work/qa_chord1`/`qa_chord0` on
  state-in `d3_junon`) - **retracted the same day**: the held arm ends the episode at state=0000,
  an abort, not a clean fast-forward (handoff §8).
  Same day, session 5: the cave's D_ENT/D_GATE/D_TO counters are **removed** - their region
  (`0x8004BB78`-`0x8004BB80`) is live game string data at runtime (qa_nav1), so the cave now
  touches only SIO0, the clock word and the state read. The opening is **wall-clock paced**:
  patched and stock-base images both sit in credits past f40000-f150000 on this uncapped host
  (~470 guest frames per wall second), so the 2026-12-10 frame-scale numbers are host-bound
  (`work/qa_plain_150k`, `work/qa_base_open`, `work/qa_nav6_1`/`_0` still in credits at f300000);
  and state-in QA is **stale across rebuilds** - a saved state carries the old code and text
  pointers, so `d3_junon.state` on the rebuilt ROM idles instead of resuming the scene
  (`work/qa_nav4_1`/`_0`; history "ffwd session 5"). The arena negative is closed by
  `work/qa_nav7`: 800k frames (~28 min wall) and still in credits - episode QA cannot be met by
  playthrough on this host at all; hardware proof needs a frame-paced host/config or a state
  captured from the image under test mid-episode. Release decision 2026-12-15: **hold** - images
  keep the hook bytes, nothing tagged or published until that proof (user playtest offered);
  version reserved as v1.7.0, and the README/release-notes tables stay the published v1.6.2
  record until the publish rewrites them. **Pulled the same day (hook safety closure):** a
  12-variant hang bisect on a mid-episode restore (findings Session 6) shows every
  clock-preserving cave shape hangs PCSX-Redux inside the first post-restore frame, and the
  amplification was never observed end-to-end through the code path (the chord QA image traced
  the retail site word). `sac_atb` stopped applying edit 7, `verify_final` stopped pinning it,
  the stem lost "+ L2+R2 accel", and both sets rebuilt hook-free on the v1.6.2 stack, gates
  green (not byte-identical to the published record - the builds are not byte-reproducible,
  skill gotchas). The v1.7.0 reservation is lifted with it; the skip item stays open under the
  never-shelve ruling (findings Session 6 records the one door: a hook shape that survives a
  mid-episode restore on PCSX-Redux, or DuckStation-side safety proof).
- **State-patch headless validation (2026-12-16): dead end.** The byte-verified-correct hook
  (dispatcher store -> `j` cave + assembled `ffwd_skip` cave; injection byte-checked against the
  snapshot) injected into `d3_junon.state` and run via state-in broke the run - clock word
  `0x80051568` stuck at `0x80050001`, field-scene render, no episode - while the unpatched
  control on the same snapshot ran the proven recipe clean (real limit/summon episode,
  `EPEND 4864`). The injection was correct, so the breakage is the hook's state-in interaction:
  Session 6's artifact class again (there a post-restore hang, here clock corruption). Headless
  hook validation stays blocked; the DuckStation-side test remains the open door. Findings:
  Session 7 addendum.
- **New hook shape (2026-12-16, Session 8): load-free store path validated; the chord is still
  inert on PCSX-Redux; the DuckStation playtest is the open door.** The state-patch corruption
  root-caused: loads executed from the cave region lose register write-back on PCSX-Redux (the
  old shape's `lw $v0,0x1568($at)` skipped -> the store wrote lui+1). Not delay-slot-specific -
  retail's `lw` at `0x8003D82C` has an addiu delay slot and works. `ffwd_skip.py` redesigned:
  the hook delay slot is a nop so `$v0` carries the dispatcher's clock+1 across the jump, and
  both store paths store `$v0` directly (zero loads on the store path); unit tests green.
  `work/hooktest2` built with `--ffwd-skip`. PCSX-Redux: cold-boot menu/credits and an 18k-frame
  cold-boot nav run are clean (+1/frame, no corruption); state-in of the new-shape-injected
  snapshot (`work/qa_states/d3_junon_hook2.state`, via `work/inject_hook_state.py`) runs the
  full limit recipe with a clean clock through a 1000-frame L2+R2 hold - the old shape's
  field-scene corruption is gone. But the hook-in-RAM + pad-decoded + gate-open run shows
  dispatcher slope +1.0 across the hold (899/899 deltas = 1): the cave's gate/pad verdict loads
  misread there, so the chord never fires on PCSX-Redux. Amplification stays poke-proven and
  simulator-proven only; the DuckStation playtest of `work/hooktest2` remains the open door
  (findings Session 8).
- **Experiment qa_ffwd_u (2026-12-11): the pump is dead on hardware; the skip family stays
  shelved for good.** The shelved hook's pump was measured with no pad in the path at all:
  `tools/ffwd_port.py` gained `assemble_cave("uncond")`/`patch_engine(sac, "uncond")` (gate
  removed, every tick entry pumps 9x), built to `work/hooktest_u/` and run against the released
  set-A disc as control on `work/qa_limitforce/route_ext.txt` (`tools/qa/probe_ffwd_uncond.lua`:
  acc + menu/pause/mode/actor every 30 frames in F17000-26000, shots every 240).
  Control: battle at F20550, clock 91 acc/frame while live, then the Wait menu-hold pause
  (`menu=0001 pause=1`) and the battle still open at the window's end. Experiment: the same
  battle ticks ~107 acc/frame for ~120 frames - not 9x - then the clock stops, the party's menu
  never reopens, and the battle ends in victory (`work/qa_ffwd_u/ffwd_u_22560.png`: "Earned EXP
  and AP") while the control at the same frame is mid-battle with the menu open. The pre-
  registered gate ("acc ~9x AND animations progressing") fails on both halves: the redone store
  does not scale the clock the way the rate assumed, and the battle flow collapses around it.
  The `sac_atb.py` experiment line is reverted; the build tree and both sets are back to the
  released v1.6.2 bytes. The uncond mode, its unit test (`tools/tests/test_ffwd_port.py`, 10/10)
  and the probe stay committed as the experiment's record; no image ever ships edit 5.
  What would revive any skip/ff feature: a mechanism that advances the animation clock from a
  point that is not this store - the 91/frame store is evidently not the only tick path, and
  pumping it desyncs the battle instead of speeding it. The deep-RE push to find such a mechanism
  (`docs/ffwd-re-findings.md`, 2026-12-11) has now exhausted every lever it could reach: the
  cutscene writer-trace is blocked by the harness (`--debugger` hard-freezes by frame 2200, JIT
  cannot hardware-watchpoint); static RE proved the display-rebuild writer runtime-computed (no
  built immediate in any module, no static pointer - Findings 1-3 + container sweep; closed from
  the other direction by the 2026-12-12 all-module reference sweep - the boot EXE's only
  episode-adjacent code is a display-side sprite-frame sequencer, slot counter `0x80062D04` mod
  64 over stride-96 slots at `0x8009AD40`, and no module statically reaches the display array /
  episode counters / sawtooth, so no static injection point remains); and a RAM-mining reopen
  found per-episode cluster counters (`0x800F7F50-FA4`) whose empirical pump
  test (`qa_pump` vs `qa_pump_ctrl`, 2026-12-11) showed they do **not** gate the timeline - the
  pump races the beat ramps ~40-80 frames ahead yet every scene boundary (cutscene 3576 / climax
  4533 / resume 4862) is byte-identical to the control. The last untested RAM timer shape fell the
  same way: the sawtooth beat-duration timer (`0x800F7F04`, the mixed-bucket candidate) in `qa_saw`
  (2026-12-12) - pumped, its remaining countdown pins to its floor and its elapsed races (copy 0 to
  1757, copy 1 to 2973) yet the episode is byte-identical, feeding only the intra-episode
  beat-reload schedule. **Every RAM timer shape is now pump-tested and dead.** The episode runtime
  lives in the cutscene script's internal timing, which has no single RAM injection point. No cheap
  lever remains; the feature stays shelved - reviving it needs deep RE of the script interpreter
  (uncertain payoff) or a risky skip-to-end-state. The last static avenue closed negative
  2026-12-12: disassembling the writers' caller chain (drawer `0x80026F44`, display driver
  `0x80044AC0`, state dispatcher `0x800212A8`, base-pointer setter `0x80026B14`) finds display
  output only - no frame counter to pump; the display driver's `0x80062C04/06` globals are clamp
  bounds, the current frame/position is register-resident. The cutscene/beat clock itself is now
  mapped (static, 2026-12-12): boot-EXE dispatcher `0x8003D828` advances clock `0x80051568` (+1 per
  call) and fires 8 callbacks, registered by init `0x8003D7D0` onto controller object `0x80051534`;
  it is a free-running counter decoupled from animation. The beat/callback contract is now mapped
  from the battle-state RAM dump (2026-12-12, `qa_ffwd_ramdump`): registration is the vmethod
  `set_callback` `0x8003D8A0` (controller vtable+0x14, so no direct `jal` reaches it); the one live
  callback `0x8001155C` is a 5-state phase machine reading halfword `[0x80095DD4]` and
  jump-table-dispatching to per-phase handlers (one calls BATTLE.X `0x800D8D78`); that state word
  is zeroed by seven init sites and set non-zero at `0x800144A0`/`0x800B3828`. Beat progression is
  gated by the dispatcher's per-tick cadence; the full episode step index stays register-resident,
  so skip-to-end still has no write target. The last untested lever - the early-out,
  forcing the delay helper (`0x8003D024`) to return on every call (`0x8003D03C` `slt` -> `addiu
  $v0,$zero,0`) - was tested 2026-12-12 (`qa_earlyout*`, probe + route committed) and is inert:
  all three arms' verdicts are byte-identical (`t0=3414 consumed=true clk_end=0000453c`) and the
  clk column is identical on every sampled F-line; the battle gauges shift mid-window (F2600-4730)
  and reconverge, so the patched code ran but the wait is not what paces the episode. Phase 7
  (2026-12-13, scoped RE) resolved the last open avenue - the `0x800Dxxxx` step code - as
  **BATTLE.X** (base `0x800A0000`): the trace region is the cutscene's per-frame display-list
  builder, and its only persistent per-episode words (`0x800D3544/46`, a halfword accumulator pair
  read at entry / written at exit of every call) are display-side state the beat machine never
  reads; the episode step index is register-resident (stream pointer + repeat counter + caller
  struct walk), so no RAM-resident skip-to-end write target exists on this path. The
  dispatcher pump - the last lever excluded only by analogy to the battle-tick pump (`qa_ffwd_u`) -
  was ruled out by mechanism 2026-12-13 (direct disassembly of the phase core advance logic
  `0x80022BF0-0x80022DE0`): every dispatcher-written field is display-side (`gp+0x214` 0/1 toggle
  feeding a two-buffer ping-pong, `gp+0x94` five-value sub-phase cycle, `gp+0x2A8` wrapping byte
  tally), none is the episode's beat position. No safe acceleration point exists on any mapped
  path. Verdict and evidence: `docs/ffwd-re-findings.md`. The script-data avenue - the one untraced
  layer at the restart handoff - was then located, decoded and pump-tested (2026-12-14,
  `qa_ffwd_script` + `qa_waitpump`): the episode's cutscene script is a data-driven `f5 NN f4` wait
  blob, but pinning its wait counter to 0 (holds=0, the extreme of compression) races the script VM
  ~18x while the episode window and 33/34 episode screenshots stay byte-identical - the display is
  frame-locked, not script-paced, so patching the blob's durations cannot help either. The display
  builder's accumulator pair (`0x800D3544/46`) - the last untested RAM lever - was then pump-tested
  rate-matched (`qa_ffwd_acc`, 2026-12-14): doubling its climb rate moves the episode window zero
  frames and leaves all 44 episode screenshots byte-identical, so the counter is consumed by neither
  pacing nor display. **Every RAM-resident lever is now empirically dead**; the only remaining path
  is a code hook into the beat/display machine (deep, open-ended Ghidra RE, residual desync risk).
  The BATTLE.X half of that path closed 2026-12-14: a static map of the five unmapped display
  builder call sites and their caller chain shows every one is a stateless per-frame emitter - no
  step index exists anywhere in the display path. Feature stays shelved; v1.6.2 ships without it.
  Detail: `docs/ffwd-re-findings.md` ("Wait-counter pump test", "Accumulator pair pump test",
  "Display-emitter map"). **Corrected same day (qa_beat + pre-flight, 2026-12-14):** the
  "register-resident step index" claim in this bullet is false - the beat position is RAM word
  `0x80095EA8`, dormant in the tested recipe - and "shelved" is withdrawn by the user ruling; see
  the qa_beat bullet above.
- The visual gate for speaker-name color is the user's playtest: no scripted route triggers a field
  dialog box from a cold boot (the reactor-dialog route's blue frames are the battle menu), so
  headless QA cannot show a name at all.
- On-screen QA of the disc 2 and disc 3 field wording: still needs a save at a field scene; the
  Wait fix in a disc-3 battle is now proven on-screen (`work/qa_limitrun3-5` ran on the disc-3
  image). Field wording stays image-level (`verify_field_text`, `verify_final`).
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
  runs clean with it. Tick-rate QA (2026-12-09..14, `work/qa_timerrate/NOTES.md`, probe
  `tools/qa/probe_timerrate.lua`): **Haste = 1.5x confirmed empirically** - frame-sampled T0
  182->273 and TA 91->136 (both exactly 1.5x at SPD=91), replacing retail's 2x, and returning on
  clear. The old "game owns the SPD word" blocker is resolved (PHASE-C): the exe computes SPD from
  the config input byte 0x8009D7BC at battle init, so all three settings are live - frame-sampled
  T0 = 2*SPD at SPD 273/91/54 (546/182/108, exact; the old "272" was off-by-one), CLK advances by
  SPD per running frame, the gauge fills in T0 units. PHASE-D watchpoints pinned the hunk's role:
  a status-change recalculation path (re-runs via the 0x800AA434 caller), not a per-frame writer -
  the sustained triple (T0=2*SPD, TA=SPD) comes from the engine's own init, invisible to the CPU
  watchpoint (canary-proven alive). **Closed 2026-12-14 (PHASE-E):** forcing status-word bit 9
  (the hunk's DS/Slow-numb gate) on e0 lands the triple (SPD, SPD>>1) exactly at all three
  settings - (273,136)/(91,45)/(54,27) at SPD 273/91/54 - on the first SIDE flip after the clock
  starts (f=18264 in all three runs), and the acting side's gauge adds TA per running frame
  (273 -> 136/frame at the fastest setting), i.e. the 4x / 1.34x / 0.79x claim lands as gauge
  accumulation. Runs `work/qa_timerrate/runE0/runE128/runE254`, probe PHASE=E, analyzer
  `analyze_bit9.py`. Caveat: the bit is RAM-forced, not a natural cast; the hunk base-path
  TA=SPD>>1 remains never-observed (engine init owns the sustained base pair) and is not part of
  the claim.
- Queued improvements (user-approved 2026-12-09; #1 shipped in v1.6.2; #2 NEVER shelved per user
  ruling 2026-12-14 - active, the RAM-lever push is closed but the §7 code-hook path is greenlit,
  see the ffwd bullets above; #3 dropped by user 2026-12-10, note below):
  - **#2 Fast-forward hold for limits/summons - ACTIVE, never shelved (user ruling 2026-12-14;
    qa_ffwd_u proved the RAM pump dead on hardware 2026-12-11 and the RAM-lever push closed
    2026-12-12, but shelving is forbidden - the §7 code-hook path is the go-forward, see the
    ffwd bullets above).** The 2026-12-10 design record follows; its qa_ffwd26 release gate never
    ran:
    `tools/ffwd_port.py` (edit 5, 91-word cave at 0x800D152C in the asserted-zero padding):
    holding L1+R1 in battle makes the battle clock advance 9x per rendered frame, so cinematics
    (limits, summons) run at 9x with the damage numbers still shown. The hook is a jal over the
    clock store itself (0x800A3864, `sw $r2,0x39e4($r1)` - the only immediate-form store of the
    battle accumulator 0x800F39E4 in RAM, behind the tick's `0x800F39E0==0` gate, so it runs
    every frame while the menu is closed - exactly the animation windows worth skipping); while
    the chord is held the cave adds 8x the battle-speed word (0x800F7DA6) to $t0 and redoes the
    store from it. No tick re-entry: a nested call re-runs the input dispatch at 0x800A4A80 and
    would duplicate button edges. The chord is read off the pad hardware, one SIO0 transaction
    per entry (01 42 00 00 + four 8-bit reads, bounded RXRDY spin, timeout = released): every
    cached pad word is frozen inside battle's closed-menu animation windows (qa_ffwd23-25 read
    the EXE held-mask unmoved through held chords), so nothing in RAM can gate this. The cave
    saves its scratch below a moved $sp, parks the saved CR in its own slot, never writes game
    memory and never touches $v0/$r2. Wired into `sac_atb.py`, pinned by `verify_final`,
    unit-tested by an interpreter of the emitted cave (`tools/tests/test_ffwd_port.py`, 9 tests:
    chord held pumps 9x and restores everything; released leaves the store alone; RXRDY timeout
    falls through; branches keep their register field). Facts behind the design:
    - The first site (0x800A3934, inside the dead variant at 0x800A38FC) is never executed -
      correct, and still true: that function has no caller (qa_ffwd8-11).
    - The poke tests (qa_ffwd16/18) that "proved" the accumulate at 0x3844-0x3864 never runs
      are VOID: PCSX-Redux's dynarec does not invalidate cached blocks against raw RAM pokes,
      so a poked jal fires only when a block is retranslated (the single D_ENT) while the
      original code keeps running from cached blocks. Every "site never executed" conclusion
      from pokes is void; the only valid kind of hook evidence is a hook baked in at build time.
    - Disassembly (2026-12-10): the accumulate at 0x3848-0x3860 is gated by the `bnez` at
      0x3840 on 0x800F39E0 (the current-actor word) and the store at 0x3864 is its only write;
      with the menu open the gate skips both, so the hook is silent behind menus.
    - RAM/pointer scans (qa_ffwd15/17) stand: one copy of each word in RAM, no external
      pointer reaches the tick - consistent with the store being the only live writer.
    The unit interpreter caught four real defects before any emulator run: branch resolution
    masked the rs field off beqz/bnez (every gate read $r0); the saved CR never reached the
    stack (slot 16 holds the caller's $t8 - CR now parks in slot 28 and the restore reads it
    instead of read-modify-writing the live CR); the test fake SIO mapped the button halfword
    onto pad bits 16-31 (it is 16-bit: writes 3/4 carry bits 0-7/8-15); the redone store ran
    after the pops had restored $t0. qa_ffwd22's hang and phantom pump had the same two roots
    (branch mask, plus debug counters written into padding that is game scratch at runtime).
    Next: qa_ffwd26 cold boot on the rebuilt set-A disc 1, chord held - expect acc ~9x the
    un-held rate inside the chord windows only, no hang, battles otherwise normal. Release and
    tag only on that; otherwise revert and document. A Start press is rejected as the key
    (qa_limitrun5: raises the engine's Pause badge and stalls the episode). Chord-only gate is
    a shortcut (module docstring).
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
    limit/summon animation exists to skip or observe. The forced-limit workaround is now also
    ruled out for cinematics (`work/qa_limitforce`): byte-forced limit state shows the LIMIT row +
    submenu on vanilla SAC too, but confirming never starts the animation - the executor reads
    beyond the party struct. Resolved 2026-12-10: the user's endgame save state plus the
    four-circle recipe reach a legitimate limit (qa_limitrun3-5), so #2 can now be developed
    against a real cinematic.
  - **#1 Limits/counters pause the clock - SHIPPED in v1.6.2 and now positively confirmed
    on-screen** (the 0x32C0 function rewrite, the module's own bytes): `work/qa_limitrun3/4` from
    the user's endgame save - in Wait the clock stays frozen from the confirm through the
    cinematic, the on-screen damage numbers and the victory; with the mode word forced to Active
    (menu-hold off) 90 of 91 window samples stay frozen, the one running frame being the
    confirm->queue gap. What stays unverified: gauge consumption (the forced entity gauge bytes
    are not the consumed gauge) and counters (no counter episode observed; the same rewrite
    queues them).
  - **#3 Compressed dead time - NOT DOING (user decision 2026-12-10).** Record of the decision:
    #2's tick pump is the mechanism that would serve #3 if it is ever revived (the same pump,
    gated on the cluster being static, removes idle frames). The analysis that stands: the
    animation clock is the wrong lever for dead time (it is idle during dead time), and an
    unbounded K degenerates to a fixed turn queue. No RE work planned.

## Where the detail lives

`docs/history.md` - the whole phase log: the Chicago font swap, the R06g color port, the damage-cap
BATINI port, `psxkit` as its own submodule, the kernel wording pass, the field wording pass and its
window growth, the drafting queue, both earlier releases, the color-coverage fix, the v1.5.0 CTB
Wait section (root cause, wrong turns kept, verification chain), the v1.6.0 ATB port (what ports
of the module, what stays out and why, the verification chain), the v1.6.1 Wait-by-default
(mechanism trace, consumer-side flip, exe patch, no-force QA) and the v1.6.2 limits/counters
pause (the 0x32C0 port, the forced-limit QA ship gate).
`work/color-audit.md` - the color audit: findings F1-F10, the fix, the rebuild gates.
`docs/skill-gotchas.md` - the PS1/ff7tools/emulator traps worth remembering.
`docs/draft-brief.md` - the drafter's brief.