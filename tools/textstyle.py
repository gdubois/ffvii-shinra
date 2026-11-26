r"""Compare text styling between two `ff7tools/untrans` dump trees (SAC vs R06g).

Answers "does this build have speaker colors / icons?" by counting color control codes,
other control codes, and icon/special glyphs per section, plus the maps that differ most.

usage: python3 -X utf8 tools/textstyle.py <tree_A> <tree_B> [subdir ...]
"""

import collections
import glob
import os
import re
import sys

CODE = re.compile(r"\{([A-Z][A-Z0-9_ ]*)\}")
COLORS = {
    "WHITE",
    "BLACK",
    "RED",
    "BLUE",
    "GREEN",
    "YELLOW",
    "CYAN",
    "PURPLE",
    "GRAY",
    "RAINBOW",
}
MARKER = "▶"  # untrans's own per-string header marker, not text


def audit(root: str, subs: list[str]) -> tuple:
    """Count color codes, out-of-range glyphs, and per-directory color totals."""
    col: collections.Counter[str] = collections.Counter()
    glyph: collections.Counter[str] = collections.Counter()
    per_dir: collections.Counter[str] = collections.Counter()
    per_map: dict[str, int] = {}
    for sub in subs:
        for path in glob.glob(os.path.join(root, sub, "*.txt")):
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            c = sum(1 for m in CODE.findall(text) if m in COLORS)
            col.update(m for m in CODE.findall(text) if m in COLORS)
            glyph.update(ch for ch in text if ord(ch) > 127 and ch != MARKER)
            per_dir[sub] += c
            per_map[os.path.basename(path)] = per_map.get(os.path.basename(path), 0) + c
    return col, glyph, per_dir, per_map


def main() -> int:
    """CLI entry: compare color and glyph usage between two dump trees."""
    a, b, *subs = sys.argv[1:]
    subs = subs or sorted(
        os.path.basename(p) for p in glob.glob(os.path.join(a, "*")) if os.path.isdir(p)
    )
    ca, ga, da, ma = audit(a, subs)
    cb, gb, db, mb = audit(b, subs)
    print(f"{'section':10}{'A colors':>10}{'B colors':>10}")
    for s in sorted(set(da) | set(db)):
        print(f"{s:10}{da.get(s, 0):10}{db.get(s, 0):10}")
    print(f"\n{'code':12}{'A':>7}{'B':>7}")
    for k in sorted(set(ca) | set(cb)):
        print(f"{k:12}{ca[k]:7}{cb[k]:7}")
    print(f"\n{'glyph':8}{'A':>7}{'B':>7}")
    for ch in sorted(set(ga) | set(gb), key=lambda c: -(ga[c] + gb[c])):
        print(f"U+{ord(ch):04X}{ga[ch]:7}{gb[ch]:7}")
    maps = sorted(set(ma) | set(mb), key=lambda m: -abs(ma.get(m, 0) - mb.get(m, 0)))[
        :12
    ]
    print("\ntop color-delta maps:")
    for m in maps:
        print(f"  {m:16}{ma.get(m, 0):6}{mb.get(m, 0):6}")
    return 0


main()
