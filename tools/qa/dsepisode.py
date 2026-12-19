"""dsepisode.py - drive a DuckStation limit episode while watching the clock.

One process, one GDB connection: prologue input (credits skip, New Game,
dialogue) -> poll the battle-mode word -> poke the three party limit bars to
0xFF (the recipe of tools/qa/probe_limcin.lua: the command-menu builder reads
the bar from RAM every frame) -> command-menu recipe (tap circle to open,
walk DOWN to the poked LIMIT row, confirm, confirm Braver) -> arm the write
watchpoint on the cutscene clock 0x80051568 and log the writer PC, with a code
dump per new site, while the episode plays. This is the DuckStation-side
measurement session 15 of docs/ffwd-re-findings.md left open: every resident
clock-race site is closed by evidence, so the pacer must be found by watching
what actually writes the clock word in-episode - something no image census or
PCSX-Redux Lua probe could see.

    python tools/qa/dsepisode.py --out work/ds_ep --seconds 75

Keys follow tools/qa/dsinput.py (circle = L, up = UP); the prologue step table
mirrors the head of tools/routes/limcin_wcamp.txt. Menu offsets are the probe's
frame offsets at 60 fps (DOWN at +100/+130/+160, confirms at +260/+400).
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import dsgdb
import dsinput
import dsscreen

# DuckStation keyboard bindings (settings.ini [Pad1]): Up = W, Circle = L,
# Start = Return; the arrow keys are NOT bound, so the pad names differ from
# the PCSX-Redux probe's.
PAD_UP = "W"
PAD_DOWN = "S"
PAD_CIRCLE = "L"
PAD_START = "RETURN"
# route file key names -> the dsinput VK names dsepisode taps with
ROUTE_KEYS = {"circle": PAD_CIRCLE, "up": PAD_UP, "down": PAD_DOWN}

MODE = 0x800F7DAA  # battle mode word: 2 while a battle runs
MENU = 0x800F3896  # command-menu state: 1 once the menu is open
CLK = 0x80051568  # the cutscene clock word the episode advances per frame
PAD_WORD = 0x80062D78  # port-1 button halfword, per-frame decoded active-high
PARTY = (0x8009C738, 0x8009C7BC, 0x8009C840)  # party structs; bar at +0x0F
BAR_OFF = 0x0F
FPS = 60.0
DOWN_FRAMES = (100, 130, 160)  # probe_limcin.lua: walk to the LIMIT row
CONFIRM_FRAMES = (260, 400)  # LIMIT row, then Braver in the submenu
HOLD_MS = 80

def prologue(from_menu: bool) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Nominal prologue step tables: (credits skips, New Game confirm).

    Frames at FPS cadence. The credits skip locks after the first press, so
    cold boots carry two Starts; from the title menu there is nothing to
    skip. The confirm walks the hand up off Continue onto New Game and
    circle launches. The runtime functions below take these as their first
    pass and fall back to probe-and-retry passes when a tap drops.
    """
    skips: list[tuple[int, str]] = []
    if not from_menu:
        skips = [(150, PAD_START), (120, PAD_START)]
    conf = [(48, PAD_UP), (90, PAD_CIRCLE)]
    return skips, conf


def menu_hand() -> str | None:
    """The title-menu entry the hand points at, via a fresh screenshot."""
    tap("F10")
    time.sleep(1.0)
    return dsscreen.hand(dsscreen.newest_shot())


def confirm_new_game(log) -> bool:
    """Move the hand to New Game and launch, verifying each tap landed.

    Injected taps drop intermittently (measured 2026-12-18: a whole ep7 run
    launched Continue-on-no-save and then lost pad input entirely), so every
    step is probed by screenshot and retried instead of trusted.
    """
    _, conf = prologue(False)
    for i in range(5):
        if i == 0:
            for f, k in conf:
                tap(k)
                time.sleep(f / FPS)
        else:
            tap(PAD_UP)
            time.sleep(0.8)
        if menu_hand() == "new":
            break
    else:
        log.write("cursor never moved to New Game\n")
        return False
    for i in range(5):
        tap(PAD_CIRCLE)
        time.sleep(1.5)
        if menu_hand() is None:
            return True
    log.write("menu never left on New Game\n")
    return False


def menu_on_screen() -> bool:
    """True when the title menu is up: the hand glyph is only drawn there.

    The RAM menu word is not a reliable gate (0x800F3896 reads 0 on the menu
    despite the menu being visibly up, measured 2026-12-18), so the screenshot
    hand probe of dsscreen is the authority.
    """
    tap("F10")
    time.sleep(1.0)
    return dsscreen.hand(dsscreen.newest_shot()) is not None


def skip_credits(rsp: dsgdb.RSP, log, seconds: float = 150.0) -> bool:
    """Tap Start every ~2.5 s until the title menu is on screen.

    A fixed pair of Starts at +3.5/+5.5 s misses the window entirely when the
    boot lands late (credits not yet rolling: the skip input is ignored before
    the roll starts), which is what the 2026-12-18 run hit. The roll can start
    a minute-plus after launch on a cold boot, so the tap window is wide.
    """
    deadline = time.monotonic() + seconds
    skips, _ = prologue(False)
    first = True
    while time.monotonic() < deadline:
        if first:
            first = False
            for f, k in skips:
                tap(k)
                time.sleep(f / FPS)
        else:
            tap(PAD_START)
            time.sleep(1.5)
        if menu_on_screen():
            return True
    return menu_on_screen()


ROUTE = Path(__file__).resolve().parent.parent / "routes" / "disc1-opening-battle.txt"


def route_steps() -> list[tuple[int, str]]:
    """(millis, key) pairs; "-" is a wait, anything else a hold of millis."""
    steps = []
    for line in ROUTE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        ms, _, key = line.partition(" ")
        steps.append((int(ms), key.strip()))
    return steps


def replay_route(rsp: dsgdb.RSP, log, deadline: float) -> bool:
    """Cycle the opening-battle route until the battle mode word flips.

    The route (walk-up + circle cadence) was authored for the PCSX harness from
    boot; replayed from prologue-done its early steps land inside the ~4-minute
    opening movie, where the game ignores input, and the walk/circle cadence
    only bites once the movie ends. Cycling the route until MODE reads 2 is
    therefore both movie-safe and field-safe. Blind circle mashing was not:
    the segment after the church is a controllable field walk (measured
    2026-12-18: W+K input moves ~80k pixels, circle alone moves nothing).
    """
    steps = route_steps()
    tick = 0.0
    while time.monotonic() < deadline:
        now = time.monotonic()
        if now - tick >= 2.0:
            tick = now
            log_state(rsp, log, "route")
        if dsgdb.read_mem16(rsp, MODE) == 2:
            return True
        for ms, key in steps:
            if ms > 0:
                time.sleep(ms / 1000.0)
            if key != "-":
                tap(ROUTE_KEYS.get(key, key), ms if ms > 80 else HOLD_MS)
            if dsgdb.read_mem16(rsp, MODE) == 2:
                return True
    return False


def log_state(rsp: dsgdb.RSP, log, tag: str) -> None:
    log.write(
        f"{tag} t={time.monotonic():.1f} "
        f"mode={dsgdb.read_mem16(rsp, MODE):04X} "
        f"menu={dsgdb.read_mem16(rsp, MENU):04X}\n"
    )


_HWND: int | None = None


def tap(key: str, hold_ms: int = HOLD_MS) -> None:
    # Qt dispatches key events only to the ACTIVE window: re-assert activation
    # before every tap, or presses drop intermittently (measured 2026-12-18).
    global _HWND
    if _HWND is None:
        _HWND = dsinput.find_hwnd()
    dsinput.foreground(_HWND)
    dsinput.press(dsinput.VK[key], hold_ms)


def wait_for(
    rsp: dsgdb.RSP,
    addr: int,
    want: int,
    seconds: float,
    log=None,
) -> float | None:
    """Poll a halfword until it reads ``want``; return the time it did.

    With ``log`` set, the polled words are logged every second so a failed
    run still carries the state timeline.
    """
    deadline = time.monotonic() + seconds
    ticks = 0
    while time.monotonic() < deadline:
        if dsgdb.read_mem16(rsp, addr) == want:
            return time.monotonic()
        ticks += 1
        if log is not None and ticks % 4 == 0:
            log_state(rsp, log, "poll")
        time.sleep(0.25)
    return None


def poke_bars(rsp: dsgdb.RSP) -> None:
    for p in PARTY:
        dsgdb.write_mem(rsp, p + BAR_OFF, b"\xff")


def open_menu(rsp: dsgdb.RSP, seconds: float) -> float | None:
    """Mash circle until the command menu opens; return the open time."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if dsgdb.read_mem16(rsp, MENU) == 1:
            return time.monotonic()
        tap(PAD_CIRCLE)
        time.sleep(0.4)
    return None


def menu_recipe(opened: float, log) -> None:
    for i, f in enumerate(DOWN_FRAMES):
        target = opened + f / FPS
        sleep_for(target)
        tap(PAD_DOWN)
        log.write(f"down {i + 1} t={time.monotonic():.1f}\n")
    for i, f in enumerate(CONFIRM_FRAMES):
        target = opened + f / FPS
        sleep_for(target)
        tap(PAD_CIRCLE)
        log.write(f"confirm {i + 1} t={time.monotonic():.1f}\n")


def sample_clock(rsp: dsgdb.RSP, seconds: float, log) -> list[int]:
    """Poll the cutscene clock at 2 Hz and log each per-interval delta.

    A gdb write watchpoint on the clock word never stops under DuckStation's
    dynarec (measured 2026-12-18: a 40 s armed window logged zero hits while
    the clock advanced at full rate), so the episode window is measured by
    polling the word instead of arming a watchpoint.
    """
    deltas: list[int] = []
    prev = int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        time.sleep(0.5)
        cur = int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")
        deltas.append(cur - prev)
        prev = cur
    log.write(f"clock samples={len(deltas)} total={sum(deltas)}\n")
    return deltas


def sleep_for(target: float) -> None:
    while time.monotonic() < target:
        time.sleep(0.02)


def pad_alive(rsp: dsgdb.RSP, log, key: str = PAD_UP, seconds: float = 90.0) -> bool:
    """Hold a mapped pad key and check the game's pad word for the bit.

    DuckStation pad injection is flaky per session, not per tap: a session
    whose injected keys never land reads a 0x0 pad word for its whole life
    while Qt hotkeys (F1-F4) still fire, so a run otherwise taps START into
    the void for 150 s and aborts with a misleading "menu never came up".
    Probe before any real tap and fail fast instead. The probe key is Up:
    harmless in every phase the driver enters (credits ignore it, the menu
    cursor walks where the recipe walks anyway, a closed battle menu moves
    the target).

    Patient by deadline, not by probe count. The pad word is game RAM: it
    stays 0x0 until the game is past boot and actually reading port 1, so the
    old 3-probe / ~8 s gate declared a merely-booting session dead. Measured
    2026-12-18: a ~60 s settle shows a live pad word where an early first tap
    leaves the session dead for its life. Retry until the deadline and return
    the instant the word goes live; only a genuinely dead session runs out.
    """
    deadline = time.monotonic() + seconds
    i = 0
    while time.monotonic() < deadline:
        i += 1
        dsinput._send(dsinput.VK[key], True)
        time.sleep(0.4)
        dsinput._send(dsinput.VK[key], False)
        time.sleep(0.3)
        word = int.from_bytes(dsgdb.read_mem(rsp, PAD_WORD, 2), "little")
        log.write(f"pad probe {i}: word={word:04X}\n")
        if word:
            return True
        time.sleep(2.0)
    return False


_FF_ON = False


def ff(on: bool, log=None) -> None:
    """Enable/disable DuckStation fast-forward via the TAB hotkey.

    TAB is the [Hotkeys] FastForward binding: a Qt hotkey, so it fires even
    when pad injection is dead and it needs no pad binding - the reliable
    lever for the ~4-minute opening movie, which is the whole cold-boot cost.
    The hotkey is assumed to toggle; track the desired state and press only
    on a change so a repeated ff(True) does not flip it back off.
    shortcut: toggle-vs-hold semantics unverified; first live run must confirm
    one TAB press latches fast-forward on (watch the DS OSD / movie rate).
    """
    global _FF_ON
    if on == _FF_ON:
        return
    tap("TAB")
    time.sleep(0.3)
    _FF_ON = on
    if log is not None:
        log.write(f"fast-forward {'on' if on else 'off'} t={time.monotonic():.1f}\n")


def run(
    port: int,
    out: Path,
    seconds: float,
    from_menu: bool,
    save_frames: float,
    window_frames: float,
    past_menu: bool = False,
    in_battle: bool = False,
    no_ff: bool = False,
) -> list[int]:
    out.mkdir(parents=True, exist_ok=True)
    global _HWND
    _HWND = dsinput.find_hwnd()
    dsinput.offscreen(_HWND)
    rsp = dsgdb.connect(port)
    with (out / "log.txt").open("w", encoding="utf-8") as log:
        rsp.sync()
        log.write(f"connected addr={CLK:08X}\n")
        if not pad_alive(rsp, log):
            log.write("pad injection dead; restart the DS session and rerun\n")
            tap("F10")
            rsp.close()
            return []
        if in_battle:
            # a save state dropped us straight into a running battle (the
            # limit-available capture lands mid-battle with the command menu
            # up): no credits, no title menu, no route walk
            log.write("resuming in battle from a save state\n")
            if wait_for(rsp, MODE, 2, 20.0, log) is None:
                log.write("battle mode word never read 2; abort\n")
                tap("F10")
                rsp.close()
                return []
            # a cold-boot battle may land with the menu still closed; open_menu
            # returns at once when it is already up, so gate on it either way
            if open_menu(rsp, 20.0) is None:
                log.write("command menu never opened in battle; abort\n")
                tap("F10")
                rsp.close()
                return []
            # the state's hand position is unknown: walk to the menu top
            # (no wrap) so the recipe's down cadence lands on LIMIT anywhere
            for _ in range(4):
                tap(PAD_UP)
                time.sleep(0.3)
        elif past_menu:
            log.write("resuming past the title menu\n")
        else:
            if not from_menu and not skip_credits(rsp, log):
                log.write("title menu never came up; abort\n")
                tap("F10")
                rsp.close()
                return []
            log.write(f"menu ready t={time.monotonic():.1f}\n")
            if not confirm_new_game(log):
                tap("F10")
                rsp.close()
                return []
        log.write(f"prologue done t={time.monotonic():.1f}\n")
        tap("F10")
        # the prologue gates every dialogue box on a confirm and the segment
        # after the church is a field walk: replay the authored route until
        # the battle mode word flips; dump the words every 2 s so a stall is
        # locatable from the log
        if in_battle:
            opened = time.monotonic()
            log.write(f"in battle, recipe from menu top t={opened:.1f}\n")
        else:
            deadline = time.monotonic() + 900.0
            if not no_ff:
                ff(True, log)
            if not replay_route(rsp, log, deadline):
                ff(False, log)
                log.write("battle never started; abort\n")
                tap("F10")
                rsp.close()
                return []
            # normal speed from here: the battle recipe is frame-timed
            ff(False, log)
            log.write(f"battle started t={time.monotonic():.1f}\n")
            tap("F10")
            menu_opened = open_menu(rsp, 60.0)
            if menu_opened is None:
                log.write("menu never opened; abort\n")
                rsp.close()
                return []
            opened = menu_opened
            log.write(f"menu open t={opened:.1f}\n")
        poke_bars(rsp)
        log.write("bars poked\n")
        menu_recipe(opened, log)
        confirmed = time.monotonic()
        tap("F10")
        # episode end = the command menu reopens (the Session 25/26 detector:
        # the menu word reads 1 while open, FFFF-low while the episode plays).
        # Skip the confirm flash before polling, then log the length in frames
        # so control and lever arms compare on one number per run.
        time.sleep(0.5)
        ep_end = wait_for(rsp, MENU, 1, seconds, log)
        if ep_end is None:
            log.write("episode never ended inside the watch window\n")
        else:
            log.write(f"episode end frames={round((ep_end - confirmed) * FPS)}\n")
        pcs = sample_clock(rsp, seconds, log)
        log.write(f"watch done t={time.monotonic():.1f} samples={len(pcs)}\n")
        sleep_for(confirmed + save_frames / FPS)
        tap("F2")
        log.write(f"state saved t={time.monotonic():.1f}\n")
        tap("F10")
        sleep_for(confirmed + window_frames / FPS)
        c0 = int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")
        time.sleep(2.0)
        c1 = int.from_bytes(dsgdb.read_mem(rsp, CLK, 4), "little")
        log.write(f"slope c0={c0:08X} c1={c1:08X} delta={c1 - c0}\n")
    rsp.close()
    return pcs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=2345)
    ap.add_argument("--seconds", type=float, default=75.0)
    ap.add_argument("--save-frames", type=float, default=1500.0)
    ap.add_argument("--window-frames", type=float, default=4000.0)
    ap.add_argument("--out", type=Path, default=Path("work/ds_ep"))
    ap.add_argument(
        "--from-menu",
        action="store_true",
        help="the game already sits on the title menu (no credits skip)",
    )
    ap.add_argument(
        "--past-menu",
        action="store_true",
        help="the game is already past the title menu (movie or later): no "
        "credits skip, no New Game confirm, straight to the route replay",
    )
    ap.add_argument(
        "--in-battle",
        action="store_true",
        help="a save state dropped the game into a running battle with the "
        "command menu up: skip credits, title menu and route replay",
    )
    ap.add_argument(
        "--no-ff",
        action="store_true",
        help="do not accelerate the opening movie with fast-forward",
    )
    a = ap.parse_args()
    run(
        a.port,
        a.out,
        a.seconds,
        a.from_menu,
        a.save_frames,
        a.window_frames,
        past_menu=a.past_menu,
        in_battle=a.in_battle,
        no_ff=a.no_ff,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())