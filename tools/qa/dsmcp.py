"""dsmcp.py - DuckStation MCP transport and the cold boot-to-battle driver.

The QA fork ships an MCP server (Streamable HTTP, 127.0.0.1:2346); this module
is the QA-side client plus the sequence proven live on 2026-12-18: reset ->
START-spam the credits -> Circle-confirm New Game -> accelerated intro -> the
opening-battle route cycled until the battle word flips (~2 min wall, mostly
credits and movie at speed-up).

Measured on the 0.1-12000 fork: the title menu confirms with CIRCLE, not
Cross - Cross decodes into the game's pad word (dsepisode.PAD_WORD bit 0x40
set during a hold) yet the menu ignores it, matching dsepisode's old-harness
recipe. The route is movie-safe only when cycled (dsepisode.replay_route's
finding): its early taps land inside the opening movie, where the game
ignores input.
"""
from __future__ import annotations

import json
import logging
import time
import urllib.request
from pathlib import Path

import dsepisode
import dsscreen

log = logging.getLogger(__name__)

DEFAULT_URL = "http://127.0.0.1:2346/mcp"
BATTLE_WORD = 0x80095DD4  # scene state word: 0002 once a battle runs (probed live)
# Button names are case-sensitive on the MCP server: "Up" is silently ignored
# while "up" lands (measured 2026-12-20: a field-mode hold moved the party
# only with the lowercase name).
BUTTONS = {"circle": "circle", "up": "up", "down": "down", "start": "start",
           "left": "left", "right": "right", "select": "select"}
CREDIT_SKIP_S = 150.0
CONFIRM_S = 20.0
INTRO_SPEEDUP = 6
INTRO_WAIT_S = 35.0
ROUTE_DEADLINE_S = 240.0
SETTLE_S = 0.2


class MCPError(RuntimeError):
    pass


class MCP:
    """Minimal Streamable-HTTP client: initialize once, then tools/call."""

    def __init__(self, url: str = DEFAULT_URL) -> None:
        self.url = url
        self.sid: str | None = None
        self._id = 0

    def _post(self, payload: dict) -> str:
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if self.sid:
            headers["MCP-Session-Id"] = self.sid
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(),
                                     headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            sid = resp.headers.get("MCP-Session-Id")
            if sid:
                self.sid = sid
            return resp.read().decode("utf-8")

    def initialize(self) -> None:
        self._post({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                    "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                               "clientInfo": {"name": "ff7-shinra-qa", "version": "0"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, name: str, **args: object) -> dict:
        self._id += 1
        body = self._post({"jsonrpc": "2.0", "id": self._id, "method": "tools/call",
                           "params": {"name": name, "arguments": args}})
        obj = json.loads(body)
        if "error" in obj:
            raise MCPError(f"{name}: {obj['error']}")
        text = obj["result"]["content"][0]["text"]
        try:
            return json.loads(text)
        except ValueError as exc:
            raise MCPError(f"{name}: non-JSON reply {text[:80]!r}") from exc

    def press(self, button: str, frames: int = 6) -> None:
        # press_button starts a hold; releasing before the duration elapses
        # truncates it to ~1 frame and the game drops the tap (measured
        # 2026-12-19: 6-frame taps void with an immediate release, land with
        # the release held back). Wait the hold out, then release so the pad
        # never latches either.
        self.call("press_button", button=button, duration_frames=frames)
        time.sleep(frames / 60.0 + 0.05)
        self.call("release_button", button=button)

    def read_mem(self, addr: int, size: int) -> bytes:
        data = self.call("read_memory", address=f"0x{addr:08X}", size=size)["data"]
        return bytes.fromhex(data)

    def read_mem16(self, addr: int) -> int:
        return int.from_bytes(self.read_mem(addr, 2), "little")

    def write_mem(self, addr: int, data: bytes) -> None:
        self.call("write_memory", address=f"0x{addr:08X}", data=data.hex())

    def close(self) -> None:
        """The HTTP bus is stateless; present for caller symmetry."""

    def shot(self, path: Path) -> Path:
        # the MCP server rejects relative screenshot paths
        try:
            self.call("take_screenshot", path=str(path.resolve()))
        except OSError:
            # a hung request still wrote the PNG (measured 2026-12-20);
            # one retry recovers instead of killing the run
            self.call("take_screenshot", path=str(path.resolve()))
        return path

    def set_speed(self, speed: float) -> None:
        self.call("set_speed", speed=speed)

    def reset(self) -> None:
        self.call("reset")


def frames_for(ms: int) -> int:
    """Route hold millis -> press duration in frames (<=80 ms means frames)."""
    return max(1, ms if ms <= 80 else round(ms * 60 / 1000))


def skip_credits(mcp: MCP, shots: Path, deadline: float = CREDIT_SKIP_S) -> str | None:
    """START every ~2 s until the title menu is on screen.

    Hand glyph alone false-positives on the boot logo (white glyphs in the
    hand bands), so the menu's sword blade must also be on screen.
    """
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        mcp.press(BUTTONS["start"])
        time.sleep(2.0)
        shot = mcp.shot(shots / "credits.png")
        hand = dsscreen.hand(shot)
        if hand and dsscreen.menu_sword(shot):
            log.info("menu up, hand on %s", hand)
            return hand
    return None


def confirm_new_game(mcp: MCP, shots: Path) -> bool:
    """Circle-confirm New Game.

    Self-correcting: the title menu ignores input while fading in, so the
    first taps can land on nothing; each iteration re-reads the hand and
    re-presses Up while it rests on Continue. A stray Continue confirm
    lands on the save-select screen; Start backs out of it.
    """
    end = time.monotonic() + CONFIRM_S
    while time.monotonic() < end:
        shot = mcp.shot(shots / "confirm.png")
        if dsscreen.scene(shot) == "slot":
            mcp.press(BUTTONS["start"])  # save-select screen: back to the menu
            time.sleep(0.5)
            continue
        if dsscreen.hand(shot) == "continue":
            mcp.press(BUTTONS["up"])
            time.sleep(0.5)
            continue
        mcp.press(BUTTONS["circle"])
        time.sleep(1.5)
        shot = mcp.shot(shots / "confirm.png")
        if dsscreen.hand(shot) is None and dsscreen.scene(shot) != "slot":
            return True
    return False


def route_to_battle(mcp: MCP, deadline: float = ROUTE_DEADLINE_S) -> bool:
    """Cycle the opening-battle route until the battle word reads 2."""
    end = time.monotonic() + deadline
    cycle = 0
    while time.monotonic() < end:
        cycle += 1
        if mcp.read_mem16(BATTLE_WORD) == 2:
            log.info("battle word after %d route cycles", cycle)
            return True
        for ms, key in dsepisode.route_steps():
            if ms > 0:
                time.sleep(ms / 1000.0)
            if key != "-":
                mcp.press(BUTTONS[key], frames_for(ms))
                time.sleep(SETTLE_S)
            if mcp.read_mem16(BATTLE_WORD) == 2:
                log.info("battle word mid-cycle %d", cycle)
                return True
    return False


def boot_to_battle(mcp: MCP, shots: Path) -> dict[str, float]:
    """Full cold sequence; timings in seconds, 0.0 where a gate never passed."""
    t0 = time.monotonic()
    mcp.reset()
    time.sleep(6.0)
    mcp.set_speed(4.0)
    menu = skip_credits(mcp, shots)
    t_menu = time.monotonic() - t0
    if menu is None:
        return {"menu": 0.0, "total": time.monotonic() - t0}
    ok = confirm_new_game(mcp, shots)
    t_confirm = time.monotonic() - t0
    if not ok:
        return {"menu": t_menu, "confirm": 0.0, "total": t_confirm}
    mcp.set_speed(float(INTRO_SPEEDUP))
    time.sleep(INTRO_WAIT_S)
    mcp.set_speed(1.0)
    battle = route_to_battle(mcp)
    return {"menu": t_menu, "confirm": t_confirm, "battle": 1.0 if battle else 0.0,
            "total": time.monotonic() - t0}


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--shots", default="work/qa_mcp", type=Path)
    opts = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    opts.shots = opts.shots.resolve()  # the server rejects relative paths
    opts.shots.mkdir(parents=True, exist_ok=True)
    mcp = MCP(opts.url)
    mcp.initialize()
    result = boot_to_battle(mcp, opts.shots)
    log.info("timings %s", result)
    return 0 if result.get("battle") else 1


if __name__ == "__main__":
    raise SystemExit(main())