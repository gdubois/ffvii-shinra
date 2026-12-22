"""with_card.py - run a probe with DuckStation's per-game card swapped.

DuckStation runs in portable mode (portable.txt next to the exe) with
Card1Type = PerGameTitle, so the live card is
``tools/duckstation-mcp/memcards/Final Fantasy VII (USA)_1.mcd`` - never
``~/Documents/DuckStation/settings.ini``'s Card1Path, which this wrapper
wrongly edited until 2026-12-22 (every "swapped" run silently loaded the
stale reactor save). This wrapper kills stale harness instances, backs up
the per-game card, installs the target .mcr in its place, runs the probe,
then restores the backup once DuckStation has exited (it rewrites the card
on exit, so restoring earlier would be overwritten).

python tools/qa/with_card.py saves/summon.mcr -- \
python -X utf8 tools/qa/probe_summon_cold.py --out work/qa_summonmcr_ctrl
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import dslaunch

ROOT = Path(__file__).resolve().parents[2]
CARD = dslaunch.DS_EXE.parent / "memcards" / "Final Fantasy VII (USA)_1.mcd"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--" not in argv or len(argv) < 2:
        print(__doc__)
        return 2
    sep = argv.index("--")
    mcr = (ROOT / argv[0]).resolve()
    cmd = argv[sep + 1:]
    dslaunch.kill_stale()
    backup = CARD.read_bytes()
    try:
        CARD.write_bytes(mcr.read_bytes())
        print(f"per-game card -> {mcr}")
        return subprocess.call(cmd)
    finally:
        # The probe's atexit terminates DuckStation, but the process may
        # still be writing the card; wait for its GDB port to close.
        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline and dslaunch.port_owner(
            dslaunch.DEFAULT_GDB_PORT
        ) is not None:
            time.sleep(0.25)
        CARD.write_bytes(backup)
        print("per-game card restored")


if __name__ == "__main__":
    raise SystemExit(main())
