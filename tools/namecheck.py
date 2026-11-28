"""Report name-like tokens in drafted wording that this disc never prints.

A report, not a gate: read the list and decide whether each token is a new spelling of a disc name
(then a `FOLD` entry belongs in tools/r07_field.py) or ordinary new vocabulary. Tokens a `FOLD` entry
already rewrites are skipped, so a clean run means the drafted text agrees with the disc's own name
tables. This is how the `Aeris` / `Shin-Ra` / `Godot` class of bug gets caught before a build ships
text that disagrees with the engine's tables.

shortcut: only name-shaped tokens are reported - a capitalized token whose closest disc spelling is
also capitalized, or a case variant of an all-caps disc word. Lowercase orthography like
`colour`/`color` slips through, so fold those by hand.

usage: python3 -X utf8 tools/namecheck.py [disc_dump_dir] [draft.tsv ...]
"""

import difflib
import glob
import pathlib
import re
import sys

from r07_field import FOLD  # spellings the build already rewrites

TOKEN = re.compile(r"[A-Za-z][A-Za-z\-]{2,}")


def tokens(text: str) -> set[str]:
    """Words in `text`, ignoring `{...}` control codes and the two-character `\\n` page escape."""
    return set(TOKEN.findall(re.sub(r"\{[^}]*\}", " ", text).replace("\\n", " ")))


def variants(disc: str, draft: str) -> list[tuple[str, str]]:
    """`(token, disc spelling it is close to)` for name-like tokens the disc does not print."""
    disc_tokens = tokens(disc)
    by_lower: dict[str, list[str]] = {}
    for token in disc_tokens:
        by_lower.setdefault(token.lower(), []).append(token)
    spellings = sorted(by_lower)
    found = []
    for token in sorted(tokens(draft)):
        if token in disc_tokens or any(fold in token for fold in FOLD):
            continue
        near = difflib.get_close_matches(token.lower(), spellings, n=1, cutoff=0.75)
        if not near:
            continue
        twins = by_lower[near[0]]
        if token.lower() in by_lower:  # the disc prints this word, just not in this case
            caps = [t for t in twins if t == t.upper()]
            if caps:
                found.append((token, caps[0]))
        elif token[0].isupper() and any(t[0].isupper() for t in twins):
            found.append((token, min(twins, key=len)))
    return found


def main() -> None:
    disc_dir = sys.argv[1] if len(sys.argv) > 1 else "work/color_dumps_d1"
    files = sys.argv[2:] or sorted(glob.glob("work/draft/out_wide_*.tsv"))
    disc = "".join(
        p.read_text(encoding="utf-8", errors="replace") for p in pathlib.Path(disc_dir).rglob("*.txt")
    )
    for path in files:
        for token, near in variants(disc, pathlib.Path(path).read_text(encoding="utf-8")):
            print(f"{path}\t{token}\t-> {near}")


if __name__ == "__main__":
    main()
