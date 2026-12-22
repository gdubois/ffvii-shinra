"""probe_sumram.py - scan battle RAM for the summon materia slots.

Sum confirm is inert on retail AND patched builds with saves/summon.mcr
(Cloud weapon slots 0-1 = Bahamut 0x51 / Neo Bahamut 0x55, AP maxed).
This probe loads the save, walks to a battle, opens the command menu,
then scans RAM for the materia slot pattern to learn whether the
battle party struct even carries the summons, or whether the submenu
builder filters them out downstream.

    python tools/qa/probe_sumram.py --out work/qa_sumram
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsepisode as ep
import dsinput
import dsmcp
import dssummon


def scan(mcp: dsmcp.MCP, log, patterns: dict[str, bytes]) -> dict[str, list[int]]:
    hits: dict[str, list[int]] = {name: [] for name in patterns}
    for base in range(0x80000000, 0x80200000, 0xFF8):
        chunk = mcp.read_mem(base, 0x1000)
        for name, pat in patterns.items():
            start = 0
            while True:
                i = chunk.find(pat, start)
                if i < 0:
                    break
                hits[name].append(base + i)
                start = i + 1
    for name, addrs in hits.items():
        hits[name] = sorted(set(addrs))
    for name, addrs in hits.items():
        log.write(f"pattern {name}: {[hex(a) for a in addrs]}\n")
        for addr in addrs[:4]:
            lo = max(0x80000000, addr - 0x20)
            log.write(f"  ctx {hex(addr)}: "
                      f"{mcp.read_mem(lo, addr - lo + 0x30).hex()}\n")
    return hits


def run(out: Path, seconds: float) -> int:
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "log.txt", "w", encoding="utf-8") as log:
        return _run(out, seconds, log)


def _run(out: Path, seconds: float, log) -> int:
    dsinput.offscreen(dsinput.find_hwnd())
    mcp = dsmcp.MCP()
    mcp.initialize()
    ep.set_mcp(mcp)
    probe = out / "probe.png"
    if not ep.pad_alive(mcp, log):
        log.write("pad dead: whole-session void injection\n")
        return 1
    if not ep.skip_credits(mcp, log, probe, 150.0):
        log.write("credits never skipped\n")
        return 1
    if not dssummon.load_save(mcp, log, probe, seconds):
        log.write("load failed\n")
        return 1
    if not dssummon.walk_to_battle(mcp, log, seconds, out):
        log.write("walk failed\n")
        return 1
    if ep.open_menu(mcp, 180.0, log) is None:
        log.write("menu never opened\n")
        return 1
    log.write(f"menu open t={time.monotonic():.1f}\n")
    mcp.shot(out / "menu.png")
    # Cloud weapon slots 0-1 adjacent, then single slots (Barret 0x58).
    scan(mcp, log, {
        "cloud_pair": bytes([0x51, 0xFF, 0xFF, 0xFF, 0x55, 0xFF, 0xFF, 0xFF]),
        "bahamut": bytes([0x51, 0xFF, 0xFF, 0xFF]),
        "neo_bahamut": bytes([0x55, 0xFF, 0xFF, 0xFF]),
        "bahamut_zero": bytes([0x58, 0xFF, 0xFF, 0xFF]),
    })
    log.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seconds", type=float, default=240.0)
    a = ap.parse_args()
    return run(a.out, a.seconds)


if __name__ == "__main__":
    raise SystemExit(main())
