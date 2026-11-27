r"""Put The Reunion 0.7.5 (R07) kernel wording into an ff7tools dump tree.

The PC corpus is index-aligned with the PS1 kernel tables - one `# section` block per table, one
line per slot - so this is a wording swap, not a recompile: `psxkit.text` does the alignment, the
report and the size checks. What lives here is only the FF7-specific part: which block feeds which
dump table, the typographic fold the PS1 font needs, Reunion's bare `{ITEM}` placeholders expanded
into the PS1 operand form, and a per-line check that the candidate encodes in the kernel charset
and how wide it renders under the `WINDOW.BIN` metrics on the disc (widths are relative - kernel
windows are narrower than field windows, so judge them in QA, not here).

usage: python3 -X utf8 tools/r07_kernel.py <text dir> <dump tree> [--write] [--fold] [--report TSV]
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

from psxkit import text

# Kernel2.txt section header -> the dump table that wording comes from.
SECTION_FILES = {
    "# Command window descriptions": "command_help.txt",
    "# Magic, summon, enemy skill, limit break descriptions": "ability_help.txt",
    "# Item descriptions": "item_help.txt",
    "# Weapon descriptions": "weapon_help.txt",
    "# Armour descriptions": "armor_help.txt",
    "# Accessory descriptions": "accessory_help.txt",
    "# Materia descriptions": "materia_help.txt",
    "# Key Item descriptions": "key_item_help.txt",
    "# Command names": "command.txt",
    "# Magic, enemy skill, summon, limit break names": "ability.txt",
    "# Item names": "item.txt",
    "# Weapon names": "weapon.txt",
    "# Armour names": "armor.txt",
    "# Accessory names": "accessory.txt",
    "# Materia names": "materia.txt",
    "# Key Item names": "key_item.txt",
    "# Misc battle text": "battle.txt",
    "# Summon attack names": "summon.txt",
}

# PC typography the PS1 font has no glyph for.
FOLD = str.maketrans(
    {c: r for c, r in zip("‘’“”–—…", ("'", "'", '"', '"', "-", "-", "..."))}
)

# Reunion writes bare placeholders; the PS1 kernel form carries an operand pair.
BARE = re.compile(r"\{(ITEM|CHAR|NUM|TARGET|ID|ATTACK|ELEMENT)\}")


def prep(line: str, fold: bool) -> str:
    if fold:
        line = line.translate(FOLD)
    return BARE.sub(r"{\1 ff ff}", line)


def px(s: str) -> int:
    """Rendered width; color and placeholder markup costs no glyphs."""
    return fontfit.px_w(re.sub(r"\{[A-Za-z0-9 ]*\}", "", s))


def note(before: str, after: str) -> str:
    try:
        ff7.encodeKernelText(after)
    except (IndexError, ValueError) as e:
        return f"unencodable: {e}"
    return f"px {px(before)} -> {px(after)}"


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
            "usage: r07_kernel.py <text dir> <dump tree> [--write] [--fold] [--report TSV]"
        )
    text_dir, tree = positional
    fold, do_write = "--fold" in flags, "--write" in flags
    sections = text.corpus(os.path.join(text_dir, "Kernel2.txt"))
    if unmapped := [h for h in sections if h and h not in SECTION_FILES]:
        print("unmapped corpus sections: " + ", ".join(unmapped), file=sys.stderr)
    mapping = {
        SECTION_FILES[h]: [prep(l, fold) for l in block]
        for h, block in sections.items()
        if h in SECTION_FILES
    }
    mapping["init_name.txt"] = [
        prep(l, fold) for l in text.corpus(os.path.join(text_dir, "Kernel.txt"))[""]
    ]

    rows = text.apply_mapping(tree, mapping, note, write=do_write)
    for row in rows:
        print("\t".join(str(x) for x in row))
    changed = sum(1 for r in rows if r[1] != "")
    mismatched = len(rows) - changed
    print(f"{changed} entries replaced, {mismatched} section count mismatches")
    if report:
        text.report(rows, report)
        print(f"report: {report}")


if __name__ == "__main__":
    main()
