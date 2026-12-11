"""Classify a ffwd QA log against its route: acc rate per frame, per button window.

Usage: python3 -X utf8 tools/qa/analyze_ffwd.py <route.txt> <log.txt>
Prints one line per 60-frame sample pair with the route button held during the
interval and the measured acc advance per frame, then a per-button summary.
Pump proof: l1+r1 intervals over live ticks show ~9x the "-" intervals' rate.
"""
import itertools
import re
import sys
from collections import defaultdict


def parse_route(path):
    steps = []
    with open(path, encoding="utf8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            dur, btn = line.split()
            steps.append((int(dur), btn))
    out = []
    t = 0
    for dur, btn in steps:
        out.append((t, t + dur, btn))
        t += dur
    return out


def button_at(steps, frame):
    for a, b, btn in steps:
        if a <= frame < b:
            return btn
    return "end"


def main():
    route = parse_route(sys.argv[1])
    samples = []
    with open(sys.argv[2], encoding="utf8", errors="replace") as fh:
        for line in fh:
            m = re.match(
                r"F (\d+) acc=([0-9A-F]{8}) padR=([0-9A-F]{4}) padL=([0-9A-F]{4}) held=([0-9A-F]{8}) actor=([0-9A-F]{4})",
                line.strip(),
            )
            if m:
                samples.append(tuple(int(g, 16 if i else 10) for i, g in enumerate(m.groups())))
    rates = defaultdict(list)
    for prev, cur in itertools.pairwise(samples):
        f0, a0, _r0, _l0, _h0, _x0 = prev
        f1, a1, _r1, _l1, _h1, _x1 = cur
        d = (a1 - a0) & 0xFFFFFFFF
        if d & 0x80000000:
            d -= 0x100000000
        df = f1 - f0
        btn = button_at(route, (f0 + f1) // 2)
        rate = d / df if df else 0
        rates[btn].append(rate)
        print(f"F{f0:>6}->{f1:<6} dacc={d:>9} rate={rate:>8.1f} {btn:<6} held={_h0:08X}")
    print("--- summary (rate per frame, live intervals only) ---")
    for btn, rs in sorted(rates.items()):
        live = [r for r in rs if abs(r) > 1]
        print(f"{btn:<6} n={len(rs):>3} live={len(live):>3} "
              f"mean_live={sum(live)/len(live) if live else 0:>8.1f} max={max(rs):>8.1f}")


if __name__ == "__main__":
    main()