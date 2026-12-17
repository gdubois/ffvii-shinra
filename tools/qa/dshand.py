"""dshand.py - read the FF7 title-menu hand row from a DuckStation screenshot.

Both menu rows ("New Game", "Continue") always draw their text; the hand glyph
adds bright pixels to the LEFT of the selected row's text. So the selected row
is the one whose bright-pixel extent starts further left. Bands are found from
a horizontal bright-pixel profile, so no hard-coded menu coordinates.

Usage: python tools/qa/dshand.py <png-or-dir> [...]
"""
import sys
from pathlib import Path

from PIL import Image

X_TEXT = (520, 820)     # menu text zone
X_ALL = (360, 820)      # text + glyph zone
THRESH = 170
MIN_ROW_PX = 20


def _rows(img):
    """Y bands (y0, y1) with enough bright text pixels."""
    px = img.convert("L").load()
    w, h = img.size
    hits = []
    for y in range(int(h * 0.3), int(h * 0.6)):
        n = sum(1 for x in range(X_TEXT[0], min(X_TEXT[1], w)) if px[x, y] > THRESH)
        hits.append((y, n))
    bands, cur = [], None
    for y, n in hits:
        if n > MIN_ROW_PX:
            cur = [y, y] if cur is None else [cur[0], y]
        elif cur is not None:
            bands.append(tuple(cur))
            cur = None
    if cur is not None:
        bands.append(tuple(cur))
    return bands


def hand_row(img):
    px = img.convert("L").load()
    bands = _rows(img)
    if len(bands) < 2:
        return f"bands={len(bands)}", []
    out = []
    for y0, y1 in bands[:2]:
        xmin = min((x for x in range(X_ALL[0], X_ALL[1])
                    for y in range(y0, y1 + 1) if px[x, y] > THRESH), default=9999)
        out.append((y0, y1, xmin))
    order = sorted(out, key=lambda b: b[2])
    row = "newgame" if order[0][0] < order[1][0] else "continue"
    return row, out


def main(argv):
    paths = []
    for a in argv[1:]:
        p = Path(a)
        if p.is_dir():
            paths.extend(sorted(p.glob("*.png")))
        else:
            paths.append(p)
    for p in paths:
        row, info = hand_row(Image.open(p))
        print(f"{p.name}: {row} {info}")


if __name__ == "__main__":
    main(sys.argv)