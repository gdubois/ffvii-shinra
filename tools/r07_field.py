r"""Put The Reunion 0.7.5 (R07) field wording into an ff7tools dump tree, fit-checked.

The PC corpus (`<text dir>/Field/NNNN_<name>.txt`) holds only the USED strings of a scene, in
the order the PSX string table lists its used slots; `untrans` dumps every slot (`▶ N`, the
`(unused)` ones blanked). So the corpus is re-expanded into the dump's slot grid: the number
of `▶` entries never changes, because `trans` has no count check and dropping one silently
points every later string id at the wrong text.

A map is written only when its used-slot count equals its corpus block count. Anything else is
reported and left alone - a shifted alignment in a field map puts the wrong line in the wrong
mouth, and no in-image check can catch that afterwards.

Three gates per replacement, all calibrated off the disc rather than off ff7tools' 296 px
style warning (the box that clips is the map's WSIZE window, and `ff7.textExtent` inflates any
line carrying `{NAME}`/`{CHOICE}`, so it cannot be the oracle):

  encodability  the string must survive `ff7.encodeFieldText` (PC-only `#cy`/`#m`/`#xy`
                annotation lines are dropped first; CRLF and the BOM come from utf-8-sig).
  choice count  an ASK string's first/last choice line lives in the script, so a replacement
                with a different number of `{CHOICE}` lines is vetoed, never written.
  fit           every line measured with the disc's own glyph metrics; the budget is the widest
                line that slot already draws, and the line count may not grow. Widening a
                window is a separate audited edit (`tools/winfit.py --fix`).

usage: python3 -X utf8 tools/r07_field.py <text dir> <dump tree> [--write]
       [--report TSV] [--map NAME ...]
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ff7tools"))

import fontfit as F
from ff7 import ff7text

MARKER = re.compile(r"^▶ (\d+)(?: \((.*)\))?$")
SEPARATOR = re.compile(r"^-{10,}$", re.MULTILINE)
ANNOTATION = re.compile(r"^#\w")
CHOICE = re.compile(r"\{CHOICE\}")
NAME_CODES = {  # field codes that print a party name, used to spot a moved speaker
    "{CLOUD}",
    "{BARRET}",
    "{TIFA}",
    "{AERITH}",
    "{RED XIII}",
    "{YUFFIE}",
    "{CAIT SITH}",
    "{VINCENT}",
    "{CID}",
    "{PARTY #1}",
    "{PARTY #2}",
    "{PARTY #3}",
}
FOLD = {  # PC macros with a PS1 field equivalent; unmatched macros stay vetoed on disc wording
    "{AERIS}": "{AERITH}",  # PC spells the name the modern way
    "{C}": "①",
    "{T}": "△",
    "{S}": "☐",
    "{X}": "✕",
}
SPEAKER = re.compile(r"\{(?:" + "|".join(sorted(c[1:-1] for c in NAME_CODES)) + r")\}")


def fold(text: str) -> str:
    """Rewrite the PC macro spellings the field encoder does not know."""
    for pc, ps1 in FOLD.items():
        text = text.replace(pc, ps1)
    return text


def pc_name(map_name: str) -> str:
    """Corpus file stem for a PSX map name: a leading digit moves after the letter prefix
    (`5MIN1_2` -> `min51_2`, `4SBWY_1` -> `sbwy4_1`); other names pass through."""
    return re.sub(r"^(\d)([A-Za-z]+)", r"\2\1", map_name).lower()


def read_dump(path: str) -> list[list]:
    """`[id, label, body lines]` for every slot of a field dump, in file order."""
    slots: list[list] = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f.read().split("\n"):
            m = MARKER.match(line)
            if m:
                slots.append([int(m.group(1)), m.group(2) or "", []])
            elif slots and line:
                slots[-1][2].append(line)
    return slots


def write_dump(path: str, slots: list[list]) -> None:
    """Write the dump back with the same slot count and the same headers."""
    out = []
    for sid, label, body in slots:
        out.append(f"▶ {sid}" + (f" ({label})" if label else ""))
        out.extend(body)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def read_corpus(path: str) -> list[str]:
    """The corpus's string blocks: separator lines split them, PC annotation lines go."""
    with open(path, encoding="utf-8-sig") as f:
        text = f.read().replace("\r\n", "\n")
    blocks = []
    for block in SEPARATOR.split(text):
        body = [l for l in block.split("\n") if not ANNOTATION.match(l)]
        while body and not body[-1].strip():
            body.pop()
        while body and not body[0].strip():
            body.pop(0)
        blocks.append("\n".join(body))
    if blocks and not blocks[-1].strip():
        blocks.pop()  # the file ends with a separator, which is not a string
    return blocks


def lines_of(text: str) -> list[str]:
    """The lines the engine draws: a newline and `{NEW}` both end a line."""
    return [l for chunk in text.split("\n") for l in chunk.split("{NEW}")]


def speaker(text: str) -> str:
    """The party-name code on the string's first drawn line, or ''.

    A field string names its own speaker, so a corpus block whose speaker differs from the
    disc's slot means the alignment is off - the script draws the same mouth either way.
    """
    line = next((l for l in lines_of(text) if l.strip()), "")
    m = SPEAKER.search(line)
    return m.group(0) if m else ""


def fits(old: str, new: str) -> bool:
    """The disc draws `old` in this slot's window today, so its own extent - the widest line
    the engine has to draw and the number of lines - is the budget; `new` may not exceed either.

    `ff7text.extent` is the same oracle ff7tools uses when it later refuses a string as too
    wide, so the gate cannot disagree with `trans`. It encodes the string first, so a character
    the PS1 field set lacks raises here and the caller reports it as unencodable.
    """
    metrics = F.metrics()
    ow, oh = ff7text.extent(old, metrics)
    nw, nh = ff7text.extent(new, metrics)
    return nw <= ow and nh <= oh


def main() -> None:
    argv = sys.argv[1:]
    report = None
    if "--report" in argv:
        i = argv.index("--report")
        report, argv = argv[i + 1], argv[:i] + argv[i + 2 :]
    write = "--write" in argv
    argv = [a for a in argv if a != "--write"]
    only = []
    if "--map" in argv:
        i = argv.index("--map")
        only, argv = [m.lower() for m in argv[i + 1 :]], argv[:i]
    text_dir, dump_tree = argv

    field_dir = os.path.join(text_dir, "Field")
    corpus = {
        re.sub(r"^\d{4}_", "", os.path.splitext(f)[0]).lower(): os.path.join(
            field_dir, f
        )
        for f in os.listdir(field_dir)
        if f.endswith(".txt")
    }
    counts = dict.fromkeys(
        (
            "ok",
            "same",
            "no-corpus",
            "count",
            "empty",
            "choices",
            "wide",
            "encode",
            "speaker",
        ),
        0,
    )
    rows = []
    for dump_file in sorted(os.listdir(os.path.join(dump_tree, "field"))):
        map_name = os.path.splitext(dump_file)[0]
        if only and map_name not in only:
            continue
        path = os.path.join(dump_tree, "field", dump_file)
        slots = read_dump(path)
        used = [s for s in slots if s[2]]
        source = corpus.get(pc_name(map_name))
        if source is None:
            counts["no-corpus"] += 1
            continue
        blocks = read_corpus(source)
        if len(blocks) != len(used):
            counts["count"] += 1
            rows.append(
                (map_name, "", "", "", f"!COUNT used {len(used)} blocks {len(blocks)}")
            )
            continue
        changed = False
        for slot, new in zip(used, blocks):
            old = "\n".join(slot[2])
            new = fold(new)
            if not new.strip():
                counts["empty"] += 1
            elif new == old:
                counts["same"] += 1
            else:
                status = ""
                if speaker(old) != speaker(new):
                    status = "!SPEAKER"
                elif len(CHOICE.findall(old)) != len(CHOICE.findall(new)):
                    status = "!CHOICES"
                else:
                    try:
                        if not fits(old, new):
                            status = "!WIDE"
                    except ValueError as e:
                        status = f"!ENCODE {e}"
                rows.append(
                    (
                        map_name,
                        str(slot[0]),
                        old.replace("\n", "\\n"),
                        new.replace("\n", "\\n"),
                        status.replace("\n", " "),
                    )
                )
                if status:
                    counts[status[1:].split()[0].lower()] = (
                        counts.get(status[1:].split()[0].lower(), 0) + 1
                    )
                else:
                    counts["ok"] += 1
                    slot[2][:] = new.split("\n")
                    changed = True
        if changed and write:
            write_dump(path, slots)

    if report:
        with open(report, "w", newline="\n") as f:
            f.writelines(
                "map\tid\tdisc\tcorpus\tstatus\n"
                + "".join("\t".join(r) + "\n" for r in rows)
            )
        print(f"report: {report}")
    print(
        f"{counts['ok']} strings replaced, {counts['same']} already equal, "
        f"{counts['wide']} too wide, {counts.get('speaker', 0)} speaker mismatch, "
        f"{counts['choices']} choice-count, {counts['encode']} unencodable, "
        f"{counts['empty']} empty corpus blocks, {counts['count']} maps skipped on count, "
        f"{counts['no-corpus']} maps with no corpus"
    )


if __name__ == "__main__":
    main()
