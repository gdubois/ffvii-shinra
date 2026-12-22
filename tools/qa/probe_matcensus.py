"""RAM census: does the battle party materia cache hold Cloud's
summons (81 Bahamut, 85 Neo Bahamut) after loading saves/summon.mcr?

Loads the save, walks to battle, opens the menu, dumps the party
struct region and searches for the summon ids. If 81/85 are absent
from RAM, the game dropped the materia at load (equipment/slot
filtering); if present, the menu greying is menu-logic, not data.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dsepisode as ep
import dslaunch
import dsmcp
import dssummon

_BUILD = os.environ.get("QA_BUILD", "archeology_ctb_chicago_color")
DISC = next(p for p in Path(_BUILD).glob("*.cue") if "[Disc 1]" in p.name)


def main() -> int:
    out = Path("work/qa_matcensus")
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "probe.png"
    dslaunch.launch(dslaunch.LaunchOptions(disc=DISC))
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
        # QA_POKE_EQUIP: poke weapon/armor bytes during battle load (the
        # command list may be built before MODE->1, so a post-battle poke
        # is too late; see dssummon.poke_bars).
        if not dssummon.walk_to_battle(
            mcp, log, 300.0, out, poke=bool(os.environ.get("QA_POKE_EQUIP"))
        ):
            log.write("walk failed\n"); return 1
        if ep.open_menu(mcp, 180.0, log) is None:
            log.write("menu never opened\n"); return 1
        time.sleep(3.0)
        # Dump the party struct region: 3 structs from 0x8009C738,
        # stride 0xCC (0x8009C738, 0x8009C7BC, 0x8009C840 -> next 0x8009C90C).
        data = mcp.read_mem(0x8009C000, 0x2000)
        hits = {mid: [hex(0x8009C000 + i) for i, b in enumerate(data) if b == mid]
                for mid in (81, 85, 88, 89)}
        log.write(f"summon id hits in 0x8009C000-0x8009E000: {hits}\n")
        for p in ep.PARTY:
            off = p - 0x8009C000
            log.write(f"struct {p:#x} full 132 bytes: {data[off:off+132].hex()}\n")
        # Second summon-id cluster at 0x8009D100: dump the region raw to
        # see whether it is a second materia array (menu may read it).
        log.write(f"0x8009D000-0x8009D200: {data[0x1000:0x1200].hex()}\n")
        mcp.shot(out / "menu.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
