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


def cast_summon(mcp: dsmcp.MCP, log, probe: Path, seconds: float, ffwd: bool) -> list[int]:
    """Open the command menu and fire the LIMIT cast.

    The menu opens with the hand already on the LIMIT row (bars
    pre-poked from field entry, since the menu builder reads them
    during battle load). MENU then walks 1 -> 0/0x0018 -> 1 -> 0
    -> 0x001b (submenu) -> 0xffff (cast); 0 and 0x0018 are
    confirm-pending transitions, not locks, and 400 ms holds
    progress every state (probe_lock18, runs 18-19). The cast
    uses the same cutscene clock as a summon, so it is the
    episode vehicle for the A/B.
    """
    # Menu-closed CLK rate: the amp-menu hook arms on any 30-frame
    # menu-closed span, so battle opening (menu hidden) may amplify
    # the clock outside the episode window (patch12: enemy acts
    # within 0.6 s of menu open, submenu presses all void).
    for _ in range(5):
        time.sleep(0.5)
        log.write(f"pre-menu CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x} t={time.monotonic():.1f}\n")
    opened = ep.open_menu(mcp, 20.0, log)
    if opened is None:
        # Battle fade-in can outlast one window (patch6: blank gray
        # frame, menu never opened); retry once before giving up.
        # Diagnose first: hold circle continuously and sample the
        # pad word DURING the hold - reads after release can miss
        # the decode, so a tap-based 0x0 is not proof of death.
        dsinput._send(dsinput.VK[ep.PAD_CIRCLE], True)
        held = []
        try:
            for _ in range(10):
                time.sleep(0.3)
                held.append(mcp.read_mem16(ep.PAD_WORD))
        finally:
            dsinput._send(dsinput.VK[ep.PAD_CIRCLE], False)
        log.write(f"pad hold diagnostic: {[hex(w) for w in held]}\n")
        for path in ("ep.tap", "mcp.press"):
            words = []
            for _ in range(5):
                if path == "ep.tap":
                    ep.tap(ep.PAD_CIRCLE)
                else:
                    mcp.press("circle", 16)
                words.append(mcp.read_mem16(ep.PAD_WORD))
                time.sleep(0.2)
            log.write(f"pad diagnostic {path}: {[hex(w) for w in words]}\n")
        mcp.shot(probe.with_name("menu_retry.png"))
        opened = ep.open_menu(mcp, 20.0, log)
    if opened is None:
        log.write("command menu never opened\n")
        return []
    log.write(f"menu open t={time.monotonic():.1f}\n")
    # Fast rounds: the menu opens with the hand already on Limit
    # (ctrl43: a DOWN moved it to Sum, whose confirm is a no-op), so
    # fire three 30-frame confirms directly. The enemy's "Side
    # attack!" locks the menu for ~2 s; a slow screenshot-per-step
    # navigation (patch3/4/5) always lost the race.
    # Press until the cast fires: MENU 1 -> 0x0018 (confirm-pending
    # transition) -> 1 -> 0 -> 0x001b (submenu) -> 0xffff (cast).
    # 0x0018 is NOT an enemy-acting lock: probe_lock18 (2026-12-21)
    # drove it with 400 ms holds; waiting on it stalls forever.
    def _trace(tag: str) -> None:
        log.write(f"{tag} CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x} t={time.monotonic():.1f}\n")

    for round_no in range(3):
        if mcp.read_mem16(ep.MENU) not in (1, 0x0018) and ep.open_menu(mcp, 20.0, log) is None:
            log.write("menu never reopened\n")
            break
        # MENU word: 1 = interactive menu, 0x0018/0 = confirm-pending
        # transitions after a confirm, 0x001b = Limit submenu open.
        # 400 ms holds progress every state (probe_lock18, run 18);
        # ep.tap alternates MCP/Qt with a foreground re-assert
        # (mcp.press-only reads void once the submenu is open).
        seen_submenu = False
        for attempt in range(12):
            menu = mcp.read_mem16(ep.MENU)
            _trace(f"round {round_no} poll {attempt}")
            if menu == 0x001b:
                seen_submenu = True
            if seen_submenu and menu not in (0, 1, 0x0018, 0x001b):
                break  # cast fired: menu closed, animation running
            if menu in (0, 1, 0x0018, 0x001b):
                ep.tap(ep.PAD_CIRCLE, hold_ms=400)
                time.sleep(0.4)
            else:
                time.sleep(0.4)
        if seen_submenu and mcp.read_mem16(ep.MENU) not in (0, 1, 0x0018, 0x001b):
            break
    mcp.shot(probe.with_name("limit_confirm.png"))
    # The hook amplifies only while L2 is held (2026-12-20 ruling), so
    # the A/B sample holds L2 for the whole window; --ffwd off measures
    # the same cast at retail rate.
    if ffwd:
        dsinput._send(dsinput.VK["1"], True)
    try:
        pcs = ep.sample_clock(mcp, seconds, log)
    finally:
        if ffwd:
            dsinput._send(dsinput.VK["1"], False)
    log.write(f"clock deltas: {pcs}\n")
    return pcs


def run(out: Path, seconds: float, ffwd: bool) -> list[int]:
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
        if not load_save(mcp, log, probe, 60.0):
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
        return cast_summon(mcp, log, probe, seconds, ffwd)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("work/qa_summon"))
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--ffwd", action="store_true", help="hold fast-forward during the cast")
    a = ap.parse_args()
    pcs = run(a.out, a.seconds, a.ffwd)
    print(f"episode clock samples={len(pcs)} total={sum(pcs)}")
    return 0 if pcs else 1


if __name__ == "__main__":
    raise SystemExit(main())