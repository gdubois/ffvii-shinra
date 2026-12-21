"""dssummon.py - drive a summon cast on DuckStation for the ffwd A/B coverage.

Summon-class door of the never-shelve ruling (2026-12-14): the menu-span
clock amplifier is class-agnostic, but hardware coverage must include
summons, not only limits. The save (saves/summon.mcr, user-provided) carries
summon materia on Cloud/Barret/Tifa; this driver loads it from the title
menu, walks out of the save room into an encounter zone, rolls a battle and
drives the command menu into the magic list and a cast, sampling the
cutscene clock across the animation so the patch arm can be compared with
the control run.

Every decision point logs a screenshot into --out so the tap recipe can be
refined offline from the shots instead of guessed.

    python tools/qa/dssummon.py --out work/qa_summon --ffwd
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsepisode as ep
import dsinput
import dsmcp
import dsscreen


def load_save(
    mcp: dsmcp.MCP, log, probe: Path, seconds: float, slot: int = 1, card: int = 1
) -> bool:
    """Take the title menu to Continue and confirm, verifying each step.

    The hand starts on New Game when a save exists (measured 2026-12-17),
    so one down-tap reaches Continue; the confirm is followed by a shot
    because the save panel (if any) and the field look nothing alike.
    ``card`` picks the memory card on the mini screen (hand starts on
    Slot 1); ``slot`` picks the File number on the full screen (hand
    starts on File 01). The user's target save lives on card 2.
    """
    for i in range(12):
        hand = ep.menu_hand(mcp, probe)
        log.write(f"title hand={hand} t={time.monotonic():.1f}\n")
        if hand == "continue":
            break
        if hand is None:
            # Boot still settling (sum_diag): retry, don't abort.
            time.sleep(1.0)
            continue
        ep.tap(ep.PAD_DOWN)
        time.sleep(0.8)
    else:
        log.write("hand never reached Continue\n")
        return False
    # A void confirm leaves the title up (runs 11-12: 60 s of 'dark'
    # screenshots that were the title all along). Re-tap until the hand
    # is gone, so the slot loop only ever sees the load sequence.
    for _attempt in range(3):
        ep.tap(ep.PAD_CIRCLE)
        time.sleep(2.0)
        if ep.menu_hand(mcp, probe) is None:
            break
        log.write("Continue confirm void, retrying\n")
    else:
        log.write("Continue never left the title\n")
        return False
    # Continue opens two slot screens in a row with no fade between them:
    # the mini panel (top-bar scene class) and the full "Please select a
    # save file" screen, which reads 'other' (its panels are not the top
    # bar's blue). Sequence state separates them from the field: 'other'
    # straight after a slot tap is the full screen and needs one circle;
    # 'other' after the load fade (dark) is the field. The cap keeps a
    # missed fade from tapping the field forever.
    deadline = time.monotonic() + seconds
    i = 0
    navigated = {"mini": False, "full": False}
    circled = {"mini": False, "full": False}
    full_circles = 0
    dark_after_full = False  # load fade after the full confirm: next shot is the field
    while time.monotonic() < deadline:
        i += 1
        shot = probe.with_name(f"load_{i}.png")
        mcp.shot(shot)
        scene = dsscreen.scene(shot)
        log.write(f"load scene={scene} t={time.monotonic():.1f}\n")
        if scene == "dark" and circled["full"]:
            dark_after_full = True
        elif dark_after_full:
            # The Save Point dialog on the field classifies as 'slot'
            # (blue panel + white text, run 13); the fade, not the
            # scene class, is the reliable field signal here.
            return True
        if scene == "slot":
            # Two slot screens in a row with no fade between them; each
            # starts on its first entry (Slot 1 / File 01, measured
            # 2026-12-20), so navigate each to its target. A void DOWN
            # leaves the hand put: re-tap until the shot visibly changes.
            # The glove move is ~0.1% of pixels, under the 1% default
            # floor, so the check uses 0.1% (static frames are
            # byte-identical, so any change is a real move).
            kind = dsscreen.slot_kind(shot)
            target = card if kind == "mini" else slot
            if not navigated[kind]:
                # Walk down one row at a time, verifying the hand's row
                # directly: the glove sprite bobs, so whole-frame differ
                # fires on idle animation and re-taps overshoot.
                row = dsscreen.glove_row(shot, kind)
                # Bounded: a session whose DOWN taps never land (pad flaky
                # per session) must fail fast, not spin on the while.
                for _step in range(8):
                    if row >= target:
                        break
                    # Slot screens drop short holds like the circles do
                    # (circletest2, 2026-12-20): DOWN at 80 ms went void
                    # eight times in a row while 400 ms circles landed.
                    ep.tap(ep.PAD_DOWN, hold_ms=400)
                    time.sleep(0.4)
                    mcp.shot(shot)
                    row = dsscreen.glove_row(shot, kind)
                if row < target:
                    log.write(f"could not reach row {target} on {kind} (at {row})\n")
                    return False
                navigated[kind] = True
            if kind == "full":
                full_circles += 1
                if full_circles > 3:
                    # Confirming an Empty file is ignored: landing on one
                    # (overshoot) stalls forever, so fail fast instead.
                    log.write("full-screen confirm ignored (Empty file?)\n")
                    return False
            # Slot screens drop short confirms: 6-frame MCP / 200 ms Qt
            # circles were void while 12 frames landed (circletest2,
            # 2026-12-20), so confirms hold 400 ms here.
            ep.tap(ep.PAD_CIRCLE, hold_ms=400)
            circled[kind] = True
        elif scene == "other" and circled["full"]:
            # 'other' right after a slot tap is the full screen fading in;
            # 'other' after the full-screen confirm is the field.
            return True
        time.sleep(1.0)
    log.write("save never left the slot screen\n")
    return False


def walk_to_battle(mcp: dsmcp.MCP, log, seconds: float, out: Path | None = None) -> bool:
    """Walk the measured No.5 Reactor route until the battle panel appears.

    The summon save spawns on the upper catwalk (railing behind, so UP is
    walled); DOWN 20 s descends the ramp to the core walkway, then LEFT
    segments roll the encounter (measured 2026-12-20: battle on the sixth
    7 s LEFT segment). Requires Pad1 = StandardController; with
    AnalogController the emulator sees the press but the field loop never
    moves (verified 2026-12-20, ctlstate probe).
    """
    # The spawn shows the Save Point dialog, which is modal: every walk
    # tap is void until it is confirmed (run 14 walked 300 s in place).
    # On the field a 'slot' classification is the dialog (blue panel +
    # white text), so confirm until it clears; no dialog means no tap.
    if out is not None:
        for _ in range(3):
            mcp.shot(out / "walk_dialog.png")
            if dsscreen.scene(out / "walk_dialog.png") != "slot":
                break
            ep.tap(ep.PAD_CIRCLE)
            time.sleep(1.0)
    deadline = time.monotonic() + seconds

    def poke_bars() -> None:
        for p in ep.PARTY:
            mcp.write_mem(p + ep.BAR_OFF, bytes([0xFF]))

    seen_mode1 = False

    def poke_if_battle() -> bool:
        # The menu builder reads the bars during the battle load,
        # before MODE flips to 1 (ctrl40: bars held at 0xFF through
        # MENU==1, still no LIMIT row). So poke continuously through
        # the walk - the field never reads PARTY+0x0F - and return
        # on the MODE->1 transition.
        nonlocal seen_mode1
        poke_bars()
        if mcp.read_mem16(ep.MODE) == 1 and not seen_mode1:
            seen_mode1 = True
            log.write(f"MODE->1 (bars pre-poked) t={time.monotonic():.1f}\n")
            return True
        return False

    def tap_polling(key: str, hold: int) -> bool:
        remaining = hold
        while remaining > 0:
            ep.tap(key, min(500, remaining))
            remaining -= min(500, remaining)
            if poke_if_battle():
                return True
        return False

    if tap_polling(ep.PAD_DOWN, 20000) or tap_polling(ep.PAD_LEFT, 6000):
        return True
    seg = 0
    # The walkway runs diagonally: LEFT alone pins Cloud at its end and
    # the encounter roll is stochastic, so alternate LEFT/DOWN to keep
    # the party moving along it and check the battle panel per segment.
    while time.monotonic() < deadline:
        for key, hold in ((ep.PAD_LEFT, 5000), (ep.PAD_DOWN, 3000)):
            if time.monotonic() >= deadline:
                break
            if tap_polling(key, hold):
                return True
            seg += 1
            if out is not None:
                mcp.shot(out / f"walk_{seg:02d}.png")
                if dsscreen.is_battle(out / f"walk_{seg:02d}.png"):
                    return True
            log.write(f"walk seg {seg} {key} t={time.monotonic():.1f}\n")
    return False


def cast_summon(mcp: dsmcp.MCP, log, probe: Path, seconds: float, ffwd: bool,
                summon: bool = False) -> list[int]:
    """Open the command menu and fire the LIMIT (or SUMMON) cast.

    The menu opens with the hand already on the LIMIT row (bars
    pre-poked from field entry, since the menu builder reads them
    during battle load). MENU then walks 1 -> 0/0x0018 -> 1 -> 0
    -> 0x001b (submenu) -> 0xffff (cast); 0 and 0x0018 are
    confirm-pending transitions, not locks, and 400 ms holds
    progress every state (probe_lock18, runs 18-19). The cast
    uses the same cutscene clock as a summon, so it is the
    episode vehicle for the A/B. With ``summon`` the hand is
    walked one row down to Sum first (ctrl43: a DOWN moved it to
    Sum); the submenu walk is then the same state machine.
    """
    # Menu-closed CLK rate: the amp-menu hook arms on any 30-frame
    # menu-closed span, so battle opening (menu hidden) may amplify
    # the clock outside the episode window (patch12: enemy acts
    # within 0.6 s of menu open, submenu presses all void).
    for _ in range(5):
        time.sleep(0.5)
        log.write(f"pre-menu CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x} t={time.monotonic():.1f}\n")
    opened = ep.open_menu(mcp, 180.0, log)
    if opened is None:
        # The intro can outlast one window (patch6: blank gray
        # frame, menu never opened); retry passively once before
        # giving up. Measured 2026-12-21: the intro took 5 s,
        # ~96 s and ~141 s across three runs on the same build -
        # emulator speed, not the hook - so the window must be
        # generous. Do NOT tap to diagnose here: pad activity
        # stalls the intro itself, and a tap-based pad-word read
        # after release misses the decode anyway.
        mcp.shot(probe.with_name("menu_retry.png"))
        opened = ep.open_menu(mcp, 180.0, log)
    if opened is None:
        log.write("command menu never opened\n")
        return []
    log.write(f"menu open t={time.monotonic():.1f}\n")
    if summon:
        # Hand starts on Limit; DOWN lands on Sum (ctrl43). Verify
        # the row actually moved: a tap during the enemy's
        # "Side attack!" lock is void (measured 2026-12-21: hand
        # still on Limit after one tap), so re-tap until the glove
        # centroid reads in the Sum band [0.86, 0.92) (Limit/Magic
        # sit below 0.85, Item above 0.92, in both menu shapes).
        # MCP-only steps: the alternating Qt tap is void on the field,
        # and a 24 frame hold auto-repeats, moving two rows past the
        # Sum band (2026-12-21). An 8 frame hold moves exactly one
        # row; re-read the glove centroid each attempt and converge.
        key = "down"
        for _attempt in range(8):
            mcp.press(key, 8)
            time.sleep(0.6)
            mcp.shot(probe.with_name("summon_row.png"))
            gy = dsscreen.glove_y(probe.with_name("summon_row.png"))
            log.write(f"summon nav glove_y={gy} attempt={_attempt} key={key}\n")
            if gy is not None and 0.86 <= gy < 0.92:
                break
            key = "up" if (gy is not None and gy >= 0.92) else "down"
        else:
            log.write("hand never reached Sum; aborting rather than firing a Limit\n")
            return []
        log.write(f"summon row reached t={time.monotonic():.1f} menu={mcp.read_mem16(ep.MENU):#06x}\n")
    # Fast rounds: the menu opens with the hand already on Limit
    # (ctrl43: a DOWN moved it to Sum, whose confirm is a no-op), so
    # fire three 30-frame confirms directly. The enemy's "Side
    # attack!" locks the menu for ~2 s; a slow screenshot-per-step
    # navigation (patch3/4/5) always lost the race.
    # Press until the cast fires: MENU 1 -> 0x0018 (confirm-pending
    # transition) -> 1 -> 0 -> 0x001b (submenu) -> 0xffff (cast).
    # 0x0018 is NOT an enemy-acting lock: probe_lock18 (2026-12-21)
    # drove it with 400 ms holds; waiting on it stalls forever.
    # The hook amplifies only while L2 is held (2026-12-20 ruling), so
    # hold it through the cast + sample window; --ffwd off measures the
    # same cast at retail rate. Hold via the MCP bus: Qt key injection
    # is dead on the field (2026-12-21: PostMessage and SendInput both
    # read pad 0x0 while MCP press_button moves the party), so the
    # confirm tap is MCP-only too. L2 goes down only once the cast
    # has fired (menu closed): held during the submenu, circle
    # never confirms (measured 2026-12-21).
    l2_held = False
    try:
        def _trace(tag: str) -> None:
            log.write(f"{tag} CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                      f"menu={mcp.read_mem16(ep.MENU):#06x} t={time.monotonic():.1f}\n")

        for round_no in range(4):
            # A submenu left open by a backed-out confirm (0x7/0x1b)
            # is retried in place; open_menu is only for a closed menu.
            if mcp.read_mem16(ep.MENU) not in (1, 0x0018, 0x0007, 0x001b, 0) \
                    and ep.open_menu(mcp, 20.0, log) is None:
                log.write("menu never reopened\n")
                break
            # MENU word: 1 = interactive menu, 0x0018/0 = confirm-pending
            # transitions after a confirm, 0x0007 = Sum submenu open,
            # 0x001b = Limit submenu open. 400 ms (24-frame) holds
            # progress every state (probe_lock18, run 18).
            seen_submenu = False
            ffff_streak = 0
            # Confirms are flaky per press (measured 2026-12-21:
            # up to 4 void presses, then a back-out to 0x0001, then
            # the cast on the reopen); 20 attempts absorb that.
            for attempt in range(20):
                menu = mcp.read_mem16(ep.MENU)
                _trace(f"round {round_no} poll {attempt}")
                if menu in (0x0007, 0x001b):
                    seen_submenu = True
                # A single FFFF read is a menu transition, not a
                # cast (control arm, 2026-12-21: broke on a 1-poll
                # FFFF, then sampled normal battle). Require two
                # consecutive FFFF reads.
                ffff_streak = ffff_streak + 1 if menu == 0xffff else 0
                if seen_submenu and ffff_streak >= 2:
                    # Cast fired: L2 goes down only now. Held during
                    # the submenu, circle never confirms (measured
                    # 2026-12-21: 3x 36f void with L2, fires without).
                    if ffwd and not l2_held:
                        mcp.call("press_button", button="l2",
                                 duration_frames=60 * int(seconds) + 1800)
                        l2_held = True
                    break  # menu closed, animation running
                if menu in (0, 1, 0x0018, 0x0007, 0x001b):
                    # The main menu opens the submenu on 24 frames; the
                    # settled submenu confirm needs 36 frames (600 ms):
                    # 24f reads void there (measured 2026-12-21:
                    # 24f -> 0x0, 36f -> 0xffff cast). Confirms are
                    # eaten while the submenu hand sits still: every
                    # third void attempt nudges DOWN first (DOWN then
                    # circle fired in the 2026-12-21 probe).
                    if seen_submenu and attempt % 3 == 2:
                        mcp.press("down", 8)
                        time.sleep(0.4)
                    mcp.press("circle", 36 if seen_submenu else 24)
                    time.sleep(0.4)
                else:
                    time.sleep(0.4)
            # No round-end break: a lone FFFF is a transition. The
            # next round re-polls and the streak gate decides.
        # Sample immediately at cast-fire: the FFFF span is ~2 s, so a
        # screenshot first would miss most of it. Sample before the shot.
        pcs = ep.sample_clock_span(mcp, seconds, log)
        mcp.shot(probe.with_name("limit_confirm.png"))
    finally:
        if l2_held:
            mcp.call("release_button", button="l2")
    log.write(f"clock deltas: {pcs}\n")
    return pcs


def run(out: Path, seconds: float, ffwd: bool, summon: bool = False) -> list[int]:
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    dsinput.offscreen(dsinput.find_hwnd())
    mcp = dsmcp.MCP()
    mcp.initialize()
    ep.set_mcp(mcp)
    with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
        log.write("connected via the MCP bus\n")
        if not ep.pad_alive(mcp, log):
            log.write("pad dead: whole-session void injection\n")
            return []
        if not ep.skip_credits(mcp, log, probe, 150.0):
            log.write("credits never skipped\n")
            return []
        # 60 s was not enough twice on the r07 build: the post-confirm
        # black phase ran past the cap before the field faded in.
        # 2026-12-21: black phase measured ~9-10 min on this machine
        # (archived run faded in at ~7 s), so cap at 700 s.
        if not load_save(mcp, log, probe, 700.0):
            return []
        log.write(f"field reached t={time.monotonic():.1f}\n")
        # measured reactor route; up to 300 s covers the encounter roll
        if not walk_to_battle(mcp, log, 300.0, out):
            log.write("battle never started\n")
            return []
        log.write(f"battle started t={time.monotonic():.1f}\n")
        mcp.shot(probe.with_name("battle.png"))
        # Bars were poked in walk_to_battle at MODE==2 (LIMIT row).
        log.write(f"battle started mode={mcp.read_mem16(ep.MODE):#06x} "
                  f"readback={[mcp.read_mem(p + ep.BAR_OFF, 1)[0] for p in ep.PARTY]} "
                  f"t={time.monotonic():.1f}\n")
        return cast_summon(mcp, log, probe, seconds, ffwd, summon=summon)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("work/qa_summon"))
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--ffwd", action="store_true", help="hold fast-forward during the cast")
    ap.add_argument("--summon", action="store_true",
                    help="cast a summon (hand walked to Sum) instead of a Limit")
    a = ap.parse_args()
    pcs = run(a.out, a.seconds, a.ffwd, summon=a.summon)
    print(f"episode clock samples={len(pcs)} total={sum(pcs)}")
    return 0 if pcs else 1


if __name__ == "__main__":
    raise SystemExit(main())