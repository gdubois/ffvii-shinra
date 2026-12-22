"""Probe: does an idle wait after menu-open arm confirms in a loaded-save battle?

The ff55 control and ffwd runs both left MENU==0x0001 through 60+ circle
presses (Sum row), while the cold-boot opening battle fired on the same
cast_summon recipe. Two candidates: the battle intro leaves input locked
until an enemy acts, or the Sum row specifically is greyed. This probe
idles 20 s after open_menu (no pad at all), then confirms on Limit
(default row), then walks to Sum and confirms there, logging MENU and
CLK at 0.5 s throughout so the lock release, if any, is timestamped.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dsepisode as ep
import dsinput
import dslaunch
import dsmcp
import dsscreen
import dssummon

DISC = next(p for p in Path("archeology_ctb_chicago_color").glob("*.cue") if "[Disc 1]" in p.name)


def poll(mcp: dsmcp.MCP, log, tag: str, seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        log.write(f"{tag} menu={mcp.read_mem16(ep.MENU):#06x} "
                  f"CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#x} "
                  f"t={time.monotonic():.1f}\n")
        time.sleep(0.5)


def confirms(mcp: dsmcp.MCP, log, tag: str, frames: int = 24, count: int = 10) -> bool:
    for i in range(count):
        mcp.press("circle", frames)
        time.sleep(0.5)
        menu = mcp.read_mem16(ep.MENU)
        log.write(f"{tag} confirm {i} menu={menu:#06x}\n")
        if menu != 0x0001:
            return True
    return False


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("work/qa_menuidle")
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    dslaunch.launch(dslaunch.LaunchOptions(disc=DISC))
    dsinput.offscreen(dsinput.find_hwnd())
    mcp = dsmcp.MCP()
    mcp.initialize()
    ep.set_mcp(mcp)
    with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
        if not ep.pad_alive(mcp, log):
            log.write("pad dead\n"); return 1
        if not ep.skip_credits(mcp, log, probe, 150.0):
            log.write("credits never skipped\n"); return 1
        if not dssummon.load_save(mcp, log, probe, 700.0):
            log.write("load failed\n"); return 1
        if not dssummon.walk_to_battle(mcp, log, 300.0, out, poke=False):
            log.write("walk failed\n"); return 1
        if ep.open_menu(mcp, 180.0, log) is None:
            log.write("menu never opened\n"); return 1
        log.write("menu open; idling 20 s with no pad\n")
        poll(mcp, log, "idle", 20.0)
        mcp.shot(out / "idle_end.png")
        # Discriminator: confirm Limit first (known to fire), back out
        # with Cross, then DOWN to Sum and confirm. If Sum fires now,
        # a first confirm arms the menu; if still dead, Sum is
        # row-specific (greyed / MP / materia).
        log.write(f"limit confirm fired: {confirms(mcp, log, 'limit')}\n")
        mcp.shot(out / "after_limit.png")
        mcp.press("cross", 24); time.sleep(0.6)
        mcp.shot(out / "backed_out.png")
        log.write(f"backed-out menu={mcp.read_mem16(ep.MENU):#06x}\n")
        mcp.press("down", 8); time.sleep(0.6)
        mcp.shot(out / "sum_row.png")
        log.write(f"sum glove_y={dsscreen.glove_y(out / 'sum_row.png')}\n")
        log.write(f"sum confirm fired: {confirms(mcp, log, 'sum')}\n")
        mcp.shot(out / "after_sum.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
