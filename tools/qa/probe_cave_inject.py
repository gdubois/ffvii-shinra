"""probe_cave_inject.py - hardware A/B for the ffwd amplifier via RAM injection.

A save state saved on an older build restores that build's cave bytes, so a
state alone cannot test the current hook. This driver loads the state, then
writes the current ship-shape cave (ffwd_amp.assemble_cave, menu_check=True)
over the cave region with write_memory; the site jump already in RAM then
executes the new bytes. The span word seeding to SPAN_SEED on the next
visible-menu frame proves the injection took.

The state must land with a live battle menu open (MODE != 0, MENU == 1):
ab_patch.sav (Disc 1, slot 3) does. The driver walks DOWN to the last
command row (Limit), opens the submenu, fires with L2 held (--ffwd) or not,
and samples the cutscene clock across the cast. Compare the median clock
delta while MENU == 0x0018 between the two runs.

    python tools/qa/probe_cave_inject.py --disc "<Disc 1>.cue" --slot 3 \
        --ffwd --out work/qa_inject_ffwd
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import dsepisode as ep
import dslaunch
import dsmcp
import dsscreen
import ffwd_amp

EP_WORD = ffwd_amp.EP_WORD
SPAN_WORD = ffwd_amp.SPAN_WORD


def sample(mcp: dsmcp.MCP, log, out: Path, seconds: float = 40.0) -> None:
    deadline = time.monotonic() + seconds
    shots = 0
    prev_clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
    while time.monotonic() < deadline:
        clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
        log.write(
            f"cast clk={clk:#010x} delta={clk - prev_clk} "
            f"menu={mcp.read_mem16(ep.MENU):#06x} "
            f"ep={mcp.read_mem16(EP_WORD):#06x} "
            f"span={mcp.read_mem16(SPAN_WORD):#06x} "
            f"pad={mcp.read_mem16(ep.PAD_WORD):#06x} "
            f"t={time.monotonic():.1f}\n"
        )
        prev_clk = clk
        if shots < 20 and int(time.monotonic() * 4) % 8 == 0:
            mcp.shot(out / f"cast_{shots:02d}.png")
            shots += 1
        time.sleep(0.25)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--disc", type=Path, required=True)
    ap.add_argument("--slot", type=int, default=3)
    ap.add_argument("--ffwd", action="store_true", help="hold L2 through the cast")
    ap.add_argument("--direct", action="store_true",
                    help="fire immediately (state already has the submenu open)")
    ap.add_argument("--seconds", type=float, default=40.0)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    log = (a.out / "log.txt").open("w", encoding="utf-8")

    proc = subprocess.Popen(
        dslaunch.build_argv(dslaunch.LaunchOptions(disc=a.disc)))
    try:
        mcp = None
        for _ in range(60):
            try:
                mcp = dsmcp.MCP()
                mcp.initialize()
                break
            except (dsmcp.MCPError, OSError):
                time.sleep(1.0)
        if mcp is None:
            log.write("MCP never came up\n")
            return 1
        log.write(f"{mcp.call('load_state', slot=a.slot)}\n")
        for _ in range(20):
            if mcp.read_mem16(ep.MODE):
                break
            time.sleep(0.5)
        # Inject the current cave and, if the state predates the hook,
        # the site jump. States saved on a hooked build already hold
        # the J; verify it, then overwrite only the cave bytes.
        site = mcp.read_mem(ffwd_amp.SITE, 4)
        jump = (ffwd_amp._J(0x02) | ((ffwd_amp.CAVE >> 2) & 0x03FFFFFF))
        if site == ffwd_amp.SITE_RETAIL:
            if mcp.read_mem(ffwd_amp.SITE + 4, 4) != ffwd_amp.DELAY_RETAIL:
                log.write("FAIL: delay slot is not retail, refusing to patch\n")
                return 1
        elif site != jump.to_bytes(4, "little"):
            log.write(f"FAIL: site is neither retail nor cave J: {site.hex()}\n")
            return 1
        cave = ffwd_amp.assemble_cave(menu_check=True)
        cave = cave + bytes(ffwd_amp.CAVE_LEN - len(cave))  # claim slack
        assert len(cave) == ffwd_amp.CAVE_LEN
        mcp.write_mem(ffwd_amp.CAVE, cave)
        if site == ffwd_amp.SITE_RETAIL:
            mcp.write_mem(ffwd_amp.SITE, jump.to_bytes(4, "little"))
        log.write(f"injected {len(cave)} cave bytes at "
                  f"{ffwd_amp.CAVE:#x} t={time.monotonic():.1f}\n")
        # Menu open + MODE != 0 must seed the span on the next frame.
        seeded = False
        for _ in range(12):
            if mcp.read_mem16(SPAN_WORD) == ffwd_amp.SPAN_SEED:
                seeded = True
                break
            time.sleep(0.25)
        log.write(f"span seeded={seeded} "
                  f"span={mcp.read_mem16(SPAN_WORD):#06x} "
                  f"mode={mcp.read_mem16(ep.MODE):#06x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x}\n")
        if a.direct:
            # Submenu already open (slot 1): fire now. The seed check
            # above is logged but non-fatal: a MODE==0 state never
            # seeds, and the delta profile still discriminates.
            mcp.press("circle", 36)
            log.write(f"fired (direct) ffwd={a.ffwd} "
                      f"t={time.monotonic():.1f}\n")
            l2_held = False
            try:
                if a.ffwd:
                    mcp.call("press_button", button="l2",
                             duration_frames=60 * int(a.seconds) + 1800)
                    l2_held = True
                    log.write(f"L2 armed t={time.monotonic():.1f}\n")
                sample(mcp, log, a.out, a.seconds)
            finally:
                if l2_held:
                    mcp.call("release_button", button="l2")
            return 0
        if not seeded:
            log.write("FAIL: span never seeded - injection did not take\n")
            return 1
        # The Limit row is built from a snapshot taken when the menu
        # opens; this state saved with the bar at ~40% (party bytes
        # already read 0xFF). Cross does not cancel the turn here, so
        # fire an Attack instead: the menu closes, and when the actor's
        # ATB refills the reopened menu resyncs the snapshot and the
        # Limit row appears. The glove starts on Attack.
        mcp.press("circle", 36)  # target cursor
        time.sleep(1.0)
        mcp.press("circle", 36)  # attack
        reopened = False
        for _ in range(240):
            if mcp.read_mem16(ep.MENU) == 0x0001 and mcp.read_mem16(ep.MODE):
                reopened = True
                break
            time.sleep(0.25)
        log.write(f"menu reopened={reopened} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x} "
                  f"mode={mcp.read_mem16(ep.MODE):#06x} "
                  f"t={time.monotonic():.1f}\n")
        if not reopened:
            log.write("FAIL: menu never reopened\n")
            return 1
        time.sleep(1.0)
        mcp.shot(a.out / "reopened.png")
        # Walk DOWN to the last row (Limit): the glove wraps to the top
        # after Limit, so stop when the y-centroid falls.
        prev_y = None
        for _ in range(6):
            mcp.shot(a.out / "nav.png")
            y = dsscreen.glove_y(a.out / "nav.png")
            log.write(f"nav glove_y={y} t={time.monotonic():.1f}\n")
            if prev_y is not None and y is not None and y < prev_y:
                mcp.press("up", 24)  # wrapped to the top: back to Limit
                time.sleep(0.5)
                break
            prev_y = y
            mcp.press("down", 24)
            time.sleep(0.5)
        mcp.shot(a.out / "limit_row.png")
        mcp.press("circle", 36)  # open the Limit submenu
        time.sleep(1.0)
        mcp.shot(a.out / "submenu.png")
        # Fire. L2 arms immediately: the EP-gated 0x0018 path counts the
        # confirm-pending phase closed, so the amp can fire from the first
        # armed frame.
        mcp.press("circle", 36)
        log.write(f"fired ffwd={a.ffwd} t={time.monotonic():.1f}\n")
        l2_held = False
        try:
            if a.ffwd:
                mcp.call("press_button", button="l2",
                         duration_frames=60 * int(a.seconds) + 1800)
                l2_held = True
                log.write(f"L2 armed t={time.monotonic():.1f}\n")
            sample(mcp, log, a.out, a.seconds)
        finally:
            if l2_held:
                mcp.call("release_button", button="l2")
        return 0
    finally:
        proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
