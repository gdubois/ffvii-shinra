r"""Length-preserving re-wrap of over-wide field strings, spliced into FIELD/*.DAT.

`ff7tools trans` rewrites whole field maps, so the fit is done in place: words move across
the string's EXISTING line breaks, keeping the word multiset, line count and encoded byte
length - string offsets and script bytes do not move.

RESULT on the SAC tree (2026-11-26): 0/16 candidate lines applied, and none were needed -
15 of the 16 already exceed 296 px under SAC's own font (SAC ships them), the font swap
moves only bugin2 hdr 22 from 292 to 299 px. Why the splice cannot work there: encoded
lengths shift when spaces/indent are normalized (141 -> 142), and `ff7.encodeFieldText`
does not reproduce SAC's stored bytes for every map (absent in EALIN_2, TIN_1). Kept as
the starting point if a future build really needs a byte-surgical field edit; per-map
verification of the encoded bytes is mandatory first.

usage: python3 -X utf8 tools/fit_patch.py <dump_tree> <disc_tree> <out_dir> [--window F]
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ff7 as _ff7
import fontfit as F

MACRO = re.compile(r"\{[A-Z][A-Z0-9 ]+\}")


def toks(line: str) -> list[str]:
    """Words of a line, macro interiors protected from the split."""
    return MACRO.sub(lambda m: m.group(0).replace(" ", "\x00"), line.strip()).split()


def reflow(body: list[str]) -> list[str] | None:
    """Same words, same line count, greedy fill; None if still too wide."""
    if len(body) < 2:
        return None
    ind = [l[: len(l) - len(l.lstrip(" \t"))] for l in body]
    if any("\t" in l[len(i) :] or "{CHOICE" in l for l, i in zip(body, ind)):
        return None
    words = [w for l in body for w in toks(l)]
    out: list[str] = []
    i = 0
    for n in range(len(body)):
        room = len(body) - n - 1
        cur: list[str] = []
        while i < len(words) - room:
            cand = cur + [words[i]]
            if (
                cur
                and F.px_w(ind[n] + " ".join(cand).replace("\x00", " ")) > F.WIDTH_LIMIT
            ):
                break
            cur, i = cand, i + 1
        if not cur and n < len(body) - 1:
            cur = [words[i]]
            i += 1
        if cur and F.px_w(ind[n] + " ".join(cur).replace("\x00", " ")) > F.WIDTH_LIMIT:
            return None
        out.append((ind[n] + " ".join(cur).replace("\x00", " ")).rstrip())
    return out if i == len(words) else None


def main() -> int:
    args = sys.argv[1:]
    if "--window" in args:
        i = args.index("--window")
        F.METRICS_PATH = args[i + 1]
        del args[i : i + 2]
    dump, tree, outdir = args
    os.makedirs(outdir, exist_ok=True)
    fixed = skipped = 0
    lines = ["map\thdr\taction\tdetail\n"]

    for fn in sorted(os.listdir(os.path.join(dump, "field"))):
        if not fn.endswith(".txt"):
            continue
        mapname = fn[:-4].upper()
        datpath = os.path.join(tree, "FIELD", mapname + ".DAT")
        if not os.path.exists(datpath):
            continue
        with open(datpath, "rb") as f:
            dat = f.read()
        orig = dat
        for hdr, body in F.read_dump(os.path.join(dump, "field", fn)):
            if not body or max(F.px_w(l) for l in body) <= F.WIDTH_LIMIT:
                continue
            new = reflow(body)
            if not new:
                skipped += 1
                lines.append(
                    f"{mapname}\t{hdr}\tskip\t"
                    f"{max(F.px_w(l) for l in body)}px, {len(body)} line(s)\n"
                )
                continue
            ob = _ff7.encodeFieldText("\n".join(body))
            nb = _ff7.encodeFieldText("\n".join(new))
            if len(ob) != len(nb):
                skipped += 1
                lines.append(f"{mapname}\t{hdr}\tskip\tlen {len(ob)}->{len(nb)}\n")
                continue
            n = dat.count(ob)
            if n == 0:
                skipped += 1
                lines.append(
                    f"{mapname}\t{hdr}\tskip\tencoded string not in {mapname}.DAT\n"
                )
                continue
            dat = dat.replace(ob, nb)
            fixed += 1
            lines.append(
                f"{mapname}\t{hdr}\tfix\t{n} occurrence(s), "
                f"{max(F.px_w(l) for l in body)}px -> {max(F.px_w(l) for l in new)}px\n"
            )
        if dat != orig:
            assert len(dat) == len(orig), f"{mapname}.DAT length changed"
            with open(os.path.join(outdir, mapname + ".DAT"), "wb") as f:
                f.write(dat)
    with open(
        os.path.join("work", "fit_patch_report.tsv"), "w", encoding="utf-8"
    ) as rpt:
        rpt.writelines(lines)
    print(
        f"strings re-wrapped: {fixed}, left alone: {skipped}, "
        f"maps written: {len(os.listdir(outdir))} (same byte length)"
    )
    return 0


main()
