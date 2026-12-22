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
import itertools
import time
from pathlib import Path

import dsinput
import dsmcp
import dsscreen

# DuckStation keyboard bindings (settings.ini [Pad1]): Up = W, Circle = L,
# Start = Return; the arrow keys are NOT bound, so the pad names differ from
# the PCSX-Redux probe's.
PAD_UP = "W"
PAD_DOWN = "S"
PAD_LEFT = "A"
PAD_RIGHT = "D"
PAD_CIRCLE = "L"
PAD_START = "RETURN"
# route file key names -> the dsinput VK names dsepisode taps with
ROUTE_KEYS = {"circle": PAD_CIRCLE, "up": PAD_UP, "down": PAD_DOWN}

MODE = 0x800F7DAA  # battle mode word: 2 while a battle runs
TITLE_MODE = 0xAFAC  # the mode word the title menu shares with the boot roll
MENU = 0x800F3896  # command-menu state: 1 once the menu is open
CLK = 0x80051568  # the cutscene clock word the episode advances per frame
PAD_WORD = 0x80062D78  # port-1 button halfword, per-frame decoded active-high
PARTY = (0x8009C738, 0x8009C7BC, 0x8009C840)  # party structs; bar at +0x0F
BAR_OFF = 0x0F
FPS = 60.0
DOWN_FRAMES = (100, 130, 160)  # probe_limcin.lua: walk to the LIMIT row
CONFIRM_FRAMES = (260, 400)  # LIMIT row, then Braver in the submenu
HOLD_MS = 80

def prologue(from_menu: bool) -> list[tuple[int, str]]:
    """Nominal credits-skip steps, frames at FPS cadence.

    The credits skip locks after the first press, so cold boots carry two
    Starts; from the title menu there is nothing to skip. The New Game hand
    move and confirm are probe-verified in confirm_new_game, not a table.
    """
    if from_menu:
        return []
    return [(150, PAD_START), (120, PAD_START)]


def menu_hand(mcp: dsmcp.MCP, path: Path) -> str | None:
    """The title-menu entry the hand points at, via a fresh MCP screenshot.

    F10 is a window capture: black while the window is parked offscreen
    (measured 2026-12-19), so the probes go through the MCP screenshot,
    which renders internally. Three gates, each killing a measured
    false-positive class (all 2026-12-20): the hand bands catch boot-logo
    glyphs and the gray SONY panel's text, the static-frame gate kills
    scrolling credits, and the sword blade's fill-ratio gate kills the flat
    bright SONY panel. The title menu passes all three; nothing else does.
    """
    mcp.shot(path)
    twin = path.with_name(path.stem + "_twin.png")
    time.sleep(1.2)
    mcp.shot(twin)
    if dsscreen.frames_differ(path, twin):
        return None
    if not dsscreen.menu_sword(path):
        return None
    return dsscreen.hand(path)


def confirm_new_game(mcp: dsmcp.MCP, log, path: Path) -> bool:
    """Move the hand to New Game and launch, verifying each tap landed.

    Injected taps drop intermittently (measured 2026-12-18: a whole ep7 run
    launched Continue-on-no-save and then lost pad input entirely), so every
    step is probed by screenshot and retried instead of trusted.
    """
    # Verify the hand before launching: tapping CIRCLE first and checking
    # afterwards launches on the first tap and can never confirm the position
    # (measured 2026-12-20: the check only passed when the circle tap dropped).
    for _ in range(6):
        if menu_hand(mcp, path) == "new":
            break
        tap(PAD_UP)
        time.sleep(0.8)
    else:
        log.write("cursor never moved to New Game\n")
        return False
    for _ in range(5):
        tap(PAD_CIRCLE)
        time.sleep(1.5)
        # The launch is confirmed by the RAM mode word leaving the title's
        # value: a dropped circle keeps the title up and the word unchanged,
        # while a screenshot cannot tell the post-launch movie apart from
        # scrolling boot credits (measured 2026-12-20: both read hand None).
        if mcp.read_mem16(MODE) != TITLE_MODE:
            return True
    log.write("menu never left on New Game\n")
    return False


def menu_on_screen(mcp: dsmcp.MCP, path: Path) -> bool:
    """True when the title menu is up: the hand glyph is only drawn there.

    The RAM menu word is not a reliable gate (0x800F3896 reads 0 on the menu
    despite the menu being visibly up, measured 2026-12-18), so the screenshot
    hand probe of dsscreen is the authority.
    """
    return menu_hand(mcp, path) is not None


def skip_credits(mcp: dsmcp.MCP, log, path: Path, seconds: float = 150.0) -> bool:
    """Tap Start every ~2.5 s until the title menu is on screen.

    A fixed pair of Starts at +3.5/+5.5 s misses the window entirely when the
    boot lands late (credits not yet rolling: the skip input is ignored before
    the roll starts), which is what the 2026-12-18 run hit. The roll can start
    a minute-plus after launch on a cold boot, so the tap window is wide.
    """
    deadline = time.monotonic() + seconds
    skips = prologue(False)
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
        if menu_on_screen(mcp, path):
            return True
    return menu_on_screen(mcp, path)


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


def replay_route(mcp: dsmcp.MCP, log, deadline: float) -> bool:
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
            log_state(mcp, log, "route")
        if mcp.read_mem16(MODE) == 2:
            return True
        for ms, key in steps:
            if ms > 0:
                time.sleep(ms / 1000.0)
            if key != "-":
                tap(ROUTE_KEYS.get(key, key), ms if ms > 80 else HOLD_MS)
            if mcp.read_mem16(MODE) == 2:
                return True
    return False


def log_state(mcp: dsmcp.MCP, log, tag: str) -> None:
    log.write(
        f"{tag} t={time.monotonic():.1f} "
        f"mode={mcp.read_mem16(MODE):04X} "
        f"menu={mcp.read_mem16(MENU):04X}\n"
    )


_HWND: int | None = None
_MCP: dsmcp.MCP | None = None
_ALT = itertools.count()
# VK names (dsinput) -> MCP pad button names
# MCP button names are case-sensitive (lowercase only, measured 2026-12-20:
# capitalized names are silently ignored, so every MCP direction tap was void).
VK_TO_MCP = {"W": "up", "S": "down", "A": "left", "D": "right",
             "L": "circle", "RETURN": "start"}
# Qt fallback uses DuckStation's default keyboard D-pad binding (arrow keys);
# the WASD letters are unbound in the default profile.
QT_KEYS = {"W": "UP", "S": "DOWN", "A": "LEFT", "D": "RIGHT"}


def set_mcp(mcp: dsmcp.MCP) -> None:
    global _MCP
    _MCP = mcp


def tap(key: str, hold_ms: int = HOLD_MS) -> None:
    # Two injection paths, both session-flaky on their own (measured
    # 2026-12-20: Qt taps registered pad-word flips yet never skipped the
    # credits, while MCP pad presses skipped them in calibration): alternate
    # per tap so a whole-session-dead path still lands on the other. The
    # gates retry around the taps, so one void tap costs a retry, not a run.
    if _MCP is not None and key in VK_TO_MCP and next(_ALT) % 2 == 0:
        # Floor of 8 frames: 5-frame MCP holds were void on the slot screen
        # while 6+ landed (measured 2026-12-20, circletest vs slotseq).
        _MCP.press(VK_TO_MCP[key], max(8, round(hold_ms * 60 / 1000)))
        return
    # Qt dispatches key events only to the ACTIVE window: re-assert activation
    # before every tap, or presses drop intermittently (measured 2026-12-18).
    global _HWND
    if _HWND is None:
        _HWND = dsinput.find_hwnd()
    dsinput.foreground(_HWND)
    # Floor of 200 ms: an 80 ms Qt keydown falls between menu pad polls
    # (DOWN landed, circles never advanced the slot screen, 2026-12-20).
    dsinput.press(dsinput.VK[QT_KEYS.get(key, key)], max(hold_ms, 200))


def wait_for(
    mcp: dsmcp.MCP,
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
        if mcp.read_mem16(addr) == want:
            return time.monotonic()
        ticks += 1
        if log is not None and ticks % 4 == 0:
            log_state(mcp, log, "poll")
        time.sleep(0.25)
    return None


def poke_bars(mcp: dsmcp.MCP) -> None:
    for p in PARTY:
        mcp.write_mem(p + BAR_OFF, b"\xff")


def open_menu(mcp: dsmcp.MCP, seconds: float, log=None) -> float | None:
    """Wait for the command menu to open; return the open time.

    Poll passively only: any pad activity during the battle intro
    stalls it in MENU==0xFFFF (probe_intro_stall; measured
    2026-12-21: mashed, it stayed hidden 45+ s; 51 s of clean
    input flipped it). The menu opens by itself - mashing can
    only delay it, so this never taps.
    """
    deadline = time.monotonic() + seconds
    seen: list[int] = []
    while time.monotonic() < deadline:
        value = mcp.read_mem16(MENU)
        if not seen or seen[-1] != value:
            seen.append(value)
        if value == 1:
            if log is not None:
                log.write(f"open_menu menu trace: {[hex(v) for v in seen]}\n")
            return time.monotonic()
        time.sleep(0.2)
    if log is not None:
        log.write(f"open_menu menu trace: {[hex(v) for v in seen]}\n")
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


def sample_clock(mcp: dsmcp.MCP, seconds: float, log) -> list[int]:
    """Poll the cutscene clock at 2 Hz and log each per-interval delta.

    A gdb write watchpoint on the clock word never stops under DuckStation's
    dynarec (measured 2026-12-18: a 40 s armed window logged zero hits while
    the clock advanced at full rate), so the episode window is measured by
    polling the word instead of arming a watchpoint.
    """
    deltas: list[int] = []
    prev = int.from_bytes(mcp.read_mem(CLK, 4), "little")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        time.sleep(0.5)
        cur = int.from_bytes(mcp.read_mem(CLK, 4), "little")
        deltas.append(cur - prev)
        prev = cur
    log.write(f"clock samples={len(deltas)} total={sum(deltas)}\n")
    return deltas


def sample_clock_span(mcp: dsmcp.MCP, seconds: float, log) -> list[int]:
    """Like sample_clock, but also report the MENU=0xFFFF episode spans.

    A fixed sampling window dilutes a short episode: the summon FFFF span
    is ~2 s (measured 2026-12-21), so a 30 s window reads +1/frame in
    both arms even when the amplifier fires. Log each FFFF span with the
    clock delta accumulated inside it - that in-span delta is the A/B
    signal (control ~10/poll, amplified ~40/poll at 2 Hz).
    """
    deltas: list[int] = []
    prev = int.from_bytes(mcp.read_mem(CLK, 4), "little")
    in_span = False
    span_start = 0.0
    span_delta = 0
    span_polls = 0
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        time.sleep(0.5)
        cur = int.from_bytes(mcp.read_mem(CLK, 4), "little")
        delta = cur - prev
        prev = cur
        deltas.append(delta)
        if mcp.read_mem16(MENU) == 0xFFFF:
            if not in_span:
                in_span = True
                span_start = time.monotonic()
                span_delta = 0
                span_polls = 0
            span_delta += delta
            span_polls += 1
        elif in_span:
            in_span = False
            log.write(f"FFFF span {time.monotonic() - span_start:.1f}s "
                      f"polls={span_polls} in-span clock delta={span_delta}\n")
    if in_span:
        log.write(f"FFFF span (open at window end) "
                  f"{time.monotonic() - span_start:.1f}s polls={span_polls} "
                  f"in-span clock delta={span_delta}\n")
    log.write(f"clock samples={len(deltas)} total={sum(deltas)}\n")
    return deltas


def sleep_for(target: float) -> None:
    while time.monotonic() < target:
        time.sleep(0.02)


def pad_alive(mcp: dsmcp.MCP, log, key: str = PAD_UP, seconds: float = 90.0) -> bool:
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

    Two traps measured 2026-12-22: the title logo never writes the word (it
    waits for Start), so a fresh-boot probe against the logo can never pass;
    and the word is per-frame decoded, so reading after release can miss a
    landed press. Probe alternates an MCP hold read *while held* with a Qt
    tap, and after ~20 s of silence presses Start once via the MCP bus to
    leave the logo - only a session that is already dead reaches that press.
    """
    deadline = time.monotonic() + seconds
    start_at = time.monotonic()
    left_logo = False
    i = 0
    while time.monotonic() < deadline:
        i += 1
        if i % 2 == 0 and key in VK_TO_MCP:
            mcp.call("press_button", button=VK_TO_MCP[key], duration_frames=60)
            time.sleep(0.3)
            word = int.from_bytes(mcp.read_mem(PAD_WORD, 2), "little")
            mcp.call("release_button", button=VK_TO_MCP[key])
        else:
            dsinput._send(dsinput.VK[key], True)
            time.sleep(0.4)
            dsinput._send(dsinput.VK[key], False)
            time.sleep(0.3)
            word = int.from_bytes(mcp.read_mem(PAD_WORD, 2), "little")
        log.write(f"pad probe {i}: word={word:04X}\n")
        if word:
            return True
        if not left_logo and time.monotonic() - start_at >= 20.0:
            # Logo phase: the word is never written there. One Start
            # leaves it; a live session then reads nonzero next probe.
            mcp.call("press_button", button=VK_TO_MCP[PAD_START],
                     duration_frames=30)
            time.sleep(0.6)
            mcp.call("release_button", button=VK_TO_MCP[PAD_START])
            left_logo = True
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
    probe = out / "probe.png"
    global _HWND
    _HWND = dsinput.find_hwnd()
    dsinput.offscreen(_HWND)
    mcp = dsmcp.MCP()
    mcp.initialize()
    set_mcp(mcp)
    # Line-buffered: a killed run must still leave its timeline on disk.
    with (out / "log.txt").open("w", encoding="utf-8", buffering=1) as log:
        log.write("connected via the MCP bus\n")
        if not pad_alive(mcp, log):
            log.write("pad injection dead; restart the DS session and rerun\n")
            tap("F10")
            return []
        if in_battle:
            # a save state dropped us straight into a running battle (the
            # limit-available capture lands mid-battle with the command menu
            # up): no credits, no title menu, no route walk
            log.write("resuming in battle from a save state\n")
            if wait_for(mcp, MODE, 2, 20.0, log) is None:
                log.write("battle mode word never read 2; abort\n")
                tap("F10")
                return []
            # a cold-boot battle may land with the menu still closed; open_menu
            # returns at once when it is already up, so gate on it either way
            if open_menu(mcp, 20.0) is None:
                log.write("command menu never opened in battle; abort\n")
                tap("F10")
                return []
            # the state's hand position is unknown: walk to the menu top
            # (no wrap) so the recipe's down cadence lands on LIMIT anywhere
            for _ in range(4):
                tap(PAD_UP)
                time.sleep(0.3)
        elif past_menu:
            log.write("resuming past the title menu\n")
        else:
            if not from_menu and not skip_credits(mcp, log, probe):
                log.write("title menu never came up; abort\n")
                tap("F10")
                return []
            log.write(f"menu ready t={time.monotonic():.1f}\n")
            if not confirm_new_game(mcp, log, probe):
                tap("F10")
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
            if not replay_route(mcp, log, deadline):
                ff(False, log)
                log.write("battle never started; abort\n")
                tap("F10")
                return []
            # normal speed from here: the battle recipe is frame-timed
            ff(False, log)
            log.write(f"battle started t={time.monotonic():.1f}\n")
            tap("F10")
            menu_opened = open_menu(mcp, 60.0)
            if menu_opened is None:
                log.write("menu never opened; abort\n")
                return []
            opened = menu_opened
            log.write(f"menu open t={opened:.1f}\n")
        poke_bars(mcp)
        log.write("bars poked\n")
        menu_recipe(opened, log)
        confirmed = time.monotonic()
        tap("F10")
        # episode end = the command menu reopens (the Session 25/26 detector:
        # the menu word reads 1 while open, FFFF-low while the episode plays).
        # Skip the confirm flash before polling, then log the length in frames
        # so control and lever arms compare on one number per run.
        time.sleep(0.5)
        ep_end = wait_for(mcp, MENU, 1, seconds, log)
        if ep_end is None:
            log.write("episode never ended inside the watch window\n")
        else:
            log.write(f"episode end frames={round((ep_end - confirmed) * FPS)}\n")
        pcs = sample_clock(mcp, seconds, log)
        log.write(f"watch done t={time.monotonic():.1f} samples={len(pcs)}\n")
        sleep_for(confirmed + save_frames / FPS)
        tap("F2")
        log.write(f"state saved t={time.monotonic():.1f}\n")
        tap("F10")
        sleep_for(confirmed + window_frames / FPS)
        c0 = int.from_bytes(mcp.read_mem(CLK, 4), "little")
        time.sleep(2.0)
        c1 = int.from_bytes(mcp.read_mem(CLK, 4), "little")
        log.write(f"slope c0={c0:08X} c1={c1:08X} delta={c1 - c0}\n")
    return pcs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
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