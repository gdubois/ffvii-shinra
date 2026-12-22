# ffwd driver skip-frames investigation - plan (fresh-session entry point)

> **Do not start this work until a fresh session picks it up.** This document
> is the plan only: the question, the measured facts, the discriminators,
> the candidate shapes, and the safety gates. Evidence lives in
> `docs/ffwd-re-findings.md` (Sessions 17-35) and `docs/ffwd-re-handoff.md`.
> Shipped state: `docs/status.md`. Never-shelve ruling (2026-12-14) stands;
> coverage must include summons, not only limits.

## 1. The question

Can the episode driver be made to **advance several script steps per frame
when it is behind** (clock ahead of script position), so a Limit/Summon
cast *feels* faster - instead of only removing clock-waits?

## 2. Measured facts (do not re-measure)

- The shipped lever amplifies one store: the dispatcher `0x8003D828` adds
  +1 to the cutscene clock `0x80051568` per call; the cave at `0x8004A700`
  (hooked over the store at `0x8003D854`) stores clock+AMPLIFY when armed
  (L2 held, 30+ consecutive menu-closed frames, `EP_WORD==2` on the
  `0x0018` phase). AMPLIFY is **4** (reverted from 8, Session 36).
- Same cold-boot Limit cast, disc build (`probe_menu_open.py`):
  retail 8.2 s / 474 clock counts; 8x clock 6.7 s / 2,952 counts.
  The clock ran 6.2x ahead; wall time improved 18%. Fit:
  `wall = ~6.5 s frame-bound + ~1.7 s clock-wait / AMPLIFY`.
  **The driver is frame-capped at ~1 step/VBlank, not tick-driven.**
  An unbounded catch-up model ("advance as many steps as ticks since the
  last render") is falsified: 8x ticks would have finished in ~1 s.
- The clock is decoupled from animation (handoff address map). The
  dispatcher fires 8 callbacks from table `0x80051548`; the episode
  driver is one of them, stepped once per dispatcher call. The other
  7 callbacks are unidentified; amplifying the clock outside an episode
  hangs the game (force-shape test, Session 17), so clock consumers use
  unit-step/equality assumptions somewhere.

## 3. Discriminators (cheapest first)

1. **Callback-table dump** - `tools/qa/probe_cbtbl.lua` dumps the 8 slots
   plus `ST`/`EP`/`CLK`. Its clock gate (`0 < clk < 0x100000`) never fired
   in Session 19 because JIT runs stalled at f400-500 before the battle
   (f3000+). First job: find why today's JIT runs stall (emulator binary
   unchanged since Dec 13; old runs flowed to f18776 with the same binary
   and route shape `3000,-`). Do not relax the gate until the stall is
   explained - a heartbeat dump from f3000 is the fallback.
2. **Static identification** - disassemble each callback slot in the exe
   (boot exe `SCUS_941.63`, load `0x80010000`, text offset `0x800`;
   capstone 6.0.0 / Ghidra 12.2 per `docs/skill-gotchas.md`). The driver
   is the callback that reads `0x80051568` (lui `0x8005` + lw/lhu `0x1568`)
   and walks a script/event table. Census the clock readers first
   (Session 18 pattern) to bound the search.
3. **Step structure** - in the driver, determine which of these it is:
   - (a) delta-loop: `steps = clock - last_clock`, loop, possibly clamped;
   - (b) one-command-per-call: processes a single script command per
     invocation, checks `clock >= next_event` to decide whether to step;
   - (c) position-by-delta with clamp: advances an internal position by
     `min(clock_delta, CAP)`.
   (a) with a clamp => raise the clamp. (b) => multi-invoke needs a
   reentrancy audit. (c) => raise CAP. If the driver never reads the
   clock delta at all, the pacing lives elsewhere (GPU list / second
   timer) - stop and re-scope.

## 4. Candidate shapes (only after step 3)

- **Raise a clamp / CAP** in the driver when armed (span + L2 + EP, same
  gate as the clock cave). Smallest change; reuses the existing arm
  machinery. Risk: consumers assuming <=1 step/frame (GPU priming,
  sound triggers, input latch).
- **Re-invoke the driver callback N times per frame** from a cave hook on
  the dispatcher call, while armed and while `clock` is ahead of the
  script position (lag > 0). Needs: the callback's register/stack
  contract, whether it is reentrant, and whether it reads input or
  submits GPU state per call. This is the shape that can feel 8x.
- **Skip rendered frames, not script steps** (drop VBlank presentation
  during episodes). Only if step 3 shows the script already runs ahead
  of presentation. Do not assume; verify with a frame-counter probe.

## 5. Safety gates (all required before anything ships)

1. Mid-episode restore on PCSX-Redux (JIT) and DuckStation cold boot,
   Limit AND summon casts (summon cold boot still needs a pre-battle
   field save - `--walk pad`/`reactor` on `epsxe000.mcr` found no
   encounter; see Session 35).
2. No hang when L2 is released mid-cast, held through menu-open phases
   (`0x0001`/`0x0018`/`0x001B`), or held across an enemy attack.
3. Clock consumers: re-run the force-shape hang test at the new step
   rate; unit-step/equality consumers must not be reachable while armed.
4. Full suite: `pytest tools/tests psxkit/tests`, ruff, mypy; kernel
   1680/1680 x3; `verify_final.py`; `verify_field_text.py`; cave byte
   check in all six bins (SITE word + amp addiu present, no stale
   `+7`).

## 6. Explicitly closed (do not re-walk)

- Clock amplification beyond 4x (Session 35: saturates at ~18%).
- RAM-resident levers, state-word forcing, windowless shapes - closed
  in the handoff dead-end map.
- `0x0018` with `EP_WORD==2` amplifies (injection-proven); the
  `EP_WORD==3` reseed variant is unobserved on disc - only revisit if
  the driver work touches the `0x0018` gate.
- Poke evidence is void on dynarec. `--debugger` freezes at ~f2200 on
  the Junon state; JIT has no hardware watchpoints.
