"""probe_state_cast.py - restore a DuckStation save state, cast a summon.

Entry point for states captured mid-battle or in the field with a
summon ready (e.g. the user's phoenix_summon.sav, Disc 3, r07 build):
launch DS with -statefile, gate on the MCP bus (the GDB port never
binds in this build), then cast with L2 held when --ffwd is given.
The after-cast sample polls MENU, MODE, the episode word, the hook
span word and the decoded pad word, so a retail-rate cast names the
word that failed to arm instead of just "no speedup".

    python tools/qa/probe_state_cast.py --statefile <path> --disc <cue> --ffwd
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dsepisode as ep
import dslaunch
import dsmcp
import dssummon

EP_WORD = 0x8009C560
# Hook internals (tools/ffwd_amp.py): SPAN_WORD = CAVE + 160, the
# menu-closed countdown (SPAN_SEED 0x7FFF; armed below 0x7FE2);
# PAD_WORD is the decoded pad halfword, L2 = bit 0.
SPAN_WORD = 0x8004A700 + 160
PAD_WORD = 0x80062D78


def sample(mcp: dsmcp.MCP, log, out: Path, seconds: float = 40.0) -> None:
    """Poll the predicate words through the cast; screenshot every 2 s."""
    deadline = time.monotonic() + seconds
    shots = 0
    prev_clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
    log.write(f"sample start clk={prev_clk:#010x} t={time.monotonic():.1f}\n")
    while time.monotonic() < deadline:
        clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
        log.write(
            f"cast clk={clk:#010x} delta={clk - prev_clk} "
            f"menu={mcp.read_mem16(ep.MENU):#06x} "
            f"mode={mcp.read_mem16(ep.MODE):#06x} "
            f"ep={mcp.read_mem16(EP_WORD):#06x} "
            f"span={mcp.read_mem16(SPAN_WORD):#06x} "
            f"pad={mcp.read_mem16(PAD_WORD):#06x} t={time.monotonic():.1f}\n"
        )
        prev_clk = clk
        if shots < 20 and int(time.monotonic() * 4) % 8 == 0:
            mcp.shot(out / f"cast_{shots:02d}.png")
            shots += 1
        time.sleep(0.25)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--statefile", type=Path, required=True)
    ap.add_argument("--disc", type=Path, required=True)
    ap.add_argument("--ffwd", action="store_true", help="hold L2 through the cast")
    ap.add_argument("--seconds", type=float, default=40.0)
    ap.add_argument("--out", type=Path, default=Path("work/qa_state_cast"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    dslaunch.kill_stale()
    proc = subprocess.Popen(
        dslaunch.build_argv(
            dslaunch.LaunchOptions(disc=a.disc, statefile=a.statefile)))
    print(f"DS spawned pid={proc.pid}", flush=True)
    mcp = None
    try:
        for _ in range(40):
            try:
                mcp = dsmcp.MCP()
                mcp.initialize()
                break
            except (OSError, ValueError, KeyError, IndexError):
                time.sleep(1.0)
        if mcp is None:
            print("MCP never came up", flush=True)
            return 1
        ep.set_mcp(mcp)
        probe = a.out / "probe.png"
        with (a.out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
            # The MCP server binds with the GUI, before -statefile
            # restores; read_memory answers "System not running"
            # until the state is live.
            for _ in range(90):
                try:
                    mcp.read_mem16(ep.MODE)
                    break
                except (dsmcp.MCPError, OSError):
                    # "System not running" until the state is live;
                    # the socket also resets mid-restore.
                    time.sleep(1.0)
            else:
                log.write("system never came up after state restore\n")
                return 1
            if not ep.pad_alive(mcp, log):
                log.write("pad dead\n")
                return 1
            time.sleep(2.0)
            mcp.shot(probe)
            log.write(f"restored mode={mcp.read_mem16(ep.MODE):#06x} "
                      f"menu={mcp.read_mem16(ep.MENU):#06x} "
                      f"clk={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                      f"ep={mcp.read_mem16(EP_WORD):#06x} "
                      f"span={mcp.read_mem16(SPAN_WORD):#06x} "
                      f"pad={mcp.read_mem16(PAD_WORD):#06x} "
                      f"t={time.monotonic():.1f}\n")
            if mcp.read_mem16(ep.MODE) != 2:
                log.write("not in battle on restore; state is a field capture\n")
                return 2
            if ep.open_menu(mcp, 20.0, log) is None:
                log.write("command menu never opened; abort\n")
                return 1
            log.write(f"menu open t={time.monotonic():.1f}\n")
            pcs = dssummon.cast_summon(
                mcp, log, probe, a.seconds, a.ffwd, summon=True,
                after_cast=lambda mm: sample(mm, log, a.out, a.seconds))
            log.write(f"cast pcs={pcs}\n")
        return 0 if pcs else 1
    finally:
        proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
