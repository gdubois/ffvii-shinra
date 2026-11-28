r"""Audit/patch field window sizes (WSIZE operands) for a swapped font.

ff7tools' 296 "too wide" constant is a text-style warning, not the limit that clips text:
the box comes from the map's WSIZE instruction operands (`code[instr+6:instr+10]`). This
runs the same CFG window pass `trans` uses, maps every string to the window that shows it,
and with --fix grows only those operands (sections keep their length; asserted to change
at most 4 bytes per patched window).

CAVEAT found on the SAC tree (2026-11-26): the extent oracle is unusable here.
`ff7.textExtent` reserves the widest player-entered name for {NAME}/{CHOICE} (ff7tools
README ~527), so it reports 486-800 for strings whose shipping window in the same map is
209-309. Never grow a window from these numbers; audit mode output is a window/string
inventory only. Per-line width is measured with `tools/fontfit.py` instead.

usage: python3 -X utf8 tools/winfit.py <disc_tree> [--window F] [--fix OUT_DIR] [MAP ...]
"""

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ff7 as _ff7
import fontfit as F

Op = _ff7.field.Op
KEEP = [Op.MES, Op.ASK, Op.WSIZE, Op.WSIZW, Op.WREST, Op.WSPCL, Op.MPNAM]


def windows(mapdata, metrics):
    """{instr offset: (string ids, extent wh, current window wh)}"""
    ev = mapdata.getEventSection()
    strings = ev.getStrings()
    code = ev.scriptCode
    actors = set()
    for addrs in ev.actorScripts:
        actors |= set(addrs)
    graph = _ff7.field.buildCFG(code, ev.scriptBaseAddress, actors)
    _ff7.field.filterInstructions(graph, code, KEEP)
    _ff7.field.reduce(graph, actors)

    winInstr = [None] * 4
    winSpecial = [False] * 4
    windowStrings = {}
    for entry in actors:
        for path in _ff7.field.findPaths(graph, entry):
            winInstr = [None] * 4
            winSpecial = [False] * 4
            windowId = stringId = None
            for addr in path:
                for off in graph[addr].instructions:
                    op = code[off]
                    windowId = None
                    if op in (Op.WSIZE, Op.WSIZW):
                        windowId = code[off + 1] & 3
                        winInstr[windowId] = off
                    elif op == Op.WSPCL:
                        winSpecial[code[off + 1] & 3] = code[off + 2] != 0
                    elif op == Op.WREST:
                        winInstr[code[off + 1] & 3] = None
                    elif op == Op.MES:
                        windowId = code[off + 1] & 3
                        stringId = code[off + 2]
                    elif op == Op.ASK:
                        windowId = code[off + 2] & 3
                        stringId = code[off + 3]
                    if (
                        stringId is not None
                        and windowId is not None
                        and not winSpecial[windowId]
                        and winInstr[windowId] is not None
                    ):
                        windowStrings.setdefault(winInstr[windowId], set()).add(
                            stringId
                        )

    out = {}
    for instr, ids in windowStrings.items():
        ext = [0, 0]
        for sid in ids:
            if not strings[sid]:
                continue
            w, h = _ff7.textExtent(strings[sid], metrics)
            ext[0], ext[1] = max(ext[0], w), max(ext[1], h)
        out[instr] = (
            sorted(ids),
            tuple(ext),
            struct.unpack_from("<HH", code, instr + 6),
        )
    return out


def read_bytes(path: str) -> bytes:
    """Whole file as bytes."""
    with open(path, "rb") as f:
        return f.read()


def map_data(path: str):
    """Parsed ff7tools field map (sections closed with the file)."""
    with open(path, "rb") as f:
        return _ff7.field.MapData(f)


def main() -> int:
    """Scan (or patch with --fix) field window sizes so drawn text fits."""
    args = sys.argv[1:]
    fix = None
    if "--fix" in args:
        i = args.index("--fix")
        fix = args[i + 1]
        del args[i : i + 2]
    if "--window" in args:
        i = args.index("--window")
        metrics = bytearray(read_bytes(args[i + 1]))
        del args[i : i + 2]
    else:
        metrics = bytearray(read_bytes(F.METRICS_PATH))
    tree = args[0]
    maps = [m.upper() for m in args[1:]] or sorted(
        f[:-4] for f in os.listdir(os.path.join(tree, "FIELD")) if f.endswith(".DAT")
    )
    if fix:
        os.makedirs(os.path.join(fix, "FIELD"), exist_ok=True)
    nfix = nneed = 0
    for m in maps:
        path = os.path.join(tree, "FIELD", m + ".DAT")
        md = map_data(path)
        try:
            ws = windows(md, metrics)
        except (AssertionError, EOFError, struct.error, IndexError, KeyError) as e:
            print(f"{m}: skip ({e})")
            continue
        grows = {
            i: w
            for i, w in ws.items()
            if w[1][0] + 16 > w[2][0] or w[1][1] + 9 > w[2][1]
        }
        if not grows:
            continue
        nneed += 1
        ev = md.getEventSection()
        code = ev.scriptCode
        for instr, (ids, ext, cur) in grows.items():
            print(
                f"{m} win@{instr:#x} str{ids} extent {ext} window {cur} "
                f"-> ({max(cur[0], ext[0] + 16)}, {max(cur[1], ext[1] + 9)})"
            )
            if fix:
                struct.pack_into(
                    "<HH",
                    code,
                    instr + 6,
                    max(cur[0], ext[0] + 16),
                    max(cur[1], ext[1] + 9),
                )
        if fix:
            before = map_data(path).sections
            md.setEventSection(ev)
            outpath = os.path.join(fix, "FIELD", m + ".DAT")
            with open(outpath, "wb") as f:
                md.writeToFile(f)
            after = map_data(outpath).sections
            assert len(before) == len(after)
            assert [len(b) for b in before] == [len(a) for a in after]
            for b, a in zip(before, after):
                d = sum(1 for x, y in zip(b, a) if x != y)
                assert d <= 4 * len(grows), f"{m}: {d} bytes changed in a section"
            nfix += 1
    print(
        f"{len(maps)} scanned, {nneed} maps with windows flagged"
        + (f", {nfix} patched" if fix else "")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
