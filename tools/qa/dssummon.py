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

WALK_KEYS = (ep.PAD_UP, ep.PAD_DOWN, ep.PAD_LEFT, ep.PAD_RIGHT)


def load_save(mcp: dsmcp.MCP, log, probe: Path, seconds: float) -> bool:
    """Take the title menu to Continue and confirm, verifying each step.

    The hand starts on New Game when a save exists (measured 2026-12-17),
    so one down-tap reaches Continue; the confirm is followed by a shot
    because the save panel (if any) and the field look nothing alike.
    """
    for i in range(4):
        hand = ep.menu_hand(mcp, probe)
        log.write(f"title hand={hand} t={time.monotonic():.1f}\n")
        if hand == "continue":
            break
        if hand is None:
            return False
        ep.tap(ep.PAD_DOWN)
        time.sleep(0.8)
    else:
        log.write("hand never reached Continue\n")
        return False
    ep.tap(ep.PAD_CIRCLE)
    time.sleep(2.0)
    # Continue opens two slot screens in a row with no fade between them:
    # the mini panel (top-bar scene class) and the full "Please select a
    # save file" screen, which reads 'other' (its panels are not the top
    # bar's blue). Sequence state separates them from the field: 'other'
    # straight after a slot tap is the full screen and needs one circle;
    # 'other' after the load fade (dark) is the field. The cap keeps a
    # missed fade from tapping the field forever.
    deadline = time.monotonic() + seconds
    i = 0
    last_slot = False
    full_taps = 0
    while time.monotonic() < deadline:
        i += 1
        shot = probe.with_name(f"load_{i}.png")
        mcp.shot(shot)
        scene = dsscreen.scene(shot)
        log.write(f"load scene={scene} t={time.monotonic():.1f}\n")
        if scene == "slot":
            ep.tap(ep.PAD_CIRCLE)
            last_slot = True
        elif scene == "other":
            if last_slot and full_taps < 2:
                ep.tap(ep.PAD_CIRCLE)
                full_taps += 1
            else:
                return True
            last_slot = True
        else:
            last_slot = False
        time.sleep(1.0)
    log.write("save never left the slot screen\n")
    return False


def walk_to_battle(mcp: dsmcp.MCP, log, seconds: float) -> bool:
    """Cycle direction holds until the battle mode word flips to 2.

    The save room is indoors and indoors never roll encounters (measured
    2026-12-19, Icicle Lodge), so the walk must leave the building first;
    the exit door is unknown, hence the four-direction cycle rather than
    a fixed route.
    """
    deadline = time.monotonic() + seconds
    i = 0
    while time.monotonic() < deadline:
        if mcp.read_mem16(ep.MODE) == 2:
            return True
        ep.tap(WALK_KEYS[i % 4], 1200)
        i += 1
        if i % 4 == 0:
            log.write(f"walk cycle {i // 4} t={time.monotonic():.1f} "
                      f"mode={mcp.read_mem16(ep.MODE):04X}\n")
    return False


def cast_summon(mcp: dsmcp.MCP, log, probe: Path, seconds: float, ffwd: bool) -> list[int]:
    """Open the command menu, walk to the magic row, cast the first summon."""
    opened = ep.open_menu(mcp, 20.0)
    if opened is None:
        log.write("command menu never opened\n")
        return []
    log.write(f"menu open t={time.monotonic():.1f}\n")
    mcp.shot(probe)
    # Hand starts on Attack; one down-tap lands on the Magic row.
    ep.tap(ep.PAD_DOWN)
    time.sleep(0.8)
    mcp.shot(probe.with_name("magic_row.png"))
    ep.tap(ep.PAD_CIRCLE)
    time.sleep(1.2)
    mcp.shot(probe.with_name("magic_list.png"))
    # First list entry is the equipped summon; confirm picks it and the
    # target cursor appears on the enemy, so a second confirm casts.
    ep.tap(ep.PAD_CIRCLE)
    time.sleep(1.2)
    mcp.shot(probe.with_name("target.png"))
    ep.tap(ep.PAD_CIRCLE)
    ep.ff(ffwd, log)
    log.write(f"cast confirmed t={time.monotonic():.1f}\n")
    pcs = ep.sample_clock(mcp, seconds, log)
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
        # the summon save spawns indoors (No.5 Reactor, preview text on the
        # slot screen) and indoors never roll encounters, so the walk has
        # to find the exit; the route is unknown, hence up to 600 s of
        # four-direction cycling
        if not walk_to_battle(mcp, log, 600.0):
            log.write("battle never started\n")
            return []
        log.write(f"battle started t={time.monotonic():.1f}\n")
        mcp.shot(probe.with_name("battle.png"))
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