"""probe_summon_cold.py - cold-boot summon A/B with predicate sampling.

Patched r07 Disc 1 -> Continue (shared card slot 1) -> No.5 Reactor
walk -> battle -> Sum cast, holding L2 when --ffwd is given. Unlike
dssummon.run, the cast's after_cast hook samples MENU (0x800F3896),
MODE (0x800F7DAA), the episode word (0x8009C560) and the cutscene
clock (0x80051568) every 0.25 s through the animation, so a no-speedup
result names the predicate word that misbehaves during a summon
episode instead of just "deltas retail".

    python tools/qa/probe_summon_cold.py --ffwd --out work/qa_summon_cold_ffwd
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import dsepisode as ep
import dslaunch
import dsmcp
import dssummon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ffwd_amp

EP_WORD = 0x8009C560
# Hook internals (tools/ffwd_amp.py): SPAN_WORD = CAVE + CAVE_LEN, the
# menu-closed countdown (SPAN_SEED 0x7FFF; armed below 0x7FE2);
# PAD_WORD is the decoded pad halfword, L2 = bit 0.
SPAN_WORD = ffwd_amp.SPAN_WORD
PAD_WORD = 0x80062D78


def sample(mcp: dsmcp.MCP, log, out: Path, seconds: float = 180.0) -> None:
    """Poll the predicate words through the cast; screenshot every 2 s.

    Stops early on cast completion: the command menu reopening at
    MENU == 0x0001 after the cast fired. A run that reaches the cap
    without completing is a non-terminating cast, not a short sample.
    """
    deadline = time.monotonic() + seconds
    shots = 0
    prev_clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
    log.write(f"sample start clk={prev_clk:#010x} t={time.monotonic():.1f}\n")
    while time.monotonic() < deadline:
        clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
        menu = mcp.read_mem16(ep.MENU)
        epv = mcp.read_mem16(EP_WORD)
        span = mcp.read_mem16(SPAN_WORD)
        log.write(
            f"cast clk={clk:#010x} delta={clk - prev_clk} "
            f"menu={menu:#06x} "
            f"mode={mcp.read_mem16(ep.MODE):#06x} "
            f"ep={epv:#06x} "
            f"span={span:#06x} "
            f"pad={mcp.read_mem16(PAD_WORD):#06x} t={time.monotonic():.1f}\n"
        )
        prev_clk = clk
        if menu == 0x0018 and epv == 3:
            log.write("NOTE: MENU=0x0018 with EP_WORD=3 (gate counts closed only on == 2)\n")
        if span == 0x7FFF:
            log.write("NOTE: span reseeded to 0x7FFF during the cast window\n")
        if shots < 20 and int(time.monotonic() * 4) % 8 == 0:
            mcp.shot(out / f"cast_{shots:02d}.png")
            shots += 1
        if menu == 0x0001:
            log.write(f"CAST COMPLETE menu=0x0001 ep={epv:#06x} "
                      f"t={time.monotonic():.1f}\n")
            return
        time.sleep(0.25)
    log.write("CAST TIMEOUT: menu never reopened within the sample window\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ffwd", action="store_true", help="hold L2 through the cast")
    ap.add_argument("--no-poke", action="store_true",
                    help="do not poke limit bars during the walk")
    ap.add_argument("--walk", choices=("reactor", "overworld", "field", "pad"),
                    default="reactor",
                    help="battle-acquisition route (overworld for a world-map save; "
                         "pad for the airship-pad Disc 3 spawn)")
    ap.add_argument("--out", type=Path, default=Path("work/qa_summon_cold"))
    ap.add_argument("--sample-seconds", type=float, default=180.0,
                    help="max cast-sampling window; stop early on completion")
    ap.add_argument("--disc", type=Path, default=None,
                    help="cue to boot (default: Disc 1 of QA_DISC_DIR)")
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    if a.disc is not None:
        disc = a.disc
    else:
        disc_dir = os.environ.get("QA_DISC_DIR", "archeology_ctb_chicago_color_r07")
        disc = next(p for p in Path(disc_dir).glob("*.cue") if "[Disc 1]" in p.name)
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
        log.write("field reached\n")
        mcp.shot(probe.with_name("load_field.png"))
        # Walk at 4x: the encounter timer steps per game frame, and
        # at 1x the measured LEFT segments rolled nothing in 300 s.
        mcp.set_speed(4.0)
        try:
            walked = dssummon.walk_to_battle(mcp, log, 300.0, out,
                                             poke=not a.no_poke,
                                             mode=a.walk)
        finally:
            mcp.set_speed(1.0)
        if not walked:
            log.write("battle never started\n")
            return 1
        log.write("battle started\n")
        pcs = dssummon.cast_summon(
            mcp, log, probe, 20.0, a.ffwd, summon=True,
            after_cast=lambda mm: sample(mm, log, out, a.sample_seconds),
        )
        log.write(f"cast pcs={pcs}\n")
    return 0 if pcs else 1


if __name__ == "__main__":
    raise SystemExit(main())
