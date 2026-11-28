r"""Merge drafted field wording into one overrides table for the build.

usage: python3 -X utf8 tools/merge_drafts.py QUEUE.tsv OUT.tsv DRAFT.tsv [DRAFT.tsv ...]

QUEUE is a `r07_field.py --report` TSV (map, id, disc wording, rejected wording, status); each DRAFT
file is in the overrides format (map, id, wording, newlines as the two-character escape). Every
drafted row is checked before it is written: its map/id must be a queue row and its wording must
survive the overrides format. A slot drafted by two files keeps the wording of the file given later,
which is how a fix-up chunk replaces rows its chunk could not settle; each replacement is printed.
Queue rows with no draft keep the disc's wording and are counted in the summary. Exit 0 when the
merged table is usable, 1 when a drafted row had to be rejected, 2 on a usage error.
"""

import sys

USAGE = "usage: merge_drafts.py QUEUE.tsv OUT.tsv DRAFT.tsv [DRAFT.tsv ...]"


def read_rows(path: str) -> list[list[str]]:
    """Read a TSV, skipping blank lines and a `map` header.

    Args:
        path: TSV file to read.

    Returns:
        One list of cells per non-empty row with at least two cells.

    Raises:
        OSError: If `path` cannot be opened.
    """
    with open(path, encoding="utf-8") as handle:
        return [
            row
            for row in (line.rstrip("\n").split("\t") for line in handle)
            if len(row) >= 2 and row[0] not in ("", "map")
        ]


def merge(queue_path: str, draft_paths: list[str]) -> tuple[list[str], list[str], list[str], int]:
    """Collect the drafted wording for the queue's rows, rejecting unusable rows.

    Args:
        queue_path: `--report` TSV whose map/id pairs may be overridden.
        draft_paths: overrides-format TSVs written by the drafting workers, earlier first.

    Returns:
        (merged TSV lines, notes for slots a later file replaced, one line per rejected row, count
        of queue rows no draft covers).
    """
    queue = {(row[0].upper(), int(row[1])) for row in read_rows(queue_path)}
    merged: dict[tuple[str, int], tuple[str, str]] = {}
    replaced: list[str] = []
    problems: list[str] = []
    for path in draft_paths:
        for row in read_rows(path):
            where = f"{path}: {row[0]} {row[1]}"
            wording = row[2] if len(row) > 2 else ""
            if not wording.strip():
                problems.append(f"{where} MALFORMED row")
                continue
            if any(ch in wording for ch in ("\n", "\r", "\t")):
                problems.append(f"{where} RAW LINE BREAK OR TAB in wording")
                continue
            if wording.count("{") != wording.count("}"):
                problems.append(f"{where} UNBALANCED control code")
                continue
            try:
                sid = int(row[1])
            except ValueError:
                problems.append(f"{where} ID is not a number")
                continue
            key = (row[0].upper(), sid)
            if key in merged:
                replaced.append(f"{where} REPLACES an earlier draft for this slot")
            elif key not in queue:
                problems.append(f"{where} NOT IN QUEUE")
                continue
            merged[key] = (row[0], wording)
    lines = [f"{name}\t{sid}\t{merged[(map_name, sid)][1]}"
             for (map_name, sid), (name, _) in sorted(merged.items())]
    return lines, replaced, problems, len(queue) - len(merged)


def main() -> int:
    """Write the merged overrides table; return 1 when any drafted row was rejected."""
    if len(sys.argv) < 4:
        print(USAGE)
        return 2
    queue_path, out_path, *draft_paths = sys.argv[1:]
    lines, replaced, problems, uncovered = merge(queue_path, list(draft_paths))
    for note in replaced:
        print(note)
    for problem in problems:
        print(problem)
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in lines))
    print(f"{len(lines)} rows merged, {len(replaced)} slots re-drafted, {len(problems)} rejected, "
          f"{uncovered} queue rows keep the disc's wording")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
