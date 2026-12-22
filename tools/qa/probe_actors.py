"""probe_actors.py - which actor shows Sum enabled in this battle?

Loads the shared card, walks to battle, opens the command menu and
waits for MENU==1 stable (enemy lock resolved) before cycling
Cloud -> Barret -> Tifa (LEFT, DOWN, RIGHT), screenshotting each
actor's command column and logging the MENU word after every press.
No cast is fired.

    python tools/qa/probe_actors.py --out work/qa_actors
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsepisode as ep
import dslaunch
import dsmcp
import dssummon


def wait_stable_menu(mcp: dsmcp.MCP, log, want: int = 1, polls: int = 4) -> bool:
    """Wait until MENU reads *want* for *polls* consecutive 0.5 s polls."""
    streak = 0
    deadline = time.monotonic() + 120.0
    while time.monotonic() < deadline:
        menu = mcp.read_mem16(ep.MENU)
        log.write(f"wait-menu menu={menu:#06x} t={time.monotonic():.1f}\n")
        streak = streak + 1 if menu == want else 0
        if streak >= polls:
            return True
        time.sleep(0.5)
    return False


def step(mcp: dsmcp.MCP, log, key: str, frames: int = 8) -> None:
    mcp.press(key, frames)
    time.sleep(0.6)
    log.write(f"after {key} menu={mcp.read_mem16(ep.MENU):#06x} "
              f"pad={mcp.read_mem16(ep.PAD_WORD):#06x}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("work/qa_actors"))
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    disc = next(
        p for p in Path("archeology_ctb_chicago_color_r07").glob("*.cue")
        if "[Disc 1]" in p.name
    )
    dslaunch.launch(dslaunch.LaunchOptions(disc=disc, timeout=120.0))
    mcp = dsmcp.MCP()
    mcp.initialize()
    ep.set_mcp(mcp)
    with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
        if not ep.pad_alive(mcp, log):
            log.write("pad dead\n")
            return 1
        if not ep.skip_credits(mcp, log, probe, 150.0):
            log.write("credits never skipped\n")
            return 1
        if not dssummon.load_save(mcp, log, probe, 700.0):
            log.write("load failed\n")
            return 1
        if not dssummon.walk_to_battle(mcp, log, 300.0, out):
            log.write("battle never started\n")
            return 1
        if ep.open_menu(mcp, 20.0, log) is None:
            log.write("menu never opened\n")
            return 1
        if not wait_stable_menu(mcp, log):
            log.write("menu never stable at 1\n")
            return 1
        mcp.shot(out / "actor_cloud.png")
        # sanity: DOWN in the command column should move Limit -> Sum
        step(mcp, log, "down")
        mcp.shot(out / "actor_cloud_down.png")
        step(mcp, log, "up")
        for name in ("barret", "tifa"):
            step(mcp, log, "left")
            step(mcp, log, "down")
            step(mcp, log, "right")
            mcp.shot(out / f"actor_{name}.png")
            log.write(f"{name} shot t={time.monotonic():.1f}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
