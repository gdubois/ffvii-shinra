"""probe_menu_open.py - disc-carried menu-open amp check, sampled throughout.

Holds L2 from before the command menu opens, then samples MENU, MODE,
the episode word, the span word and the cutscene clock between every
confirm press through the confirm walk (menu 1 -> 0x0018 -> 1 -> 0 ->
0x001a -> 0xffff) and through the cast until the menu reopens. This
names the exact phase (menu value x EP value) where L2 fails to
amplify on the disc-carried cave, instead of only the cast tail.

    python tools/qa/probe_menu_open.py --out work/qa_menu_open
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ffwd_amp

EP_WORD = ffwd_amp.EP_WORD
SPAN_WORD = ffwd_amp.SPAN_WORD
PARTY = (0x8009C738, 0x8009C7BC, 0x8009C840)


def sample_line(mcp: dsmcp.MCP, log, prev_clk: int) -> int:
    clk = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
    log.write(
        f"cast clk={clk:#010x} delta={clk - prev_clk} "
        f"menu={mcp.read_mem16(ep.MENU):#06x} "
        f"mode={mcp.read_mem16(ep.MODE):#06x} "
        f"ep={mcp.read_mem16(EP_WORD):#06x} "
        f"span={mcp.read_mem16(SPAN_WORD):#06x} "
        f"pad={mcp.read_mem16(ep.PAD_WORD):#06x} t={time.monotonic():.1f}\n"
    )
    return clk


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("work/qa_menu_open"))
    ap.add_argument("--no-ffwd", action="store_true",
                    help="do not hold L2 (retail control)")
    ap.add_argument("--disc", type=Path, default=None,
                    help="cue to boot (default: Disc 1 of QA_DISC_DIR)")
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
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
        if not a.no_ffwd:
            # L2 held for the whole menu + cast (4 min at 60 fps).
            mcp.call("press_button", button="l2", duration_frames=60 * 240)
            log.write("L2 held from before menu open\n")
        else:
            log.write("retail control: L2 not held\n")
        if ep.open_menu(mcp, 180.0, log) is None:
            log.write("command menu never opened\n")
            return 1
        prev = int.from_bytes(mcp.read_mem(ep.CLK, 4), "little")
        # Enemy-first input lock: idle 20 s with L2 held, sampling.
        for _ in range(80):
            time.sleep(0.25)
            prev = sample_line(mcp, log, prev)
        # Confirm walk, sampling between presses, until the cast fires.
        ffff_streak = 0
        seen_submenu = False
        for attempt in range(20):
            menu = mcp.read_mem16(ep.MENU)
            prev = sample_line(mcp, log, prev)
            if menu in (0x0007, 0x001a):
                seen_submenu = True
            ffff_streak = ffff_streak + 1 if menu == 0xffff else 0
            if (seen_submenu and ffff_streak >= 2) or ffff_streak >= 4:
                log.write("cast fired\n")
                break
            if menu in (0, 1, 0x0018, 0x0007, 0x001a):
                if seen_submenu and attempt % 3 == 2:
                    mcp.press("down", 8)
                    time.sleep(0.4)
                mcp.press("circle", 36 if seen_submenu else 24)
            time.sleep(0.4)
        else:
            log.write("cast never fired\n")
            return 1
        # Cast tail: sample until the command menu reopens.
        deadline = time.monotonic() + 120.0
        while time.monotonic() < deadline:
            time.sleep(0.25)
            prev = sample_line(mcp, log, prev)
            if mcp.read_mem16(ep.MENU) == 0x0001:
                log.write("CAST COMPLETE\n")
                return 0
        log.write("CAST TIMEOUT\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
