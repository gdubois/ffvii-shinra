"""probe_limit_cold.py - cold-boot Limit A/B with predicate sampling.

Fresh boot (no save state, so the disc-carried cave is what runs):
credits skip (START) -> New Game -> opening battle -> party limit
bars poked to 0xFF -> Limit cast, holding L2 when --ffwd is given.
The after_cast hook samples MENU (0x800F3896), MODE (0x800F7DAA),
the episode word (0x8009C560) and the cutscene clock (0x80051568)
every 0.25 s until the command menu reopens (CAST COMPLETE) or the
cap hits. This is the end-to-end proof that the disc-carried cave
amplifies at 8x and that the cast still terminates.

    python tools/qa/probe_limit_cold.py --ffwd --out work/qa_limit_cold_ffwd
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dsepisode as ep
import dslaunch
import dsmcp
import dssummon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ffwd_amp

EP_WORD = 0x8009C560
SPAN_WORD = ffwd_amp.SPAN_WORD
PAD_WORD = 0x80062D78
# Party limit bars (dslim.py): byte +0x0F of each party record.
PARTY = (0x8009C738, 0x8009C7BC, 0x8009C840)


def sample(mcp: dsmcp.MCP, log, out: Path, seconds: float = 120.0) -> None:
    """Poll the predicate words through the cast until the menu reopens."""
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
    ap.add_argument("--out", type=Path, default=Path("work/qa_limit_cold"))
    ap.add_argument("--sample-seconds", type=float, default=120.0,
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
        result = dsmcp.boot_to_battle(mcp, out)
        log.write(f"boot_to_battle {result}\n")
        if not result.get("battle"):
            log.write("battle never started\n")
            return 1
        for addr in PARTY:
            mcp.write_mem(addr + 0x0F, b"\xff")
        log.write("limit bars poked to 0xFF\n")
        pcs = dssummon.cast_summon(
            mcp, log, probe, 20.0, a.ffwd, summon=False,
            after_cast=lambda mm: sample(mm, log, out, a.sample_seconds),
        )
        log.write(f"cast pcs={pcs}\n")
    return 0 if pcs else 1


if __name__ == "__main__":
    raise SystemExit(main())
