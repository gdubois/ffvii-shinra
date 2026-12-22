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
import os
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
    # Load fade after any confirm: the field that follows can stay
    # 'dark'-classified for a long stretch (Temple mist, ff7save36
    # 2026-12-22: field frame still 'dark' at shot 100), and the
    # full screen itself may classify as 'mini', so gate on the
    # dark streak, not on which screen was circled.
    dark_streak = 0
    while time.monotonic() < deadline:
        i += 1
        shot = probe.with_name(f"load_{i}.png")
        mcp.shot(shot)
        scene = dsscreen.scene(shot)
        log.write(f"load scene={scene} t={time.monotonic():.1f}\n")
        if scene == "dark" and any(circled.values()):
            dark_streak += 1
            if dark_streak >= 20:
                return True
        elif dark_streak >= 1:
            # First non-dark frame after the fade is the field -
            # even a 'slot'-classified Save Point dialog (blue
            # panel + white text, run 13); the fade, not the
            # scene class, is the reliable field signal.
            return True
        else:
            dark_streak = 0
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


def poke_bars(mcp: dsmcp.MCP) -> None:
    """Fill every party member's limit bar (menu builder reads bars
    during the battle load, before MODE flips; the field never
    reads PARTY+0x0F)."""
    for p in ep.PARTY:
        mcp.write_mem(p + ep.BAR_OFF, bytes([0xFF]))
        if os.environ.get("QA_POKE_EQUIP"):
            # Test whether Summon greying reads the weapon/armor bytes
            # during battle load (before the command list is built).
            mcp.write_mem(p + 0x1C, b"\x01\x01")


def _walk_overworld(
    mcp: dsmcp.MCP, log, seconds: float, out: Path | None, poke: bool,
    directions: tuple[str, ...] = (ep.PAD_DOWN, ep.PAD_LEFT, ep.PAD_UP,
                                   ep.PAD_RIGHT),
) -> bool:
    """Alternate 3 s holds in `directions` until MODE flips.

    The world map rolls encounters on sustained movement, so each
    hold polls MODE every 500 ms (poke_if_battle) and returns on
    MODE->1. No screenshot gate: overworld frames have no battle
    panel until the intro, and MODE is the reliable signal.
    """
    # The Save Point dialog is modal (every hold void until
    # confirmed, attempt_2 2026-12-22) and can re-trigger
    # mid-walk when the party steps onto the save point
    # (qa_shiva_ctrl2), so dismiss before every hold.
    def dismiss() -> None:
        if out is None:
            return
        for _ in range(3):
            mcp.shot(out / "ow_dialog.png")
            # scene() calls this frame 'dark' (panel outside
            # SLOT_PANEL), so the dialog needs its own detector.
            if not dsscreen.is_savepoint_dialog(out / "ow_dialog.png"):
                return
            # Short circles are void on this dialog too (qa_shiva_ctrl3:
            # dialog up at seg 8 despite dismisses); slot screens need
            # 400 ms, so the dialog gets the same. Then step UP off the
            # save point: the spawn tile IS the save point (load_field,
            # Cloud standing on the glow), so standing still re-triggers
            # the message, and DOWN walks back onto it - ctrl5 trapped
            # itself for 72 segments that way. UP leaves the tile.
            ep.tap(ep.PAD_CIRCLE, hold_ms=400)
            ep.tap(ep.PAD_UP, hold_ms=500)
            time.sleep(1.0)

    deadline = time.monotonic() + seconds
    seen_mode1 = False

    def hold(key: str, ms: int) -> bool:
        nonlocal seen_mode1
        remaining = ms
        while remaining > 0:
            ep.tap(key, min(500, remaining))
            remaining -= min(500, remaining)
            if poke:
                poke_bars(mcp)
            if mcp.read_mem16(ep.MODE) == 1 and not seen_mode1:
                seen_mode1 = True
                log.write(f"MODE->1 (overworld) t={time.monotonic():.1f}\n")
                return True
        return False

    seg = 0
    while time.monotonic() < deadline:
        for key in directions:
            if time.monotonic() >= deadline:
                break
            dismiss()
            if hold(key, 3000):
                return True
            seg += 1
            if seg % 8 == 0:
                log.write(f"overworld seg {seg} {key} t={time.monotonic():.1f}\n")
                if out is not None:
                    mcp.shot(out / f"ow_{seg:02d}.png")
    return False


def walk_to_battle(
    mcp: dsmcp.MCP, log, seconds: float, out: Path | None = None, poke: bool = True,
    mode: str = "reactor",
) -> bool:
    """Walk until a battle starts; route depends on `mode`.

    reactor: the measured No.5 Reactor route. The summon save spawns on
    the upper catwalk (railing behind, so UP is walled); DOWN 20 s
    descends the ramp to the core walkway, then 7 s LEFT segments
    roll the encounter. Requires Pad1 = StandardController; with
    AnalogController the emulator sees the press but the field loop
    never moves (verified 2026-12-20, ctlstate probe).

    overworld: for a world-map save (e.g. ff7save57 next to Junon).
    Encounters roll fast on the world map, so alternate 3 s holds in
    the four directions with MODE polls. The party is high level, so
    a random encounter is safe.
    """
    if mode == "pad":
        # Airship-pad spawn (epsxe000.mcr File 01, Disc 3): Cloud
        # stands beside the Highwind on a cliff. DOWN launches the
        # airship (no encounters in flight, qa_epsxe3_ctrl) and UP
        # runs into town (no encounters indoors, qa_epsxe3_pad_ffwd2
        # in a shop by segment 56); only the grass strip between
        # pad and town rolls encounters. So: long continuous holds
        # (no screenshots between taps - the encounter counter
        # needs sustained movement), never DOWN.
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            for key in (ep.PAD_UP, ep.PAD_RIGHT, ep.PAD_LEFT):
                if time.monotonic() >= deadline:
                    break
                hold_until = min(time.monotonic() + 20.0, deadline)
                while time.monotonic() < hold_until:
                    ep.tap(key, 500)
                    if poke:
                        poke_bars(mcp)
                    if mcp.read_mem16(ep.MODE) == 1:
                        log.write(
                            f"MODE->1 (pad {key}) t={time.monotonic():.1f}\n")
                        return True
        return False
    if mode in ("overworld", "field"):
        return _walk_overworld(mcp, log, seconds, out, poke)
    # The Save Point dialog is modal: every walk tap is void until it
    # is confirmed (run 14 walked 300 s in place). It can trigger
    # mid-walk too - the spawn sits next to the save point and DOWN
    # walks onto it (qa_shiva_ctrl2: dialog up at walk_20) - so
    # dismiss before every segment.
    def dismiss() -> None:
        if out is None:
            return
        for _ in range(3):
            mcp.shot(out / "walk_dialog.png")
            if not dsscreen.is_savepoint_dialog(out / "walk_dialog.png"):
                return
            # 400 ms + step UP off the save point (see
            # _walk_overworld.dismiss: DOWN re-enters the tile).
            ep.tap(ep.PAD_CIRCLE, hold_ms=400)
            ep.tap(ep.PAD_UP, hold_ms=500)
            time.sleep(1.0)

    dismiss()
    deadline = time.monotonic() + seconds
    seen_mode1 = False

    def poke_if_battle() -> bool:
        # The menu builder reads the bars during the battle load,
        # before MODE flips to 1 (ctrl40: bars held at 0xFF through
        # MENU==1, still no LIMIT row). So poke continuously through
        # the walk - the field never reads PARTY+0x0F - and return
        # on the MODE->1 transition.
        nonlocal seen_mode1
        if poke:
            poke_bars(mcp)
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

    if tap_polling(ep.PAD_DOWN, 20000):
        return True
    # DOWN reaches the walkway terminus (ctrl4/ctrl5); the
    # machine platform is up-right from there. No direction
    # alone rolls a battle: LEFT walks back up the diagonal
    # (ctrl3/6/7), RIGHT stalls on the walkway (ctrl4/5),
    # stepping moves ~0 px (ctrl2), and 300 s at 4x LEFT
    # rolled nothing (ctrl7). So climb UP then march RIGHT
    # into the machine platform, alternating - the Rear
    # Machine Gun trigger is positional there. Fall back to
    # LEFT segments up the diagonal once the terminus is
    # swept, in case the encounter timer only steps there.
    seg = 0
    keys = (ep.PAD_UP, ep.PAD_RIGHT) * 3 + (ep.PAD_LEFT,) * 2
    while time.monotonic() < deadline:
        dismiss()
        if tap_polling(keys[seg % len(keys)], 7000):
            return True
        seg += 1
        if out is not None and seg % 20 == 0:
            mcp.shot(out / f"walk_{seg:02d}.png")
            if dsscreen.is_battle(out / f"walk_{seg:02d}.png"):
                # is_battle false-fires on the reactor water glow
                # (attempt_0, 2026-12-22: field frame, party then
                # died unattended). Confirm MODE before stopping.
                for _ in range(20):
                    if mcp.read_mem16(ep.MODE) in (1, 2):
                        return True
                    time.sleep(0.5)
                log.write(f"walk seg {seg}: is_battle hit, MODE never "
                          f"flipped - false positive, keep tapping\n")
        if seg % 40 == 0:
            log.write(f"walk seg {seg} t={time.monotonic():.1f}\n")
    return False


def nav_to_sum(mcp: dsmcp.MCP, log, probe: Path) -> bool:
    """Walk the hand from the top row to Sum; True when glove_y is in band.

    MCP-only steps: the alternating Qt tap is void on the field, and a
    24-frame hold auto-repeats, moving two rows past the Sum band. An
    8-frame hold moves exactly one row; re-read the glove centroid
    each attempt and converge.
    """
    key = "down"
    for attempt in range(8):
        mcp.press(key, 8)
        time.sleep(0.6)
        mcp.shot(probe.with_name("summon_row.png"))
        gy = dsscreen.glove_y(probe.with_name("summon_row.png"))
        log.write(f"summon nav glove_y={gy} attempt={attempt} key={key}\n")
        if gy is not None and 0.86 <= gy < 0.92:
            return True
        key = "up" if (gy is not None and gy >= 0.92) else "down"
    log.write("hand never reached Sum\n")
    return False


def attack_turn(mcp: dsmcp.MCP, log, probe: Path) -> bool:
    """Pass this actor's turn with an Attack; True when the next menu opens.

    Used when the Sum confirm walk never fires for the active actor
    (Sum disabled for that actor in a scripted battle): the menu is
    locked to the turn holder, so the only way to reach another
    actor is to spend the turn. The target cursor starts on the
    (single) enemy, so one confirm selects it.
    """
    for _attempt in range(4):
        mcp.press("up", 8)
        time.sleep(0.6)
        mcp.shot(probe.with_name("attack_row.png"))
        gy = dsscreen.glove_y(probe.with_name("attack_row.png"))
        log.write(f"attack nav glove_y={gy}\n")
        if gy is not None and gy < 0.85:
            break
    else:
        log.write("hand never reached the top row for Attack\n")
        return False
    # Confirm the top row through the same flaky-confirm state
    # machine as the cast loop: 1/0x0018/0 -> 24f, submenu
    # (0x001a/0x0007) -> 36f, anything else (target select) ->
    # 36f. With bars poked full the top row is Limit, not Attack;
    # either cast passes the turn, which is all this helper needs.
    for _attempt in range(20):
        menu = mcp.read_mem16(ep.MENU)
        if menu == 0xffff:
            break
        mcp.press("circle", 36 if menu in (0x001a, 0x0007) else 24)
        time.sleep(0.4)
    else:
        log.write("top-row confirm never fired\n")
        return False
    deadline = time.monotonic() + 45.0
    closed = streak = 0
    while time.monotonic() < deadline:
        menu = mcp.read_mem16(ep.MENU)
        if menu != 1:
            closed = 1
        elif closed:
            streak += 1
            if streak >= 2:
                log.write(f"next menu open t={time.monotonic():.1f}\n")
                return True
        else:
            streak = 0
        time.sleep(0.5)
    log.write("next menu never reopened after Attack\n")
    return False


def _confirm_walk(mcp: dsmcp.MCP, log, ffwd: bool, seconds: float,
                  after_cast=None) -> tuple[bool, bool]:
    """Press circle until the FFFF streak gate fires a cast.

    Returns (fired, l2_held). L2 is armed on the first FFFF read and
    left held for the caller to release after sampling.
    """
    def _trace(tag: str) -> None:
        log.write(f"{tag} CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x} t={time.monotonic():.1f}\n")

    l2_held = False
    fired = False
    for round_no in range(4):
        # A submenu left open by a backed-out confirm (0x7/0x1b)
        # is retried in place; open_menu is only for a closed menu.
        if mcp.read_mem16(ep.MENU) not in (1, 0x0018, 0x0007, 0x001a, 0) \
                and ep.open_menu(mcp, 20.0, log) is None:
            log.write("menu never reopened\n")
            break
        # MENU word: 1 = interactive menu, 0x0018/0 = confirm-pending
        # transitions after a confirm, 0x0007 = Sum submenu open,
        # 0x001a = Limit submenu open. 400 ms (24-frame) holds
        # progress every state (probe_lock18, run 18).
        seen_submenu = False
        ffff_streak = 0
        # Confirms are flaky per press (measured 2026-12-21:
        # up to 4 void presses, then a back-out to 0x0001, then
        # the cast on the reopen); 20 attempts absorb that.
        for attempt in range(20):
            menu = mcp.read_mem16(ep.MENU)
            _trace(f"round {round_no} poll {attempt}")
            if menu in (0x0007, 0x001a):
                seen_submenu = True
            # A single FFFF read is a menu transition, not a
            # cast (control arm, 2026-12-21: broke on a 1-poll
            # FFFF, then sampled normal battle). Require two
            # consecutive FFFF reads.
            ffff_streak = ffff_streak + 1 if menu == 0xffff else 0
            # Arm L2 on the FIRST FFFF, submenu seen or not: the
            # cast animation starts there, and Braver's episode
            # is ~2 s - waiting for the second read missed it
            # entirely (ffwd arm, 2026-12-21: all deltas retail).
            # Cold boots never read the submenu word (1 -> 0xffff
            # directly), so the streak>=4 fallback armed ~3.5 s
            # into the episode and saw retail (2026-12-21). A
            # lone-FFFF transition arming L2 is harmless: it
            # stays held until the real cast, released in finally.
            if ffff_streak >= 1 and ffwd and not l2_held:
                mcp.call("press_button", button="l2",
                         duration_frames=60 * int(seconds) + 1800)
                l2_held = True
            # A 4-poll FFFF run (~2 s menu-closed) is a cast even
            # when the submenu word was never read: the confirm
            # walk can go 1 -> 0xffff directly (restore run,
            # 2026-12-21: 13 FFFF polls, no 0x001a, loop exhausted).
            if (seen_submenu and ffff_streak >= 2) or ffff_streak >= 4:
                if ffwd and not l2_held:
                    mcp.call("press_button", button="l2",
                             duration_frames=60 * int(seconds) + 1800)
                    l2_held = True
                if after_cast is not None:
                    after_cast(mcp)
                fired = True
                break  # menu closed, animation running
            if menu in (0, 1, 0x0018, 0x0007, 0x001a):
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
    return fired, l2_held


def cast_summon(mcp: dsmcp.MCP, log, probe: Path, seconds: float, ffwd: bool,
                summon: bool = False, after_cast=None) -> list[int]:
    """Open the command menu and fire the LIMIT (or SUMMON) cast.

    The menu opens with the hand already on the LIMIT row (bars
    pre-poked from field entry, since the menu builder reads them
    during battle load). MENU then walks 1 -> 0/0x0018 -> 1 -> 0
    -> 0x001a (submenu) -> 0xffff (cast); 0 and 0x0018 are
    confirm-pending transitions, not locks, and 400 ms holds
    progress every state (probe_lock18, runs 18-19). The cast
    uses the same cutscene clock as a summon, so it is the
    episode vehicle for the A/B. With ``summon`` the hand is
    walked to Sum and greyed actors are passed with an Attack
    until a summon-capable actor's turn comes; the submenu walk
    is then the same state machine.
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
    # Idle until the enemy's first action resolves: the menu opens
    # input-locked (probe_menuidle, 2026-12-21: Cloud took 10 damage
    # during a 20 s no-pad idle, then the first circle fired at once).
    # Pressing during the lock never arms it - the ff55 control and
    # ffwd runs left MENU==0x0001 through 60-80 confirms.
    time.sleep(20.0)
    log.write(f"post-idle menu={mcp.read_mem16(ep.MENU):#06x} t={time.monotonic():.1f}\n")
    # Fast rounds: the menu opens with the hand already on Limit
    # (ctrl43: a DOWN moved it to Sum), so fire confirms directly.
    # The post-open idle above already resolved the enemy-first
    # lock; a slow screenshot-per-step navigation (patch3/4/5)
    # always lost the race.
    # Press until the cast fires: MENU 1 -> 0x0018 (confirm-pending
    # transition) -> 1 -> 0 -> 0x001a (submenu) -> 0xffff (cast).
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
        if summon:
            # Sum is disabled for an actor in the scripted reactor
            # battle (confirm walk never leaves 0x0001, measured
            # qa_bahamut_ab_ctrl2/ffwd 2026-12-22), and the grey
            # rendering does not discriminate - the walk's FFFF
            # outcome does. Pass un-castable actors with an Attack.
            for _actor in range(3):
                if not nav_to_sum(mcp, log, probe):
                    log.write("hand never reached Sum; aborting rather than firing a Limit\n")
                    return []
                log.write(f"summon row reached t={time.monotonic():.1f} menu={mcp.read_mem16(ep.MENU):#06x}\n")
                fired, l2_held = _confirm_walk(mcp, log, ffwd, seconds,
                                               after_cast=after_cast)
                if fired:
                    break
                log.write(f"Sum confirm never fired for actor {_actor}; passing the turn\n")
                if not attack_turn(mcp, log, probe):
                    return []
            else:
                log.write("Sum confirm never fired for any actor\n")
                return []
        else:
            _, l2_held = _confirm_walk(mcp, log, ffwd, seconds,
                                       after_cast=after_cast)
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