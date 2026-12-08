"""QA: flow verdict over battle shots taken by the skill's emu.py driver.

Consecutive shots of a paused scene are byte-identical (the driver's PNG
encoding is deterministic); a scene where time flows differs. Prints one
line per pair: FLOW (time moved) or PAUSED (identical). Exit 1 if any pair
in --expect-paused is a flow, or any pair in --expect-flow is paused, so a
QA run can gate on the verdict. Shots are the skill emu.py driver's
f<frame>.png captures.

FF7 battles always animate character sprites, so a whole-frame verdict is
always FLOW even when the battle clock is frozen. Pass --band=X0,Y0,X1,Y1
to hash only a crop (e.g. the status window, where HP/ATB gauges live and
which is static exactly when the clock is frozen); sprites and the command
menu window fall outside the crop.

usage: python3 -X utf8 tools/qa/flow_check.py DIR [--band X0,Y0,X1,Y1] [--expect-paused N] [--expect-flow N]
  N = pair index (0-based, first consecutive pair); a range a-b is accepted.
"""
import hashlib
import sys
from itertools import pairwise
from pathlib import Path

from PIL import Image


def shots(directory: str) -> list[Path]:
    """Battle shots in directory (f<frame>.png), sorted by frame number."""
    return sorted(Path(directory).glob("f[0-9]*.png"))


def md5(path: Path, band: tuple[int, int, int, int] | None = None) -> str:
    """MD5 of the shot, or of its --band crop when band is given."""
    data = path.read_bytes()
    if band is not None:
        with Image.open(path) as im:
            data = im.crop(band).tobytes()
    return hashlib.md5(data).hexdigest()


def verdict(
    paths: list[Path], band: tuple[int, int, int, int] | None = None
) -> list[tuple[str, str, str]]:
    """Pairwise FLOW/PAUSED verdicts over consecutive shots."""
    hashes = [(p.name, md5(p, band)) for p in paths]
    return [
        (a, b, "FLOW" if ha != hb else "PAUSED")
        for (a, ha), (b, hb) in pairwise(hashes)
    ]


def _parse(spec: str) -> set[int]:
    out: set[int] = set()
    for part in spec.split(","):
        lo, _, hi = part.partition("-")
        out.update(range(int(lo), int(hi or lo) + 1))
    return out


def main() -> int:
    """CLI: verdict over DIR; exit 0 when every --expect-* pair matches."""
    directory: str | None = None
    exp_paused = exp_flow = set()
    band: tuple[int, int, int, int] | None = None
    argv = sys.argv[1:]
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            name, sep, val = a.partition("=")
            if not sep:  # space-separated value: --band X0,Y0,X1,Y1
                if i + 1 >= len(argv):
                    raise SystemExit(f"{name} needs a value")
                val = argv[i + 1]
                i += 1
            if name == "--expect-paused":
                exp_paused = _parse(val)
            elif name == "--expect-flow":
                exp_flow = _parse(val)
            elif name == "--band":
                x0, y0, x1, y1 = (int(v) for v in val.split(","))
                band = (x0, y0, x1, y1)
            else:
                raise SystemExit(f"unknown flag {name}")
        elif directory is None:
            directory = a
        i += 1
    if directory is None:
        raise SystemExit("usage: flow_check.py DIR [--band X0,Y0,X1,Y1]")
    rows = verdict(shots(directory), band)
    bad = 0
    for i, (a, b, v) in enumerate(rows):
        print(f"{i} {a} {b} {v}")
        if i in exp_paused and v != "PAUSED":
            bad = 1
        if i in exp_flow and v != "FLOW":
            bad = 1
    return bad


if __name__ == "__main__":
    raise SystemExit(main())