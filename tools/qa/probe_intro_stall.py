"""Probe: after battle start, sample CLK + MENU every 0.25 s for 15 s,
no pad input. Decides clock-freeze (hook) vs intro wait (game state)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools/qa")
import dsepisode as ep
import dsinput
import dsmcp
import dssummon


def main() -> int:
    out = Path("work/probe_intro_stall")
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    dsinput.offscreen(dsinput.find_hwnd())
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
        if not dssummon.load_save(mcp, log, probe, 60.0):
            return 1
        log.write(f"field reached t={time.monotonic():.1f}\n")
        if not dssummon.walk_to_battle(mcp, log, 300.0, out):
            log.write("battle never started\n")
            return 1
        log.write(f"battle started t={time.monotonic():.1f}\n")
        prev_clk = None
        for i in range(60):
            clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
            delta = "" if prev_clk is None else f" d={clk - prev_clk}"
            log.write(f"sample {i} CLK={clk:#010x}{delta} menu={mcp.read_mem16(ep.MENU):#06x} "
                      f"mode={mcp.read_mem16(ep.MODE):#06x} t={time.monotonic():.1f}\n")
            prev_clk = clk
            if i in (0, 20, 40, 59):
                mcp.shot(out / f"sample_{i:02d}.png")
            time.sleep(0.25)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
