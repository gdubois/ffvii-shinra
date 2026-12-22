"""probe_summon_retry.py - retry the cold summon probe until a random
encounter (not the scripted Rear Machine Gun boss) fires a cast.

The No.5 Reactor walk hits the boss on most runs and the menu builder
greys Sum in that battle for every actor, so a single probe attempt
usually ends "Sum greyed for every actor". Random encounters have Sum
enabled. This driver re-runs probe_summon_cold (fresh DuckStation each
time) until one returns 0 (cast sampled) or the attempt budget runs out.

Run under tools/qa/with_card.py so the summon card is installed:

    python tools/qa/with_card.py saves/summon.mcr -- \
        python -X utf8 tools/qa/probe_summon_retry.py --out work/qa_summon_ab_ctrl
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

MAX_ATTEMPTS = 5


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ffwd", action="store_true", help="hold L2 through the cast")
    ap.add_argument("--walk", choices=("reactor", "overworld"), default="reactor")
    ap.add_argument("--out", type=Path, default=Path("work/qa_summon_ab"))
    ap.add_argument("--attempts", type=int, default=MAX_ATTEMPTS)
    a = ap.parse_args()
    for attempt in range(a.attempts):
        out = a.out / f"attempt_{attempt}"
        out.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-X", "utf8",
               str(Path(__file__).with_name("probe_summon_cold.py")),
               "--out", str(out), "--walk", a.walk]
        if a.ffwd:
            cmd.append("--ffwd")
        rc = subprocess.call(cmd)
        print(f"attempt {attempt}: exit={rc} (out={out})", flush=True)
        if rc == 0:
            return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
