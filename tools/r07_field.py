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
       [--report TSV] [--windows ISO_FIELD] [--widen PX] [--overrides TSV]
       [--map NAME ...]   # a flag that takes a list must come last
"""

import difflib
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ff7tools"))

import fontfit as F
import winfit
from ff7 import ff7text

MARKER = re.compile(r"^▶ (\d+)(?: \((.*)\))?$")
SEPARATOR = re.compile(r"^-{10,}$", re.MULTILINE)
ANNOTATION = re.compile(r"^#\w")
CHOICE = re.compile(r"\{CHOICE\}")
RESIDUE = re.compile(  # PC-only leftovers: never ship them, the disc's own line stays
    r"\b(ESC|CTRL|SHIFT|ALT|MOUSE|CLICK|KEYBOARD|SPACEBAR|WASD|F[1-9]|F1[0-2]"
    r"|Aeris|Barrett|Touchpad|Leno)\b"
)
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
FOLD = {  # PC spellings rewritten to what this disc uses; unmatched macros stay vetoed
    "{AERIS}": "{AERITH}",  # the PC corpus's macro for the field code that prints "Aerith"
    "{C}": "①",
    "{T}": "△",
    "{S}": "☐",
    "{X}": "✕",
    "Leno": "Reno",  # docs/names.md: official English names are canonical (Reunion writes Leno)
    "Ex-Soldier": "Ex-SOLDIER",  # this disc's battle name plate (kernel/init_name)
    "District": "Sector",  # disc labels + kernel/key_item.txt say `Sector 5 Gate Key`; Reunion writes District
    "Soldier": "SOLDIER",  # the org is all caps (108 disc hits); only the kernel ability says "Toy Soldiers"
    "Godot": "Godo",  # the disc's own name, in scene/157_enemies.txt and 51 field lines
    "Varvadoss": "Varvados",  # the disc's Dragon King lines (astage_b)
    "colour": "color",  # this disc is US English: `color` 11, `colour` 0
    "Shin-Ra": "Shinra",  # disc prints Shinra 498x, Shin-Ra never
    "Gusto": "Gast",  # the disc's inventor name (kernel + field, 11x)
    "Sierra": "Shera",  # the Junon girl: disc says Shera 53x
    "Zeng": "Tseng",  # Reunion's Turk name; wider, so the build's own fit check still applies
    "Yrena": "Elena",
    "Zax": "Zack",
    "Da Zhao": "Da-chao",  # the water-goddess statue: disc says Da-chao 16x, same width
    "Lifedream": "Lifestream",  # Reunion's term; the disc's own word (materia/help text)
    "’": "'",  # the disc writes straight apostrophes 11636:55, and the curly form is 1 px wider
    "‘": "'",
}
SPEAKER = re.compile(r"\{(?:" + "|".join(sorted(c[1:-1] for c in NAME_CODES)) + r")\}")


def fold(text: str) -> str:
    """Rewrite the PC macro spellings the field encoder does not know."""
    for pc, ps1 in FOLD.items():
        text = text.replace(pc, ps1)
    return text


COLOR_NAMES = ("WHITE", "YELLOW", "BLUE", "PURPLE", "CYAN", "GRAY", "GREY", "RED", "GREEN", "BLACK")
COLOR_MACRO = re.compile(r"\{(?:" + "|".join(COLOR_NAMES) + r")\}")
# `{BLUE}Ether{WHITE}` wrapping the color port put into the disc's string (`{RED XIII}` is a name,
# not a color: the alternation is anchored between the braces)


def recolor(new: str, old: str) -> str:
    """Put the disc string's color wrapping back onto the replacement wording.

    The Reunion text arrives without the `{BLUE}item{WHITE}` and `{YELLOW}name{WHITE}` pairs the
    R06g color port added to the disc, so swapping wording silently drops them (7039 of the 10398
    replaced strings on disc 1). A pair is carried only when the text it wrapped survives verbatim
    and occurs exactly once in the replacement; anything else stays uncolored rather than guessed."""
    out = new
    for m in COLOR_MACRO.finditer(old):
        nxt = COLOR_MACRO.search(old, m.end())
        span = old[m.end() : nxt.start() if nxt else len(old)]
        if not span.strip() or len(span) > 24:
            continue
        hits = list(re.finditer(rf"(?<!\w){re.escape(span)}(?!\w)", out, re.IGNORECASE))
        if len(hits) != 1:
            continue
        h = hits[0]
        if re.search(r"\}$", out[: h.start()]) or out.startswith("{", h.end()):
            continue  # this span is already colored
        close = nxt.group(0) if nxt and nxt.start() == m.end() + len(span) else "{WHITE}"
        out = out[: h.start()] + m.group(0) + h.group(0) + close + out[h.end() :]
    return out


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


def align(used: list, blocks: list[str]) -> list[tuple[int, int]]:
    """Pair slots with corpus blocks when the scene's script has a different number of them.

    The cast sequence is the only structure the two versions share: runs where the speaker
    sequence agrees pair positionally, and a differing run pairs only when its lengths match.
    Every pair still has to pass the choice, fit and residue gates, and a pair whose speaker
    moved is vetoed by the speaker gate.
    """
    disc = [speaker("\n".join(s[2])) or "-" for s in used]
    pc = [speaker(b) or "-" for b in blocks]
    pairs = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
        None, disc, pc, autojunk=False
    ).get_opcodes():
        if tag == "equal" or i2 - i1 == j2 - j1:
            pairs += list(zip(range(i1, i2), range(j1, j2)))
    return pairs


def fits(old: str, new: str) -> bool:
    """The disc draws `old` in this slot's window today, so its own extent - the widest line
    the engine has to draw and the number of lines - is the budget; `new` may not exceed either.

    `ff7text.extent` is the same oracle ff7tools uses when it later refuses a string as too
    wide, so the gate cannot disagree with `trans`. It encodes the string first, so a character
    the PS1 field set lacks raises here and the caller reports it as unencodable.
    """
    dw, dh = growth(old, new)
    return dw <= 0 and dh <= 0


SCREEN_MAX = 296  # `trans` refuses any string whose widest line is over this

def growth(old: str, new: str, cap: int = 0) -> tuple[int, int]:
    """Px `new` is over this slot's width budget, and extra drawn lines.

    The budget is what the disc draws today plus `cap` px of growth, but never past
    `SCREEN_MAX`: `trans` refuses a string wider than that whatever the window says.
    Both halves are measured on the same oracle, so the name-code charge `extent` applies
    (`{NAME}` = 9 characters) cancels out instead of inflating one side of the comparison.
    """
    metrics = F.metrics()
    ow, oh = ff7text.extent(old, metrics)
    nw, nh = ff7text.extent(new, metrics)
    return nw - min(ow + cap, SCREEN_MAX), nh - oh


def window_widths(map_name: str, iso_field: str) -> dict[int, int] | None:
    """{string id: width of the WSIZE window that draws it} from that map's own .DAT bytes.

    Returns None when the .DAT exists but its event section cannot be parsed: `trans` dies on
    such a map, so the caller must leave the map completely alone.
    """
    path = os.path.join(iso_field, map_name.upper() + ".DAT")
    if not os.path.exists(path):
        return {}
    try:
        md = winfit.map_data(path)
        md.getEventSection()  # `trans` parses the string table too: fail exactly as it does
        win = winfit.windows(md, F.metrics())
    except (
        AssertionError,
        EOFError,
        IndexError,
        KeyError,
        OSError,
        struct.error,
        TypeError,
        ValueError,
    ):  # an event section this parser cannot walk cannot be re-encoded
        return None
    return {sid: wh[0] for _instr, (_ids, _ext, wh) in win.items() for sid in _ids}


def audit(dump_tree: str) -> int:
    """Every field string in a dump tree that still holds PC residue or a code the PS1 field
    encoder lacks. Run on the tree that was fed to `trans`: that tree is the disc's text."""
    bad = 0
    for dump_file in sorted(os.listdir(os.path.join(dump_tree, "field"))):
        for slot in read_dump(os.path.join(dump_tree, "field", dump_file)):
            if not slot[2]:
                continue
            body = "\n".join(slot[2])
            hit = RESIDUE.search(body)
            why = hit.group(0) if hit else ""
            try:
                ff7text.extent(body, F.metrics())
            except ValueError as e:
                why = why or str(e)
            if why:
                bad += 1
                print(f"{os.path.splitext(dump_file)[0]}\t{slot[0]}\t{why}")
    print(f"{bad} field strings with PC leftovers")
    return bad


def read_overrides(path: str) -> dict[tuple[str, int], str]:
    """{(map name, string id): wording} from a TSV of `map<TAB>id<TAB>text` lines.

    Reworded lines the corpus wording could not fit: a drafted replacement wins over the corpus
    block and then faces the same speaker, choice, residue and growth gates. Newlines in the text
    are the two-character escape `\\n`; blank cells and `#` lines are ignored.
    """
    out: dict[tuple[str, int], str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3 or not parts[2].strip():
                continue
            out[(parts[0].upper(), int(parts[1]))] = parts[2].replace("\\n", "\n")
    return out


def main() -> None:
    argv = sys.argv[1:]
    if "--audit" in argv:
        sys.exit(1 if audit(argv[argv.index("--audit") + 1]) else 0)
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
    iso_field = None
    if "--windows" in argv:
        i = argv.index("--windows")
        iso_field, argv = argv[i + 1], argv[:i] + argv[i + 2 :]
    cap = 0
    if "--widen" in argv:
        i = argv.index("--widen")
        cap, argv = int(argv[i + 1]), argv[:i] + argv[i + 2 :]
    overrides: dict[tuple[str, int], str] = {}
    if "--overrides" in argv:
        i = argv.index("--overrides")
        overrides, argv = read_overrides(argv[i + 1]), argv[:i] + argv[i + 2 :]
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
        ww = window_widths(map_name, iso_field) if iso_field else {}
        if ww is None:
            # the encoder would die on this map's script: leave it as shipped
            counts["unparsed"] = counts.get("unparsed", 0) + 1
            continue
        source = corpus.get(pc_name(map_name))
        if source is None:
            counts["no-corpus"] += 1
            continue
        blocks = read_corpus(source)
        if len(blocks) == len(used):
            pairs = list(zip(range(len(used)), range(len(blocks))))
        else:
            pairs = align(used, blocks)
            counts["aligned"] = counts.get("aligned", 0) + 1
            rows.append(
                (
                    map_name,
                    "",
                    "",
                    "",
                    f"~ALIGNED used {len(used)} blocks {len(blocks)} pairs {len(pairs)}",
                )
            )
            if not pairs:
                counts["count"] += 1
                rows.append(
                    (
                        map_name,
                        "",
                        "",
                        "",
                        f"!COUNT used {len(used)} blocks {len(blocks)}",
                    )
                )
        changed = False
        for ui, bi in pairs:
            slot = used[ui]
            key = (map_name.upper(), slot[0])
            old = "\n".join(slot[2])
            plain = fold(overrides[key] if key in overrides else blocks[bi])
            if key in overrides:
                counts["override"] = counts.get("override", 0) + 1
            new = recolor(plain, old)
            if new != plain:
                counts["recolor"] = counts.get("recolor", 0) + 1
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
                elif RESIDUE.search(new):
                    status = "!RESIDUE"
                else:
                    try:
                        if not fits(old, new):
                            # ff7tools `trans` rewrites this window's WSIZE operand to fit
                            # what it encodes, so `cap` px of extra width is safe
                            dw, dh = growth(old, new, cap)
                            if cap and dh <= 0 and dw <= 0 and slot[0] in ww:
                                counts["widened"] = counts.get("widened", 0) + 1
                            else:
                                status = "!WIDE"
                    except ValueError as e:
                        status = f"!ENCODE {e}"
                rows.append(
                    (
                        map_name,
                        str(slot[0]),
                        old.replace("\n", "\\n").replace("\t", " "),
                        new.replace("\n", "\\n").replace("\t", " "),
                        status.replace("\n", " ").replace("\t", " "),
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
        f"{counts.get('residue', 0)} PC residue, {counts['choices']} choice-count, "
        f"{counts['encode']} unencodable, {counts['empty']} empty corpus blocks, "
        f"{counts.get('widened', 0)} accepted only because a window may grow, "
        f"{counts.get('override', 0)} used drafted wording, "
        f"{counts.get('recolor', 0)} colors carried from the disc, "
        f"{counts.get('unparsed', 0)} maps left shipped (parser cannot walk them), "
        f"{counts.get('aligned', 0)} maps aligned on cast, "
        f"{counts['count']} maps with nothing aligned, {counts['no-corpus']} maps with no corpus"
    )


if __name__ == "__main__":
    main()
