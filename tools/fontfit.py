r"""Field-text width audit / repair against the font metrics actually on the disc.

Same oracle as ffvii's tools/bake_text.py (WIDTH_LIMIT, px_fit, read/write_dump copied
from it) without the R07 conversion baggage: the engine's `trans` refuses field strings
rendering wider than WIDTH_LIMIT pixels, and the pixel width comes from the WINDOW.BIN
metrics member - so swapping in the R06g Chicago font can put existing SAC lines over the
line. Compare two metrics sets to see which lines the font swap caused.

audit: python3 -X utf8 tools/fontfit.py <dump_tree> [--window data/WINDOW.BIN]
fix:   python3 -X utf8 tools/fontfit.py --fit <dump_tree> [--window F]   (rewrites tree)
diff:  ... [--baseline OTHER_DUMP_TREE]  (only rows wide in this tree, not the baseline)
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ff7tools"))
import ff7 as _ff7
from ff7 import kernel as _kernel

WIDTH_LIMIT = 296  # trans prints "too wide" for field strings wider than this
HDR = re.compile(r"^▶ (\d+) \(.*\)$", re.MULTILINE)
_metrics = None


def metrics() -> bytearray:
    """Load glyph-width metrics from data/WINDOW.BIN (cached in _metrics)."""
    global _metrics
    if _metrics is None:
        with open(METRICS_PATH, "rb") as f:
            _metrics = bytearray(_kernel.Archive(f).getFile(1, 0).getData())
    return _metrics


def px_w(s: str) -> int:
    """Rendered pixel width of a field line (incl. trailing newline)."""
    return _ff7.textExtent(s + "\n", metrics())[0]


# Kernel text has no line breaks of its own: the engine wraps it at the drawing box, so fit
# has to be computed. Color codes cost no glyphs; a variable token prints a runtime value, so
# its width is charged from `worst` - an upper bound the caller measures off the disc.
VARS = re.compile(
    r"\{(ITEM|CHAR|NUM|TARGET|ID|ATTACK|ELEMENT) [0-9a-fA-F]{2} [0-9a-fA-F]{2}\}"
)
COLOR = re.compile(r"\{COLOR [0-9a-fA-F]{2}\}")


def _kernel_px(word: str) -> int:
    """Pixel width of a printable kernel word under the disc's own glyph metrics."""
    return sum(
        _ff7.ff7text.charWidth(b, False, metrics())
        for b in _ff7.encodeKernelText(word)
        if b != 0xFF
    )


def space_px() -> int:
    """Width the text engine charges for the space between two words."""
    return _kernel_px(" ")


def kernel_tokens(s: str, worst: dict[str, int] | None = None) -> list[tuple[str, int]]:
    """The `(word, px)` tokens of a kernel string, for a wrap/box calculation.

    A variable token becomes one unbreakable token charged the upper bound in `worst`. That
    is the pessimistic reading: the game can break a rendered name at its own spaces, so this
    can over-estimate the lines a string needs, never under-estimate them.
    """
    out: list[tuple[str, int]] = []
    for i, part in enumerate(VARS.split(COLOR.sub("", s))):
        if i % 2:
            out.append(("{" + part + "}", (worst or {}).get(part, 0)))
        else:
            out.extend((word, _kernel_px(word)) for word in part.split(" ") if word)
    return out


def px_fit(lines: list[str]) -> list[str]:
    """Split lines wider than WIDTH_LIMIT at word boundaries, keeping leading
    indent. Skips {CHOICE} lines and lines with inner tabs (layout, not prose).
    Widths inherit the {FIXED} width mode from earlier lines."""
    out = []
    fixed = False  # {FIXED} width state carried from earlier lines
    for line in lines:
        probe = ("{FIXED}" if fixed else "") + line
        ind = line[: len(line) - len(line.lstrip(" \t"))]
        if px_w(probe) <= WIDTH_LIMIT or "{CHOICE" in line or "\t" in line[len(ind) :]:
            out.append(line)
        else:
            toks = re.sub(
                r"\{[A-Z][A-Z0-9 ]+\}",
                lambda m: m.group(0).replace(" ", "\x00"),
                line[len(ind) :],
            ).split()
            cur = ""
            for t in toks:
                cand = (cur + " " + t).strip()
                if (
                    cur
                    and px_w(
                        ("{FIXED}" if fixed else "") + ind + cand.replace("\x00", " ")
                    )
                    > WIDTH_LIMIT
                ):
                    out.append(ind + cur.replace("\x00", " "))
                    cur = t
                else:
                    cur = cand
            if cur:
                out.append(ind + cur.replace("\x00", " "))
        if line.count("{FIXED}") % 2:
            fixed = not fixed
    return out


def read_dump(path: str) -> list:
    """[(header_line, [body_lines])] preserving headers verbatim."""
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    ms = list(HDR.finditer(txt))
    out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(txt)
        body = txt[m.end() : end]
        out.append(
            (
                m.group(0) if not m.group(0).endswith("\n") else m.group(0)[:-1],
                body.strip("\n").split("\n") if body.strip("\n") else [],
            )
        )
    return out


def write_dump(path: str, strs: list) -> None:
    parts = []
    for hdr, body in strs:
        parts.append(hdr + "\n" + ("\n".join(body) + "\n" if body else ""))
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(parts))


def wide(tree: str) -> set:
    """{(file, hdr, line)} for body lines over the engine limit."""
    hits = set()
    for fn in sorted(os.listdir(os.path.join(tree, "field"))):
        if not fn.endswith(".txt"):
            continue
        for hdr, body in read_dump(os.path.join(tree, "field", fn)):
            for line in body:
                if line.strip() and px_w(line) > WIDTH_LIMIT:
                    hits.add((fn, hdr, line))
    return hits


def main() -> int:
    """CLI entry: list (and with --fit re-wrap) strings over the engine width limit."""
    global METRICS_PATH
    args = sys.argv[1:]
    fit = "--fit" in args
    args = [a for a in args if a != "--fit"]
    if "--window" in args:
        i = args.index("--window")
        METRICS_PATH = args[i + 1]
        del args[i : i + 2]
    if "--baseline" in args:
        i = args.index("--baseline")
        baseline[0] = args[i + 1]
        del args[i : i + 2]
    tree = args[0]
    print(f"metrics {METRICS_PATH} limit {WIDTH_LIMIT} tree {tree}")
    hits = wide(tree)
    if baseline[0]:
        hits -= wide(baseline[0])
    out = os.path.join("work", "fontfit_wide.tsv")
    with open(out, "w", encoding="utf-8") as f:
        f.write("file\thdr\tline\n")
        f.writelines(f"{fn}\t{hdr}\t{line}\n" for fn, hdr, line in sorted(hits))
    print("wide rows:", len(hits), "->", out)
    for fn, hdr, line in sorted(hits)[:8]:
        print("  ", fn, hdr, repr(line[:70]), px_w(line), "px")

    if fit:
        n = 0
        for fn in sorted(os.listdir(os.path.join(tree, "field"))):
            if not fn.endswith(".txt"):
                continue
            p = os.path.join(tree, "field", fn)
            strs = read_dump(p)
            strs2 = [(h, px_fit(b)) for h, b in strs]
            if strs2 != strs:
                write_dump(p, strs2)
                n += 1
        print("re-wrapped files:", n)
    return 0


baseline: list[str | None] = [None]
METRICS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "WINDOW.BIN")
if __name__ == "__main__":
    main()
