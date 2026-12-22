"""probe_summon_diag.py - sample the predicate words during a summon cast.

Restores ``before_summon.sav`` into the patched r07 build, drives the
command menu into a Sum cast with L2 held (dssummon.cast_summon), and
samples MENU (0x800F3896), MODE (0x800F7DAA), the episode word
(0x8009C560) and the cutscene clock (0x80051568) every 0.25 s through
the animation. The limit A/B proves the hook arms on the menu-closed
span; the user reports summons do not speed up, so this probe pins
which predicate word behaves differently during a summon episode
(MENU reseeding, MODE != 2, EP word, or a clock that never advances).

    python tools/qa/probe_summon_diag.py [--ffwd] [--out work/qa_summon_diag]
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsepisode as ep
import dslaunch
import dsmcp
import dssummon

EP_WORD = 0x8009C560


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
            f"ep={mcp.read_mem16(EP_WORD):#06x} t={time.monotonic():.1f}\n"
        )
        prev_clk = clk
        if shots < 20 and int(time.monotonic() * 4) % 8 == 0:
            mcp.shot(out / f"cast_{shots:02d}.png")
            shots += 1
        time.sleep(0.25)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ffwd", action="store_true", help="hold L2 through the cast")
    ap.add_argument("--out", type=Path, default=Path("work/qa_summon_diag"))
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    # before_summon.sav is a Disc 3 state (its header names Disc 3); the
    # state restores only against the disc it was taken from.
    disc = next(
        p for p in Path("archeology_ctb_chicago_color_r07").glob("*.cue")
        if "[Disc 3]" in p.name
    )
    dslaunch.launch(
        dslaunch.LaunchOptions(
            disc=disc,
            statefile=Path("archeology_ctb_chicago_color_r07/before_summon.sav"),
            timeout=120.0,
        )
    )
    mcp = dsmcp.MCP()
    mcp.initialize()
    ep.set_mcp(mcp)
    with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
        if not ep.pad_alive(mcp, log):
            log.write("pad dead\n")
            return 1
        log.write(f"restored mode={mcp.read_mem16(ep.MODE):#06x} "
                  f"menu={mcp.read_mem16(ep.MENU):#06x}\n")
        mcp.shot(probe)
        if ep.wait_for(mcp, ep.MODE, 2, 20.0, log) is None:
            log.write("not in battle (mode != 2); state is not a battle state\n")
            return 1
        if ep.open_menu(mcp, 20.0, log) is None:
            log.write("menu never opened\n")
            return 1
        pcs = dssummon.cast_summon(
            mcp, log, probe, 20.0, a.ffwd, summon=True,
            after_cast=lambda mm: sample(mm, log, out),
        )
        log.write(f"cast pcs={pcs}\n")
    return 0 if pcs else 1


if __name__ == "__main__":
    raise SystemExit(main())
