"""dslaunch.py - launch DuckStation from code and block until it is reachable.

Fills the gap documented in psxkit/docs/duckstation-qa.md ("the drivers assume
DuckStation is already running with the disc loaded; nothing here launches the
emulator"): spawn the project-local DuckStation-Qt build with a disc or a save
state, block until the GDB port is LISTENED by the process we spawned (a
readiness marker, not a fixed sleep, and not satisfiable by a stale
instance), then hand the process back. Input injection
(dsinput) and state detection (dsgdb/dsscreen) attach afterwards.

A save state is the fast entry: ``-statefile`` restores the capture point in
seconds, skipping the ~15-minute opening-movie crawl of a cold boot. The
controllable fast path is a parked GUI plus a state.

    python3 -X utf8 tools/qa/dslaunch.py --statefile "save_states/limit available.sav"
    python3 -X utf8 tools/qa/dslaunch.py --disc "archeology_ctb_chicago_color_r07/[Disc 1].cue"
"""
from __future__ import annotations

import argparse
import atexit
import configparser
import json
import logging
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
# The QA fork (MCP server) is the canonical install. tools/duckstation/ holds
# the official build, whose auto-updater overwrites it in place (2026-12-19);
# never boot that one for QA.
DS_EXE = REPO_ROOT / "tools" / "duckstation-mcp" / "duckstation-qt-x64-ReleaseLTCG.exe"
# Portable mode (portable.txt next to the exe): DuckStation reads settings.ini
# from its own directory, never ~/Documents/DuckStation/. The harness must
# validate the live file - editing the Documents copy had no effect
# (2026-12-22: with_card swapped a card DS never read).
SETTINGS_INI = DS_EXE.parent / "settings.ini"
DEFAULT_GDB_PORT = 2345
POLL_SECONDS = 0.25

# (section, key, expected value) gates that must hold for QA to work; the
# full setup list is in psxkit/docs/duckstation-qa.md.
SETTINGS_GATES = (
    ("Main", "PauseOnFocusLoss", "false"),
    ("InputSources", "RawInput", "false"),
    ("Debug", "EnableGDBServer", "true"),
)


@dataclass
class LaunchOptions:
    """What to boot and how long to wait for it.

    Attributes:
        disc: Disc image path (.cue/.bin/.exe) to boot, or None.
        statefile: Save state to restore at launch, or None.
        gdb_port: Port to wait on; must match settings GDBServerPort.
        timeout: Seconds to wait for the GDB server before giving up.
    """

    disc: Path | None = None
    statefile: Path | None = None
    gdb_port: int = DEFAULT_GDB_PORT
    timeout: float = 60.0


def check_settings(path: Path = SETTINGS_INI) -> list[str]:
    """Return the settings.ini gates that would break QA; empty means all pass.

    Args:
        path: DuckStation's settings.ini.

    Returns:
        One message per failed or missing gate.

    Raises:
        FileNotFoundError: If settings.ini does not exist.
    """
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    with path.open(encoding="utf-8") as handle:
        parser.read_file(handle)
    problems: list[str] = []
    for section, key, expected in SETTINGS_GATES:
        if parser.has_section(section):
            actual = parser.get(section, key, fallback="<missing>").strip().lower()
        else:
            actual = "<missing>"
        if actual != expected:
            problems.append(f"[{section}] {key} = {actual}, expected {expected}")
    return problems


def port_owner(port: int) -> int | None:
    """PID listening on a TCP port, or None if nobody listens yet.

    A bare port check is not enough: a stale instance holds the port and a
    fresh launch then talks to the wrong emulator (2026-12-19 smoke drove a
    days-old process). The LISTENING row in ``netstat -ano`` names the owner.

    Args:
        port: The port to look up.

    Returns:
        The owning PID, or None while no listener exists.
    """
    out = subprocess.run(
        ["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, check=False
    ).stdout
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[1].endswith(f":{port}") and parts[3] == "LISTENING":
            return int(parts[4])
    return None


def build_argv(opts: LaunchOptions) -> list[str]:
    """Assemble the DuckStation command line from *opts*.

    Flags come first, then ``--`` and the boot filename, matching DuckStation's
    ``[parameters] [--] [boot filename]`` usage; the ``--`` keeps a disc path
    with spaces or a leading dash from being parsed as a flag.

    Args:
        opts: The boot options.

    Returns:
        The argument list for subprocess.Popen.

    Raises:
        ValueError: If neither a disc nor a statefile is given.
    """
    if opts.disc is None and opts.statefile is None:
        raise ValueError("give --disc or --statefile")
    argv = [str(DS_EXE)]
    if opts.statefile is not None:
        argv += ["-statefile", str(opts.statefile)]
    if opts.disc is not None:
        argv += ["--", str(opts.disc)]
    return argv


# PIDs of DuckStation instances this harness launched, recorded so
# kill_stale() can reap only its own zombies. KILLING BY IMAGE NAME is
# forbidden: it also kills the user's own playtest instance (2026-12-21).
_PID_FILE = REPO_ROOT / "work" / "qa" / "ds_pids.json"


def _record_pid(pid: int) -> None:
    """Append a QA-launched DuckStation PID to the reap list."""
    try:
        pids = json.loads(_PID_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pids = []
    if pid not in pids:
        pids.append(pid)
    _PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    _PID_FILE.write_text(json.dumps(pids), encoding="utf-8")


def _pid_is_ds(pid: int) -> bool:
    """True if pid is currently a DuckStation process (guards PID reuse)."""
    out = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
        capture_output=True, text=True, check=False,
    ).stdout
    return DS_EXE.name.lower() in out.lower()


def kill_stale() -> None:
    """Kill leftover fork-DS instances QA launched before spawning a new one.

    Two fork-DS processes make pad focus, screenshots and MCP reads target
    different instances: measured 2026-12-20, zombies accumulated across
    runs and every tap/read/shots landed on a different instance than the
    one under test, producing phantom "stalls". Only PIDs recorded by
    _record_pid() are killed; an unrecorded instance (the user's own) is
    left alone and launch() refuses via the GDB-port owner check instead.
    """
    try:
        pids = json.loads(_PID_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pids = []
    for pid in pids:
        if _pid_is_ds(pid):
            subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                           capture_output=True, check=False)
    try:
        _PID_FILE.unlink()
    except OSError:
        pass


def launch(opts: LaunchOptions) -> subprocess.Popen[bytes]:
    """Spawn DuckStation and block until its GDB server is reachable.

    Args:
        opts: What to boot and how long to wait.

    Returns:
        The running DuckStation process; the caller owns it.

    Raises:
        FileNotFoundError: If the executable or settings.ini is missing.
        ValueError: If the settings gates fail or the options are invalid.
        TimeoutError: If the process exits or the GDB server does not accept a
            connection within opts.timeout.
    """
    if not DS_EXE.exists():
        raise FileNotFoundError(f"DuckStation binary not found: {DS_EXE}")
    problems = check_settings()
    if problems:
        raise ValueError("settings.ini gates fail:\n  " + "\n  ".join(problems))
    kill_stale()
    # Refuse before spawning if a foreign instance (the user's own
    # playtest, same settings.ini/GDB port) already holds the port:
    # never disturb it, never spawn a second instance behind it.
    owner = port_owner(opts.gdb_port)
    if owner is not None:
        raise TimeoutError(
            f"port {opts.gdb_port} is held by pid {owner}: a DuckStation "
            "instance is already running - close it before launching QA"
        )
    proc = subprocess.Popen(build_argv(opts))
    _record_pid(proc.pid)
    # Probes used to orphan DS on exit (zombies holding the port). Reap
    # our own instance at process exit; foreign instances are untouched.
    atexit.register(proc.terminate)
    deadline = time.monotonic() + opts.timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise TimeoutError(
                f"DuckStation exited early (code {proc.returncode})"
            )
        owner = port_owner(opts.gdb_port)
        if owner == proc.pid:
            park_window()
            return proc
        if owner is not None:
            proc.terminate()
            raise TimeoutError(
                f"port {opts.gdb_port} is held by pid {owner}, not by our "
                f"launch {proc.pid}: stop the stale instance first"
            )
        time.sleep(POLL_SECONDS)
    proc.terminate()
    raise TimeoutError(
        f"GDB server did not come up on port {opts.gdb_port} "
        f"within {opts.timeout:.0f}s"
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: launch DuckStation, report readiness, leave it running.

    Args:
        argv: Command-line arguments (defaults to sys.argv).

    Returns:
        0 when the GDB server is reachable, 1 on a launch failure.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--disc", type=Path, help="disc image to boot (.cue/.bin/.exe)")
    parser.add_argument("--statefile", type=Path, help="save state to restore at launch")
    parser.add_argument("--gdb-port", type=int, default=DEFAULT_GDB_PORT)
    parser.add_argument(
        "--timeout", type=float, default=60.0, help="seconds to wait for GDB (default 60)"
    )
    args = parser.parse_args(argv)
    opts = LaunchOptions(
        disc=args.disc,
        statefile=args.statefile,
        gdb_port=args.gdb_port,
        timeout=args.timeout,
    )
    try:
        proc = launch(opts)
    except (FileNotFoundError, ValueError, TimeoutError) as exc:
        log.error("%s", exc)
        return 1
    print(f"dslaunch: ready pid={proc.pid} port={opts.gdb_port}")
    park_window()
    return 0


def park_window() -> bool:
    """Park the GUI window off-screen right after readiness.

    The user rules (2026-12-19) that DS must never sit on top of their windows.
    Minimizing is NOT an option: a minimized window takes Qt hotkeys but not
    pad keys (verified 2026-12-17, dsinput.offscreen). The window flashes for
    ~1 s between GUI creation and GDB readiness; the MCP and GDB paths never
    need it on-screen. Returns whether the park landed.
    """
    import dsinput
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        hwnd = dsinput.find_hwnd()
        if hwnd and dsinput.offscreen(hwnd, activate=False):
            return True
        time.sleep(0.25)
    log.warning("window never parked off-screen; it may sit on the desktop")
    return False


if __name__ == "__main__":
    raise SystemExit(main())