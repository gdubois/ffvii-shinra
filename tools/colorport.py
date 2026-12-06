r"""Port R06g's text colors onto SAC's untrans dumps.

Both dumps come from the same maps, and ff7tools labels every string with its script action
(`▶ id (label)`). SAC keeps vanilla's unused string slots (42888 of 55997 headers on disc 1)
while R06g's build compacted them, it also moved strings between maps and renumbered some
action labels, so index order and even same-file pairing cannot be trusted; strings are
paired by word-sequence similarity with a positional prior, and only unique confident
pairs are used.

Rules (disc-1 census: 8400 color strings - 7828 first-line, 572 inline):
1. speaker/label line - the WHOLE first line is one colored run in R06g
   (`{YELLOW}{AERITH}{WHITE}`, `{YELLOW}Hojo{WHITE}`): wrap SAC's first line the same way.
2. inline span - color around words (`Obtained {BLUE}Ether{WHITE}!`): the span text must
   occur exactly once in the SAC string and must not already sit inside a colored span.

Unmatched, ambiguous or already-colored text is skipped and reported, never guessed. Only
maps that change are written, so `trans` rewrites nothing else.

usage: python3 -X utf8 tools/colorport.py <sac_dump_tree> <r06g_dump_tree> <out_tree> [sub ...]
"""

import collections
import difflib
import os
import re
import shutil
import sys
from typing import TextIO

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontfit as F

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
CLR = "|".join(COLORS)
HAS_COLOR = re.compile(rf"\{{(?:{CLR})\}}")
LEAD = re.compile(rf"^\{{({CLR})\}}(\{{[A-Z][A-Z0-9_ ]*\}}|[^{{]*)\{{WHITE\}}$")
SPAN = re.compile(rf"\{{({CLR})\}}(.+?)(?:\{{WHITE\}}|$)", re.DOTALL)
CODE = re.compile(r"\{[A-Z][A-Z0-9_ ]*\}")
WORDS = re.compile(r"[A-Za-zÀ-ÿ⑬♥☐✕△〇']{2,}")
TOKEN = re.compile(r"\{[A-Z][A-Z0-9_ ]*\}|[A-Za-zÀ-ÿ⑬♥☐✕△〇']{2,}")
MIN_RATIO = 0.3  # below this the two strings are treated as different content
LABEL_TOKENS = 6  # first lines with at most this many tokens count as labels
BARE_NAME = re.compile(r"^\{[A-Z][A-Z0-9_ ]*\}$")  # a lone speaker code, nothing else


def label(header: str) -> str:
    """ff7tools action label of a dump header (`(earith action 5)`)."""
    return re.sub(r"^▶ \d+ ", "", header)


def token_set(text: str) -> set[str]:
    """Distinct word and control-code tokens, for overlap scoring."""
    codes = {m.group(0) for m in CODE.finditer(text)}
    words = {t.lower() for t in WORDS.findall(CODE.sub(" ", text))}
    return words | (
        codes - {c for c in codes if re.fullmatch(rf"\{{(?:{CLR}|NEW)\}}", c)}
    )


def token_seq(text: str) -> list[str]:
    """Ordered word and control-code tokens, for sequence similarity."""
    return [t.lower() for t in TOKEN.findall(text)]


def similarity(sac_body: list[str], r06g_body: list[str]) -> float:
    """Word-sequence similarity of two strings, boosted when both first lines are labels."""
    best = difflib.SequenceMatcher(
        None, token_seq("\n".join(r06g_body)), token_seq("\n".join(sac_body))
    ).ratio()
    if r06g_body and sac_body:
        r0, s0 = token_seq(r06g_body[0]), token_seq(sac_body[0])
        if len(r0) <= LABEL_TOKENS and len(s0) <= LABEL_TOKENS:
            best = max(best, difflib.SequenceMatcher(None, r0, s0).ratio())
    return best


def match_group(
    sac_group: list[tuple[int, list[str]]], r06g_group: list[tuple[int, list[str]]]
) -> list[tuple[int, int, float]]:
    """Pair colored R06g strings with SAC strings of the same action label.

    Returns [(sac_index, r06g_index, similarity)], each side used at most once, best
    similarity first. Pairs under MIN_RATIO are dropped.
    """
    scored = []
    for bi, (_, r_body) in enumerate(r06g_group):
        if not HAS_COLOR.search("\n".join(r_body)):
            continue
        for ai, (_, s_body) in enumerate(sac_group):
            ratio = similarity(s_body, r_body)
            if ratio >= MIN_RATIO:
                scored.append((ratio, ai, bi))
    scored.sort(reverse=True)
    pairs, used_s, used_r = [], set(), set()
    for ratio, ai, bi in scored:
        if ai in used_s or bi in used_r:
            continue
        used_s.add(ai)
        used_r.add(bi)
        pairs.append((ai, bi, ratio))
    return pairs


def colorize(
    sac_body: list[str], r06g_body: list[str]
) -> tuple[list[str] | None, list[str]]:
    """Apply the two color rules to one SAC string from its R06g partner.

    Returns (new_body, notes); new_body is None when nothing applied. notes record each
    applied rule and each skip reason.
    """
    notes = []
    body = list(sac_body)
    lead = LEAD.match(r06g_body[0]) if r06g_body else None
    first_ok = (
        bool(lead)
        and bool(body)
        and not HAS_COLOR.search(body[0])
        and not body[0].lstrip().startswith(("{CHOICE", "(", "“", "{NEW}"))
    )
    colored_first = False
    if first_ok and lead:
        color, text = lead.group(1), lead.group(2)
        similar = token_set(text) & token_set(body[0]) or (
            text.strip().startswith("{") and body[0].strip().startswith("{")
        )
        if color != "WHITE" and text.strip() and similar:
            cut = body[0].find("{NEW}")
            head, rest = (body[0], "") if cut < 0 else (body[0][:cut], body[0][cut:])
            body[0] = f"{{{color}}}{head}{{WHITE}}{rest}"
            notes.append(f"label {color}")
            colored_first = True
    for n, line in enumerate(r06g_body):
        if n == 0 and colored_first:
            continue
        for span in SPAN.finditer(line):
            color, raw = span.group(1), span.group(2)
            if color == "WHITE":
                continue
            key = re.sub(
                rf"\{{(?:{CLR}|NEW|PAUSE|WAIT \d+|CHOICE[^}}]*|RNUM[^}}]*)\}}", " ", raw
            )
            key = re.sub(r"\s+", " ", key).strip()
            if not key:
                continue
            hits = "\n".join(body).count(key)
            if hits != 1:
                notes.append(f"skip inline {color} {key!r} ({hits} hits)")
                continue
            i = next(i for i, line2 in enumerate(body) if key in line2)
            off = body[i].index(key)
            if any(m.start() <= off < m.end() for m in SPAN.finditer(body[i])):
                notes.append(f"skip inline {color} {key!r} (already colored)")
                continue
            body[i] = (
                f"{body[i][:off]}{{{color}}}{key}{{WHITE}}{body[i][off + len(key) :]}"
            )
            notes.append(f"inline {color} {key!r}")
    return (
        (body, notes)
        if notes and body != sac_body
        else (None, notes or ["no rule matched"])
    )


def port_tree(sac_dir: str, r06g_dir: str, out_dir: str, report: TextIO) -> int:
    """Port one section (field/ or world/); write changed dumps under out_dir; -> maps."""
    nmap = 0
    os.makedirs(out_dir, exist_ok=True)
    sacs: dict[str, list] = {}
    r06gs: dict[str, list] = {}
    for fn in sorted(os.listdir(r06g_dir)):
        if not fn.endswith(".txt"):
            continue
        sac_path = os.path.join(sac_dir, fn)
        if not os.path.exists(sac_path):
            continue
        sacs[fn] = [list(t) for t in F.read_dump(sac_path)]
        r06gs[fn] = F.read_dump(os.path.join(r06g_dir, fn))
    paired_s: set[tuple[str, int]] = set()
    changed: set[str] = set()
    for fn, sac in sacs.items():
        sac_by_label: dict[str, list] = {}
        r06g_by_label: dict[str, list] = {}
        for i, entry in enumerate(sac):
            sac_by_label.setdefault(label(entry[0]), []).append((i, entry[1]))
        for i, (header, body) in enumerate(r06gs[fn]):
            r06g_by_label.setdefault(label(header), []).append((i, body))
        for lab, r_group in r06g_by_label.items():
            if lab == "(unused)":
                continue
            s_group = sac_by_label.get(lab, [])
            pairs = match_group(s_group, r_group)
            for ai, bi, _ in pairs:
                new, notes = colorize(s_group[ai][1], r_group[bi][1])
                for note in notes:
                    kind = "skip" if note.startswith("skip") else note.split()[0]
                    report.write(f"{fn}\t{lab}\t{kind}\t{note}\n")
                if new is not None:
                    sac[s_group[ai][0]][1] = new
                    changed.add(fn)
                paired_s.add((fn, s_group[ai][0]))
            colored = sum(1 for _, body in r_group if HAS_COLOR.search("\n".join(body)))
            for _ in range(colored - len(pairs)):
                report.write(f"{fn}\t{lab}\tskip\tno confident partner\n")
    # R06g's repack moved strings between maps and renumbered some action labels, so
    # same-file pairing misses them. Retry the still-uncolored leftovers: first by
    # label across the whole section, then - for lone speaker codes whose label exists
    # nowhere in R06g - by content within the same map. Same gates: MIN_RATIO, unique
    # on both sides, colorize()'s own guards; the partner's file goes in the report.
    by_label: dict[str, list[tuple[str, int, list[str]]]] = {}
    colored_in_map: dict[str, list[tuple[str, int, list[str]]]] = {}
    for fn, r06g in r06gs.items():
        colored_in_map[fn] = []
        for bi, (header, body) in enumerate(r06g):
            if body and HAS_COLOR.search("\n".join(body)):
                by_label.setdefault(label(header), []).append((fn, bi, body))
                colored_in_map[fn].append((fn, bi, body))
    scored = []
    for fn, sac in sacs.items():
        for ai, (header, body) in enumerate(sac):
            if (fn, ai) in paired_s or not body or HAS_COLOR.search(body[0]):
                continue
            cands = by_label.get(label(header), [])
            if not cands and BARE_NAME.match(body[0]):
                cands = colored_in_map[fn]
            for f2, bi, r_body in cands:
                ratio = similarity(body, r_body)
                if ratio >= MIN_RATIO:
                    scored.append((ratio, fn, ai, f2, bi))
    scored.sort(reverse=True)
    used_s: set[tuple[str, int]] = set()
    for ratio, fn, ai, f2, bi in scored:
        if (fn, ai) in used_s:
            continue
        used_s.add((fn, ai))
        new, notes = colorize(sacs[fn][ai][1], r06gs[f2][bi][1])
        via = "" if f2 == fn else f" [via {f2}]"
        for note in notes:
            kind = "skip" if note.startswith("skip") else note.split()[0]
            report.write(f"{fn}\t{label(sacs[fn][ai][0])}\t{kind}\t{note}{via}\n")
        if new is not None:
            sacs[fn][ai][1] = new
            changed.add(fn)
    for fn in sorted(changed):
        F.write_dump(os.path.join(out_dir, fn), sacs[fn])
        nmap += 1
    return nmap


def main() -> int:
    """CLI entry: port colors from an R06g dump tree onto a SAC dump tree."""
    sac, r06g, out, *subs = sys.argv[1:]
    subs = subs or ["field"]
    os.makedirs(out, exist_ok=True)
    # `trans` opens every section it knows, so the out tree carries them all; only `field`
    # is written sparsely, keeping unchanged maps byte-identical in the output image.
    shutil.copytree(
        sac, out, dirs_exist_ok=True, ignore=shutil.ignore_patterns("field")
    )
    report_path = os.path.join("work", f"colorport_{os.path.basename(out)}.tsv")
    with open(report_path, "w", encoding="utf-8") as report:
        report.write("map\tlabel\trule_or_skip\tdetail\n")
        nmap = 0
        for sub in subs:
            os.makedirs(os.path.join(out, sub), exist_ok=True)
            nmap += port_tree(
                os.path.join(sac, sub),
                os.path.join(r06g, sub),
                os.path.join(out, sub),
                report,
            )
    kinds: collections.Counter[str] = collections.Counter()
    with open(report_path, encoding="utf-8") as report:
        for row in report:
            kinds[row.rstrip("\n").split("\t")[2]] += 1
    print(
        f"maps written: {nmap}; "
        + "; ".join(f"{kind}: {count}" for kind, count in kinds.most_common())
    )
    return 0


if __name__ == "__main__":
    main()
