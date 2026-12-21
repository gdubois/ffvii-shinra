"""Probe: what releases MENU==0x0018 after the first Limit confirm?

Drives load+walk with the dssummon helpers, opens the menu, confirms
once, then holds circle 3 s, polls idle 3 s, and presses circle with
400 ms holds, logging MENU every 0.2 s through each phase.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dsepisode as ep
import dsmcp
import dssummon
from dsinput import find_hwnd, offscreen

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("work/qa_probe_lock")
out.mkdir(parents=True, exist_ok=True)
probe = out / "probe.png"
offscreen(find_hwnd())
mcp = dsmcp.MCP()
mcp.initialize()
ep.set_mcp(mcp)
with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
    def say(s):
        log.write(s + "\n")

    assert ep.pad_alive(mcp, log), "pad dead"
    assert ep.skip_credits(mcp, log, probe, 150.0), "credits"
    assert dssummon.load_save(mcp, log, probe, 60.0), "load"
    say("field reached")
    assert dssummon.walk_to_battle(mcp, log, 300.0, out), "battle"
    say("battle started")
    assert ep.open_menu(mcp, 20.0, log) is not None, "menu"
    say("menu open")

    def poll(tag, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            say(f"{tag} menu={mcp.read_mem16(ep.MENU):#06x} "
                f"CLK={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#x}")
            time.sleep(0.2)

    poll("pre", 1.0)
    ep.tap(ep.PAD_CIRCLE)
    say("confirm 1 sent")
    poll("after1", 2.0)
    mcp.shot(out / "lock_1.png")
    # Hold circle 3 s via repeated long taps
    end = time.monotonic() + 3.0
    while time.monotonic() < end:
        ep.tap(ep.PAD_CIRCLE, hold_ms=400)
        say(f"hold menu={mcp.read_mem16(ep.MENU):#06x}")
    poll("idle", 3.0)
    mcp.shot(out / "lock_2.png")
    for i in range(6):
        ep.tap(ep.PAD_CIRCLE, hold_ms=400)
        say(f"tap400 {i} menu={mcp.read_mem16(ep.MENU):#06x}")
        time.sleep(0.5)
    mcp.shot(out / "lock_3.png")
    poll("tail", 2.0)
print("probe done")
