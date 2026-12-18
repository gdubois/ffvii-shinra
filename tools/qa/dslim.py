"""dslim.py - DuckStation limit-cinematic clock experiment (feature #2 RE).

Session 15 closed every resident lever: the cutscene clock word 0x80051568 is
written by a pacer outside every image the PCSX-Redux harness can reach. This
driver measures the one remaining question with DuckStation's GDB server: is
the clock word an *input* to the cinematic (pacer compares it against a
threshold and ends the episode when it arrives) or merely an *output*?

Recipe (same words as tools/qa/probe_limcin.lua, injected over GDB instead of
Lua): cold boot -> credits skip -> New Game -> opening movie -> dialogue ->
opening battle (mode word 2) -> party limit bars poked to 0xFF -> circle opens
the command menu -> DOWN x3 walks to the LIMIT row -> circle confirms -> the
limit cinematic runs. Then three phases: OBSERVE (clock slope, no interference),
JUMP (the clock word is advanced ~4000 counts per 0.25 s poll through GDB M
packets - a data write, no code hooked), END (watch whether the cinematic
terminates early, i.e. the clock is the threshold input).

    python tools/qa/dslim.py --out work/dslim1 [--jump-start 15]

Screenshots land in the DS screenshot folder; the driver copies checkpoints
into <out>/ and logs every clock sample to <out>/log.txt.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsgdb
import dsinput
import dsscreen

MODE = 0x800F7DAA  # halfword: 2 = battle mode
MENU = 0x800F3896  # halfword: 1 = command menu open
CLK = 0x80051568  # word: cutscene clock
EP = 0x8009C560  # halfword: episode class (2 = limit cinematic)
PARTY = (0x8009C738, 0x8009C7BC, 0x8009C840)  # limit bar = byte +0x0F
BAR_OFF = 0x0F

MOVIE_S = 260.0  # opening movie, not skippable
CREDITS_S = 45.0  # credit-skip tap window (rolls for minutes until skipped)
DIALOG_S = 240.0  # dialogue/field taps before the battle
OBSERVE_S = 15.0
END_S = 25.0
JUMP_STEP = 4000  # clock counts added per poll during JUMP
POLL_S = 0.25


def tap(key: str, hold_ms: int = 120) -> None:
    dsinput.foreground(dsinput.find_hwnd())
    dsinput.press(dsinput.VK[key], hold_ms)


def shot(out: Path, name: str) -> Path | None:
    before = dsscreen.newest_shot()
    tap("F10", 80)
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        p = dsscreen.newest_shot()
        if p and p != before:
            dst = out / name
            shutil.copyfile(p, dst)
            return dst
        time.sleep(0.2)
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=2345)
    ap.add_argument("--out", type=Path, default=Path("work/dslim"))
    ap.add_argument("--jump-start", type=float, default=OBSERVE_S,
                    help="seconds of clean observation before the JUMP phase")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    log = (a.out / "log.txt").open("w", encoding="utf-8")

    def say(fmt: str, *args: object) -> None:
        line = f"{time.time():.3f} " + (fmt % args if args else fmt)
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    rsp = dsgdb.connect(a.port)
    say("connect stop=%r", rsp.sync())

    def w16(addr: int) -> int:
        return int.from_bytes(dsgdb.read_mem(rsp, addr, 2), "little")

    def clk() -> int:
        return int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")

    # boot phase: credits out, New Game, movie. The credits roll for minutes and
    # only skip on a press *during* the roll, so tap RETURN on a cadence for the
    # whole window instead of one early tap (a single tap lands before the first
    # card and is wasted).
    t_end = time.monotonic() + CREDITS_S
    while time.monotonic() < t_end:
        tap("RETURN")
        time.sleep(1.2)
    shot(a.out, "menu.png")
    tap("W")  # hand: Continue -> New Game
    time.sleep(1.5)
    shot(a.out, "after_up.png")
    tap("L")  # circle confirms New Game
    time.sleep(3.0)
    shot(a.out, "after_confirm.png")
    say("movie wait")
    time.sleep(MOVIE_S)
    # dialogue/field taps until the battle mode word appears
    t_end = time.monotonic() + DIALOG_S
    taps = 0
    while time.monotonic() < t_end:
        if w16(MODE) == 2:
            break
        tap("L")
        taps += 1
        if taps % 24 == 0:  # every minute: screen + word trace
            say("dialog t%ds mode=%04X", int(taps * 2.5), w16(MODE))
            shot(a.out, f"dialog_{taps:03d}.png")
        time.sleep(2.5)
    if w16(MODE) != 2:
        say("no battle within dialogue window (mode=%04X)", w16(MODE))
        shot(a.out, "no_battle.png")
        rsp.close()
        return 1
    say("battle mode, poking bars")
    for p in PARTY:
        dsgdb.write_mem(rsp, p + BAR_OFF, b"\xff")
    shot(a.out, "battle.png")
    tap("L")  # open the command menu on the first party turn
    t_end = time.monotonic() + 30
    while time.monotonic() < t_end and w16(MENU) != 1:
        tap("L")
        time.sleep(1.0)
    if w16(MENU) != 1:
        say("menu never opened (menu=%04X)", w16(MENU))
        shot(a.out, "no_menu.png")
        rsp.close()
        return 1
    time.sleep(1.5)  # cursor settles on Attack
    for _ in range(3):  # walk DOWN to the poked LIMIT row
        tap("S")
        time.sleep(0.5)
    shot(a.out, "menu_limit.png")
    tap("L")  # confirm the limit: the cinematic runs
    t_end = time.monotonic() + 30
    while time.monotonic() < t_end and w16(EP) != 2:
        time.sleep(0.5)
    say("episode word ep=%04X mode=%04X", w16(EP), w16(MODE))
    shot(a.out, "cinematic.png")

    # OBSERVE: clean clock slope
    t0 = time.monotonic()
    samples: list[tuple[float, int, int]] = []
    while time.monotonic() - t0 < a.jump_start:
        now = time.monotonic() - t0
        samples.append((now, clk(), w16(EP)))
        time.sleep(POLL_S)
    if len(samples) > 1:
        dt = samples[-1][0] - samples[0][0]
        dc = samples[-1][1] - samples[0][1]
        say("observe slope %.1f counts/s over %.1fs", dc / dt, dt)
    say("JUMP phase: +%d counts per poll", JUMP_STEP)
    shot(a.out, "jump_start.png")
    t0 = time.monotonic()
    while time.monotonic() - t0 < 12.0:
        dsgdb.write_mem(rsp, CLK, (clk() + JUMP_STEP).to_bytes(4, "little"))
        time.sleep(POLL_S)
    shot(a.out, "jump_mid.png")
    say("after jump: clk=%08X ep=%04X mode=%04X", clk(), w16(EP), w16(MODE))

    # END: does the cinematic terminate early?
    t_end = time.monotonic() + END_S
    ended = None
    while time.monotonic() < t_end:
        ep, mode = w16(EP), w16(MODE)
        if ep != 2 or mode != 2:
            ended = (time.monotonic() - t0, ep, mode)
            break
        time.sleep(0.5)
    say("end phase: %r clk=%08X", ended, clk())
    shot(a.out, "end.png")
    rsp.close()
    log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
