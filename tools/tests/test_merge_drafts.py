"""Tests for tools/merge_drafts.py (drafted chunks into one overrides table)."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import merge_drafts as M

QUEUE = "jworld9\t7\t{CLOUD} old disc line\t{CLOUD} too wide a rewrite\t!WIDE\n" \
        "jworld9\t9\tsunken grotto label\tsunken grotto name\t!WIDE\n"
GOOD = "jworld9\t7\t{CLOUD} short line\\nsecond page\n"
OTHER = "jworld9\t9\tSunken Grotto\n"


def write(tmp_path: Path, name: str, text: str) -> str:
    """Write `text` to `name` under `tmp_path` and return its path."""
    path = os.path.join(str(tmp_path), name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def test_draft_rows_merge_in_id_order(tmp_path: Path) -> None:
    queue = write(tmp_path, "queue.tsv", QUEUE)
    first = write(tmp_path, "a.tsv", OTHER)
    second = write(tmp_path, "b.tsv", GOOD)
    lines, replaced, problems, uncovered = M.merge(queue, [first, second])
    assert replaced == []
    assert problems == []
    assert lines == ["jworld9\t7\t{CLOUD} short line\\nsecond page", "jworld9\t9\tSunken Grotto"]
    assert uncovered == 0


def test_a_later_file_re_drafts_a_slot_it_already_covers(tmp_path: Path) -> None:
    queue = write(tmp_path, "queue.tsv", QUEUE)
    first = write(tmp_path, "a.tsv", "jworld9\t7\tthe chunk could not fit this\n")
    second = write(tmp_path, "b.tsv", GOOD)
    lines, replaced, problems, _ = M.merge(queue, [first, second])
    assert problems == []
    assert replaced == [f"{second}: jworld9 7 REPLACES an earlier draft for this slot"]
    assert lines == ["jworld9\t7\t{CLOUD} short line\\nsecond page"]


def test_a_row_outside_the_queue_is_rejected(tmp_path: Path) -> None:
    queue = write(tmp_path, "queue.tsv", QUEUE)
    draft = write(tmp_path, "a.tsv", "jworld9\t8\tnot queued\n")
    _, _, problems, uncovered = M.merge(queue, [draft])
    assert problems == [f"{draft}: jworld9 8 NOT IN QUEUE"]
    assert uncovered == 2


def test_wording_that_breaks_the_format_is_rejected(tmp_path: Path) -> None:
    queue = write(tmp_path, "queue.tsv", QUEUE)
    draft = write(tmp_path, "a.tsv", "jworld9\t7\t{CLOUD unbalanced\njworld9\t9\t\n")
    _, _, problems, _ = M.merge(queue, [draft])
    assert problems == [f"{draft}: jworld9 7 UNBALANCED control code",
                        f"{draft}: jworld9 9 MALFORMED row"]


def test_main_writes_the_table_and_reports_coverage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue = write(tmp_path, "queue.tsv", QUEUE)
    draft = write(tmp_path, "a.tsv", GOOD)
    out = os.path.join(str(tmp_path), "overrides.tsv")
    monkeypatch.setattr(sys, "argv", ["merge_drafts.py", queue, out, draft])
    assert M.main() == 0
    with open(out, encoding="utf-8") as handle:
        assert handle.read() == "jworld9\t7\t{CLOUD} short line\\nsecond page\n"
