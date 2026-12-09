#!/usr/bin/env python3
"""Analyze a probe_skip.lua run: find the cached button word and the animation clock.

Usage: analyze_skip.py LOG PRESS [BATTLE_LO BATTLE_HI]
  D lines: "<n> <addr> <old> <new>" - full-region diffs every 4 frames around PRESS.
  S lines: per-frame state.
Prints:
  1. button-word candidates: words whose diff at the press sample isolates the
     Start bit (0x0008) and reverses on release;
  2. per-frame +1/-1 stepper words inside the battle window (animation clocks);
  3. words rising monotonically in the entity region (limit gauge candidates).
"""
import sys
from collections import defaultdict
from itertools import pairwise

path = sys.argv[1]
PRESS = int(sys.argv[2])
lo = int(sys.argv[3]) if len(sys.argv) > 3 else 23000
hi = int(sys.argv[4]) if len(sys.argv) > 4 else 25000

d = defaultdict(list)   # addr -> [(n, old, new)]
s = []
with open(path, encoding="utf-8", errors="replace") as fh:
    lines = fh.readlines()
for line in lines:
    p = line.split()
    if not p:
        continue
    if p[0] == "D":
        d[int(p[2], 16)].append((int(p[1]), int(p[3], 16), int(p[4], 16)))
    elif p[0] == "S":
        s.append((int(p[1]), p[2], p[3]))

print("== D samples per addr (window frames):", len(d), "addrs")
# 1. button candidates: diff isolates bit 0x8 at a sample in [PRESS-2, PRESS+6]
cands = []
for a, ch in d.items():
    for n, o, w in ch:
        if PRESS - 2 <= n <= PRESS + 8:
            x = o ^ w
            if x & 0x0008 and not (x & ~0x0008):
                cands.append((a, n, o, w))
for a, n, o, w in cands:
    rev = [(m, oo, ww) for m, oo, ww in d[a] if oo == w and ww == o]
    print(f"button cand {a:08x}: press sample {n} {o:08x}->{w:08x} reverses:{len(rev)}")
# also looser: x & 0x0008 and (x & 0x0007)==0 (may carry high bits)
for a, ch in d.items():
    for n, o, w in ch:
        if PRESS - 2 <= n <= PRESS + 8:
            x = o ^ w
            if x & 0x0008 and not (x & 0x0007) and x != 0x0008:
                print(f"loose cand {a:08x}: {n} {o:08x}->{w:08x} xor={x:08x}")

# 2. steppers: addr changing on >=70% of consecutive window samples with |delta| small
win = sorted({n for ch in d.values() for n, _, _ in ch})
if len(win) >= 8:
    steps = []
    for a, ch in d.items():
        ch.sort()
        hits = tot = 0
        for (n1, o1, w1), (n2, o2, w2) in pairwise(ch):
            if n2 - n1 != 4:
                continue
            tot += 1
            dl = (w2 - o2) & 0xFFFFFFFF
            if dl in (1, 2, -1 & 0xFFFFFFFF, 3, 4, 0x10, 0x100):
                hits += 1
        if tot >= 8 and hits / tot >= 0.7:
            steps.append((a, hits, tot, ch[0][1], ch[-1][2]))
    steps.sort(key=lambda t: -t[1])
    print("== stepper candidates (addr, hits/tot, first old, last new):")
    for t in steps[:25]:
        print(f"  {t[0]:08x} {t[1]}/{t[2]} {t[3]:08x} -> {t[4]:08x}")

# 3. battle-window activity per addr
act = defaultdict(int)
for a, ch in d.items():
    act[a] = sum(1 for n, _, _ in ch if lo <= n <= hi)
top = sorted(act.items(), key=lambda kv: -kv[1])[:20]
print("== most-changed addrs in battle window:")
for a, c in top:
    print(f"  {a:08x} {c}")
