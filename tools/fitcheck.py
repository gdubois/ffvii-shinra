r"""Check drafted field wording against the exact gates `r07_field.py` applies.

The drafting queue rows (`work/draft/wide_*`, from a `--report` run) are strings the corpus
wording could not fit; a drafter rewrites them shorter. This tells the drafter whether the
rewrite clears the gate without running a build: same oracle (`ff7text.extent` on the disc's
own glyph metrics) measured against the wording in the dump tree that will be encoded, same
tolerance (`--widen`), same speaker/choice/residue checks.

usage: python3 -X utf8 tools/fitcheck.py QUEUE.tsv DRAFTS.tsv [--dumps TREE] [--widen 32] [--windows DIR]
QUEUE:  map, id, disc text, rejected wording, status   (the `--report` row format; map+id only)
DRAFTS: map, id, wording, newlines as the two-character escape \n  (the overrides format)
Drafted wording goes through the build's own `FOLD` before it is measured, so the gate judges the
text that will actually be encoded, not what the drafter typed.
Exit 0 only when every draft passes and every queue row has a draft.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r07_field as R


def unescape(text: str) -> str:
    return text.replace("\\n", "\n")


def rows(path: str) -> list[list[str]]:
    with open(path, encoding="utf-8") as f:
        return [
            r
            for r in (l.rstrip("\n").split("\t") for l in f)
            if len(r) >= 2 and r[0] != "map"
        ]


def verdict(old: str, new: str, cap: int, window: bool) -> tuple[str, int, int]:
    """`""` = the build would take this wording, else the veto name; also (px over the width budget, extra height px).

    `window` is whether the slot's own script sets a WSIZE window, which is what lets the
    build widen a box by `cap` px instead of vetoing it. Height moves in 16 px drawn lines.
    """
    new = R.fold(new)
    if R.speaker(old) != R.speaker(new):
        return "SPEAKER", 0, 0
    if len(R.CHOICE.findall(old)) != len(R.CHOICE.findall(new)):
        return "CHOICES", 0, 0
    hit = R.RESIDUE.search(new)
    if hit:
        return f"RESIDUE {hit.group(0)}", 0, 0
    try:
        dw, dh = R.growth(old, new, cap if window else 0)
    except ValueError as e:  # a character the PS1 field set lacks
        return f"ENCODE {e}", 0, 0
    if dh <= 0 and dw <= 0:
        return "", dw, dh  # fits as drawn, or `trans` grows this window
    return "WIDE", dw, dh


def main() -> int:
    argv = sys.argv[1:]
    cap, iso_field, dumps = 32, "work/rel_field_d1/FIELD", "work/color_dumps_d1"
    for flag in ("--widen", "--windows", "--dumps"):
        if flag in argv:
            i = argv.index(flag)
            if flag == "--widen":
                cap = int(argv[i + 1])
            elif flag == "--windows":
                iso_field = argv[i + 1]
            else:
                dumps = argv[i + 1]
            argv = argv[:i] + argv[i + 2 :]
    queue_path, drafts_path = argv
    queue = {(r[0].upper(), int(r[1])): r[0] for r in rows(queue_path)}
    slots: dict[str, dict[int, str]] = {}

    def current(map_name: str, sid: int) -> str | None:
        """The wording that dump tree holds in that slot today - the fit budget."""
        if map_name not in slots:
            path = os.path.join(dumps, "field", f"{map_name}.txt")
            slots[map_name] = (
                {}
                if not os.path.exists(path)
                else {s[0]: "\n".join(s[2]) for s in R.read_dump(path) if s[2]}
            )
        return slots[map_name].get(sid)

    wins: dict[str, dict[int, int] | None] = {}
    seen, fails = set(), 0
    for r in rows(drafts_path):
        map_name, sid = r[0], int(r[1])
        key, text = (map_name.upper(), sid), unescape(r[2] if len(r) > 2 else "")
        if key in seen:
            print(f"{map_name}\t{sid}\tDUP")
            fails += 1
            continue
        seen.add(key)
        if key not in queue:
            print(f"{map_name}\t{sid}\tNOT IN QUEUE")
            fails += 1
            continue
        old = current(map_name, sid)
        if old is None:
            print(f"{map_name}\t{sid}\tNO SLOT in {dumps}")
            fails += 1
            continue
        if text == old:
            print(f"{map_name}\t{sid}\tSAME (nothing fits; the disc keeps its line)")
            continue
        if map_name not in wins:
            wins[map_name] = R.window_widths(map_name, iso_field)
        ww = wins[map_name]
        why, dw, dh = verdict(old, text, cap, bool(ww and sid in ww))
        if ww is None and why == "WIDE":
            why = "UNPARSED map (trans cannot re-encode it)"
        note = f"+{dw}px {'+' if dh >= 0 else ''}{dh // 16} lines"
        if why:
            print(f"{map_name}\t{sid}\t{why} {note}")
            fails += 1
        else:
            print(f"{map_name}\t{sid}\tPASS {note}")
    for key, map_name in queue.items():
        if key not in seen:
            print(f"{map_name}\t{key[1]}\tNO DRAFT")
            fails += 1
    print(f"{len(queue) - fails} of {len(queue)} drafts accepted" if fails else f"all {len(queue)} accepted")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
