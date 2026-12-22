"""probe_spawn.py - cold-boot, load save slot 1, screenshot the spawn.

Isolates where the shared card (epsxe000.mcr) drops the party so the
summon diagnostic can choose a battle route instead of the reactor
walk. No input after the load completes except one screenshot.

    python tools/qa/probe_spawn.py [--out work/qa_spawn]
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsepisode as ep
import dslaunch
import dsmcp
import dssummon


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("work/qa_spawn"))
    ap.add_argument("--disc", type=int, default=3)
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    disc = next(
        p for p in Path("archeology_ctb_chicago_color_r07").glob("*.cue")
        if f"[Disc {a.disc}]" in p.name
    )
    dslaunch.launch(dslaunch.LaunchOptions(disc=disc, timeout=90.0))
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
        time.sleep(3.0)
        mcp.shot(out / "spawn.png")
        log.write(f"spawn mode={mcp.read_mem16(ep.MODE):#06x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x}\n")
        # Hold UP 5 s: does the field walker move at all from this spawn?
        mcp.press("up", 300)
        time.sleep(1.0)
        mcp.shot(out / "after_up.png")
        log.write(f"after up mode={mcp.read_mem16(ep.MODE):#06x}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
