r"""Put The Reunion 0.7.5 (R07) kernel wording into an ff7tools dump tree, fit-checked.

The PC corpus is index-aligned with the PS1 kernel tables - one `# section` block per table, one
line per slot - so this is a wording swap, not a recompile: `psxkit.text` does the alignment and
the report, `psxkit.textfit` the box arithmetic. What lives here is the FF7-specific part: which
block feeds which table, the typographic fold the PS1 font has no glyph for, Reunion's bare
`{ITEM}`/`{RED}` markup rewritten into the forms the kernel decoder reads back, and the fit.

Fit, because kernel strings carry no line breaks of their own - the engine wraps them at a fixed
drawing box and a string that needs more lines than the box has runs into the menu below it. The
box is not documented, so it is measured off the disc: `textfit.box_for` gives the narrowest box
in which every *existing* string still wraps into the table's line count (a lower bound, since
that wording is drawn correctly today), and the width at which one of those strings would have
collapsed onto fewer lines brackets it from above. A new string that fits at the lower bound
fits for certain; one that does not is reported with the exact lines the engine would produce.
Kernel variables (`{ITEM ff ff}` and friends) print runtime values, so each is charged an upper
bound measured from the disc's own name tables - never an under-estimate.

usage: python3 -X utf8 tools/r07_kernel.py <text dir> <dump tree> [--write] [--fold]
       [--report TSV] [--fit]
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ff7tools"))
sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "psxkit"),
)

import ff7
import fontfit

from psxkit import text, textfit

# Kernel2.txt section header -> the dump table its wording comes from (path in a dump tree).
SECTION_FILES = {
    "# Command window descriptions": "kernel/command_help.txt",
    "# Magic, summon, enemy skill, limit break descriptions": "kernel/ability_help.txt",
    "# Item descriptions": "kernel/item_help.txt",
    "# Weapon descriptions": "kernel/weapon_help.txt",
    "# Armour descriptions": "kernel/armor_help.txt",
    "# Accessory descriptions": "kernel/accessory_help.txt",
    "# Materia descriptions": "kernel/materia_help.txt",
    "# Key Item descriptions": "kernel/key_item_help.txt",
    "# Command names": "kernel/command.txt",
    "# Magic, enemy skill, summon, limit break names": "kernel/ability.txt",
    "# Item names": "kernel/item.txt",
    "# Weapon names": "kernel/weapon.txt",
    "# Armour names": "kernel/armor.txt",
    "# Accessory names": "kernel/accessory.txt",
    "# Materia names": "kernel/materia.txt",
    "# Key Item names": "kernel/key_item.txt",
    "# Misc battle text": "kernel/battle.txt",
    "# Summon attack names": "kernel/summon.txt",
}
NAMES_FILE = "kernel/init_name.txt"  # the nine party names, read for width bounds only

# A description table is padded however the tool that edited it liked; the table of names for
# the same items is padded by the engine, so the description tables inherit its offset.
ANCHORS = {
    "kernel/command_help.txt": "kernel/command.txt",
    "kernel/ability_help.txt": "kernel/ability.txt",
    "kernel/item_help.txt": "kernel/item.txt",
    "kernel/weapon_help.txt": "kernel/weapon.txt",
    "kernel/armor_help.txt": "kernel/armor.txt",
    "kernel/accessory_help.txt": "kernel/accessory.txt",
    "kernel/materia_help.txt": "kernel/materia.txt",
    "kernel/key_item_help.txt": "kernel/key_item.txt",
}

# Lines the engine gives each table (read off emulator screenshots of the menus).
LINES = {
    name: (2 if name in ANCHORS or name == "kernel/battle.txt" else 1)
    for name in SECTION_FILES.values()
}
# The names are read only to charge the {CHAR}/{TARGET} variables their upper bound; the table is
# deliberately never written - this build leaves the field/battle dumps alone, and they still say
# "Ex-SOLDIER", "Barret" and "Red XIII", which renaming here would contradict on screen.
LINES[NAMES_FILE] = 1

# Ten corpus strings cannot be drawn in the window their table gets: Reunion joins status names with
# `/` and no space, which the kernel keeps as one unbreakable token, and its PC help box is wider
# than the PS1's. These keep Reunion's meaning in wording that fits the table's own measured box at
# its narrowest, spelling statuses the way this game's status menu does (battle/status.txt: Fury,
# Sadness, Paralyze, Petrify - not Anger, Paralysis, Petrification). Keyed by the corpus wording,
# because the corpus block and the dump table it lands in sit at different offsets - patching by
# table index would hit the neighbour's row. Same fit gate as everything else: a rewrite that stops
# fitting is vetoed.
REWRITES = {
    "Poison/Confusion/Sleep/Silence/Minimum/Frog": "Poison, Confusion, Sleep, Silence, Minimum, Frog",
    "Damage is difference between user’s HP and Max HP": "Damage equal to the user's missing HP",
    "Immunity to Paralysis/Petrification/Gradual Petrif.": "Immunity to Paralyze, Petrify, Gradual Petrify",
    "Protects against Confusion/Berserk/Anger/Sadness": "Immunity to Confusion, Fury, Berserk, Sadness",
    "Absorbs Fire/Ice/Lightning/Earth damage": "Absorbs Fire, Ice, Lightning, Earth damage",
    "Immunity to Death/Death-Sentence/Petrification": "Immunity to Death, Death Sentence, Petrify",
    "For men: Nullifies Lightning/Earth/Water/Poison": "Nullifies Lightning, Earth, Water, Poison; for men",
    "Absorbs MP from damage made with paired magic/summon": "Absorbs MP from paired magic/summon damage",
    "Absorbs HP from damage made with paired magic/summon": "Absorbs HP from paired magic/summon damage",
}
REWRITTEN_TEXT = set(REWRITES.values())

ITEM_TABLES = (
    "kernel/item.txt",
    "kernel/weapon.txt",
    "kernel/armor.txt",
    "kernel/accessory.txt",
    "kernel/materia.txt",
    "kernel/key_item.txt",
)

# PC typography the PS1 font has no glyph for.
FOLD = str.maketrans(
    {c: r for c, r in zip("‘’“”–—…", ("'", "'", '"', '"', "-", "-", "..."))}
)

# Reunion writes bare placeholders; the PS1 kernel form carries an operand pair.
BARE = re.compile(r"\{(ITEM|CHAR|NUM|TARGET|ID|ATTACK|ELEMENT)\}")

# Reunion's `{RED}` encodes to a code the kernel decoder reads back as 'Ù' (garbage in game);
# the PS1 kernel's own descriptions use `{COLOR 02}` - 161 of them, exactly the corpus's 161
# `{RED}` prefixes, so this rewrite is 1:1.
MARKUP = {"{RED}": "{COLOR 02}"}


def prep(line: str, fold: bool) -> str:
    if fold:
        line = line.translate(FOLD)
    line = BARE.sub(r"{\1 ff ff}", line)
    for pc, ps1 in MARKUP.items():
        line = line.replace(pc, ps1)
    return line


def widest_px(tables: dict[str, list[str]], space: int, *rels: str) -> int:
    """Width of the widest string in those tables, markup ignored."""
    widths = []
    for rel in rels:
        for line in tables[rel]:
            tokens = fontfit.kernel_tokens(line)
            if tokens:
                widths.append(sum(px for _, px in tokens) + space * (len(tokens) - 1))
    return max(widths, default=0)


def variable_bounds(tables: dict[str, list[str]], space: int) -> dict[str, int]:
    """Upper bounds for what each kernel variable can print, measured off the disc.

    Loose where the disc has no table to measure against (an element word or a number is
    shorter than the names used as its stand-in), which is the direction that matters: a fit
    computed from these can only over-estimate the lines a string needs.
    """
    return {
        "ITEM": widest_px(tables, space, *ITEM_TABLES),
        "ID": widest_px(tables, space, *ITEM_TABLES),
        "CHAR": widest_px(tables, space, NAMES_FILE),
        "TARGET": widest_px(tables, space, NAMES_FILE),
        "ATTACK": widest_px(tables, space, "kernel/ability.txt"),
        "ELEMENT": widest_px(tables, space, "kernel/ability.txt"),
        "NUM": sum(px for _, px in fontfit.kernel_tokens("999999")),
    }


def calibrate(
    tables: dict[str, list[str]], worst: dict[str, int], space: int
) -> dict[str, tuple[int, int | None]]:
    """Per table: (lower bound on the drawing box, the width that rules itself out).

    The existing wording is drawn correctly today, so the box is at least `box_for` of it. If
    one of those strings takes the table's full line count at that width, the box cannot be
    wide enough to pull it onto one line fewer - which brackets the box from above.
    """
    boxes = {}
    for rel, lines in LINES.items():
        tokens = [
            fontfit.kernel_tokens(line, worst) for line in tables[rel] if line.strip()
        ]
        lo = textfit.box_for(tokens, lines, space)
        hi = None
        if lines > 1:
            binding = [
                t for t in tokens if len(textfit.wrap(t, lo, space).lines) == lines
            ]
            hi = min(
                (textfit.box_for([t], lines - 1, space) for t in binding), default=None
            )
        boxes[rel] = (lo, hi)
    return boxes


def main() -> None:
    argv = sys.argv[1:]
    report = None
    if "--report" in argv:
        i = argv.index("--report")
        report, argv = argv[i + 1], argv[:i] + argv[i + 2 :]
    flags = [a for a in argv if a.startswith("--")]
    positional = [a for a in argv if not a.startswith("--")]
    if len(positional) != 2:
        raise SystemExit(
            "usage: r07_kernel.py <text dir> <dump tree> [--write] [--fold]"
            " [--report TSV] [--fit]"
        )
    text_dir, tree = positional
    fold, do_write = "--fold" in flags, "--write" in flags

    sections = text.corpus(os.path.join(text_dir, "Kernel2.txt"))
    if missing := [h for h in SECTION_FILES if h not in sections]:
        print("corpus sections missing: " + ", ".join(missing), file=sys.stderr)
    if unmapped := [h for h in sections if h and h not in SECTION_FILES]:
        print("unmapped corpus sections: " + ", ".join(unmapped), file=sys.stderr)
    mapping = {
        name: [prep(line, fold) for line in sections[header]]
        for header, name in SECTION_FILES.items()
        if header in sections
    }

    rewrites = {prep(src, fold): words for src, words in REWRITES.items()}
    for block in mapping.values():
        for i, line in enumerate(block):
            if line in rewrites:
                block[i] = rewrites[line]

    tables = {rel: text.read_dump(os.path.join(tree, rel)) for rel in LINES}
    space = fontfit.space_px()
    worst = variable_bounds(tables, space)
    boxes = calibrate(tables, worst, space)

    def note(rel: str, before: str, after: str) -> str:
        try:
            back = ff7.decodeKernelText(ff7.encodeKernelText(after))
        except (IndexError, ValueError) as e:
            return f"unencodable: {e}"
        if back != after:
            return f"round-trip -> {back!r}"
        lines, (lo, hi) = LINES[rel], boxes[rel]
        # `lo` is the narrowest box proven by the disc's own wording, `hi` the widest it could be;
        # a string that fails at `hi` cannot fit the box at all, so it is not written.
        bracketed = hi is not None and hi > lo
        wide = hi - 1 if hi is not None and hi > lo else lo

        def wrap(box: int):
            return textfit.wrap(fontfit.kernel_tokens(after, worst), box, space)

        loose = wrap(wide)
        if loose.too_wide:
            word, px = loose.too_wide[0]
            head = f"WIDE WORD {word!r} {px} > {lo}px box"
            return f"!{head}: kept the disc's wording" if bracketed else head
        if lines == 1:
            # a name has no second line to spill into: it is simply too wide for the box
            tight = wrap(lo)
            if tight.widest > lo:
                return f"WIDE {tight.widest} > {lo}px (widest name on the disc)"
            return f"fit {tight.widest} <= {lo}px"
        if bracketed and len(loose.lines) > lines:
            return (
                f"!OVER {len(loose.lines)} > {lines} lines even in a {wide}px box: "
                f"kept the disc's wording (corpus would break: {' | '.join(loose.lines)})"
            )
        tight = wrap(lo)
        if len(tight.lines) > lines:
            return f"OVER {len(tight.lines)} > {lines} lines @{lo}px: {' | '.join(tight.lines)}"
        tag = " [rewritten to fit]" if after in REWRITTEN_TEXT else ""
        return f"fit {len(tight.lines)}/{lines} @{lo}px: {' | '.join(tight.lines)}{tag}"

    rows = text.apply_mapping(tree, mapping, note, write=do_write, anchors=ANCHORS)
    for row in rows:
        print("\t".join(str(x) for x in row))
    changed = sum(1 for r in rows if r[1] != "")
    flagged = [r for r in rows if r[4].startswith(("!", "OVER", "WIDE"))]
    rewritten = [r for r in rows if "rewritten to fit" in r[4]]
    if rewritten:
        print(f"{len(rewritten)} corpus strings rewritten to fit their box")
    print(f"{changed} entries replaced, {len(rows) - changed} sections not applied")
    kept = [r for r in rows if r[4].startswith("!")]
    if kept:
        print(
            f"{len(kept)} corpus strings cannot fit their box: kept the disc's wording"
        )

    print("\n== drawing box calibrated from the disc's own wording")
    for rel, lines in sorted(LINES.items()):
        lo, hi = boxes[rel]
        bracket = f"[{lo}, {hi}) px" if hi else f">= {lo} px"
        mine = [r for r in flagged if r[0] == rel]
        print(f"{rel:26} {lines} line(s), box {bracket:>16}, {len(mine)} to review")

    if "--fit" in flags:
        print("\n== flagged strings, as the engine would break them")
        for row in flagged:
            print(f"{row[0]} slot {row[1]}\n  {row[3]}\n  {row[4]}")

    if report:
        text.report(rows, report)
        print(f"report: {report}")


if __name__ == "__main__":
    main()
