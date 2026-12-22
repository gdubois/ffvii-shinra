"""probe_slot_cast.py - disc-only boot, MCP load_state, then cast.

-statefile at startup kills the fork's MCP server (measured
2026-12-22: initialize answers, then every tools/call is refused
while the restore runs). The proven entry is a disc-only launch
gated on the MCP bus, then load_state(slot) - the same shape as
work/qa_state_arm.py. The .sav must sit in the fork's savestates
dir as <serial>_<slot>.sav (copied from wherever the user saved
it). Restores, reports the landing words, opens the menu, and
casts with L2 held when --ffwd is given; the after-cast sample
polls MENU, MODE, the episode word, the hook span word and the
decoded pad word.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dsepisode as ep
import dsinput
import dslaunch
import dsmcp

EP_WORD = 0x8009C560
# Hook internals (tools/ffwd_amp.py): SPAN_WORD = CAVE + 160, the
# menu-closed countdown (SPAN_SEED 0x7FFF; armed below 0x7FE2);
# PAD_WORD is the decoded pad halfword, L2 = bit 0.
SPAN_WORD = 0x8004A700 + 160
PAD_WORD = 0x80062D78


def sample(mcp: dsmcp.MCP, log, out: Path, seconds: float = 40.0) -> None:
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
    ap.add_argument("--disc", type=Path, required=True)
    ap.add_argument("--slot", type=int, default=1)
    ap.add_argument("--ffwd", action="store_true", help="hold L2 through the cast")
    ap.add_argument("--seconds", type=float, default=40.0)
    ap.add_argument("--out", type=Path, default=Path("work/qa_slot_cast"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    dslaunch.kill_stale()
    proc = subprocess.Popen(dslaunch.build_argv(
        dslaunch.LaunchOptions(disc=a.disc)))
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
        # Park the window offscreen without raising it (user ruling
        # 2026-12-19): QA must never cover the user's windows.
        for _ in range(10):
            try:
                dsinput.offscreen(dsinput.find_hwnd(), activate=False)
                break
            except SystemExit:
                time.sleep(1.0)
        probe = a.out / "probe.png"
        with (a.out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
            if not ep.pad_alive(mcp, log):
                log.write("pad dead\n")
                return 1
            log.write(f"load_state slot={a.slot}: {mcp.call('load_state', slot=a.slot)}\n")
            # The restore re-dumps RAM and reconfigures video; a
            # read that answers can still return pre-restore zeros
            # (measured 2026-12-22: black screen, MODE=0 after 2 s).
            # Wait for MODE to read nonzero twice in a row.
            stable = 0
            for _ in range(60):
                try:
                    v = mcp.read_mem16(ep.MODE)
                except (dsmcp.MCPError, OSError):
                    stable = 0
                    time.sleep(1.0)
                    continue
                log.write(f"  settle MODE={v:#06x} t={time.monotonic():.1f}\n")
                stable = stable + 1 if v else 0
                if stable >= 2:
                    break
                time.sleep(1.0)
            else:
                log.write("MODE never settled after load_state\n")
                return 1
            mcp.shot(probe)
            log.write(f"restored mode={mcp.read_mem16(ep.MODE):#06x} "
                      f"menu={mcp.read_mem16(ep.MENU):#06x} "
                      f"clk={int.from_bytes(mcp.read_mem(ep.CLK, 4), 'little'):#010x} "
                      f"ep={mcp.read_mem16(EP_WORD):#06x} "
                      f"span={mcp.read_mem16(SPAN_WORD):#06x} "
                      f"pad={mcp.read_mem16(PAD_WORD):#06x} "
                      f"t={time.monotonic():.1f}\n")
            # The state lands with the summon submenu already open
            # (measured 2026-12-22: Ifrit row, MP needed): one
            # Circle fires the cast. L2 arms at the FIRST menu-closed
            # read (FFFF), as dssummon does: arming before the press
            # loses the hold during the ~20 s confirm-pending phase
            # (measured 2026-12-22: pad drops ~3 s after the press),
            # and the span is already seeded by then.
            mcp.press("circle", 36)
            log.write(f"circle fired ffwd={a.ffwd} "
                      f"t={time.monotonic():.1f}\n")
            l2_held = False
            try:
                if a.ffwd:
                    for _ in range(120):  # 30 s at 0.25 s/poll
                        if mcp.read_mem16(ep.MENU) == 0xFFFF:
                            break
                        time.sleep(0.25)
                    mcp.call("press_button", button="l2",
                             duration_frames=60 * int(a.seconds) + 1800)
                    l2_held = True
                    log.write(f"L2 armed at FFFF "
                              f"t={time.monotonic():.1f}\n")
                sample(mcp, log, a.out, a.seconds)
            finally:
                if l2_held:
                    mcp.call("release_button", button="l2")
        return 0
    finally:
        proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
