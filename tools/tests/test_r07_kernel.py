"""Tests for tools/r07_kernel.py: alignment, the fit veto, REWRITES, no party names."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import r07_kernel as K

from psxkit import text

HELP = "kernel/accessory_help.txt"
NAMES = "kernel/accessory.txt"
WIDE_WORD = "AntarcticaWandOfInfinitePowerAntarcticaWandOfInfinitePowerAntarctica"

# Disc wording the drawing box is calibrated from. The accessory tables are the two the
# synthetic corpus feeds; the party names keep the disc's spellings, so a test can prove
# the tool leaves them alone.
ACCESSORY_NAMES = ["Circlet", "Power Wrist", "Talisman", "Ancile"]
ACCESSORY_HELP = [
    "Provides immunity to Poison, Sadness and Frog.",
    "Adds 5 to Magic at maximum level.",
    "Nullifies Fire and Lightning damage.",
    "Absorbs MP from damage made with paired magic.",
]
PARTY = ["Cloud", "Barret", "Choddy", "Red XIII", "Caith Sith", "Vincent", "Ashley"]


def build(tmp_path):
    """A corpus dir with the two accessory sections and a dump tree they land in.

    There is deliberately no `Kernel.txt`: the tool must not need the party-name corpus
    now that its name table is only read, never written. The corpus blocks start two
    entries later than the dump tables they fill, so an aligned dump index sits two below
    the index of the same entry inside the block.
    """
    tree = tmp_path / "dump"
    disc = {rel: ["Disc slot zero", "Disc slot one"] for rel in K.LINES}
    disc[NAMES] = ACCESSORY_NAMES
    disc[HELP] = ACCESSORY_HELP
    disc[K.NAMES_FILE] = PARTY
    for rel, lines in disc.items():
        path = os.path.join(tree, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        text.write_dump(path, lines)

    text_dir = tmp_path / "text"
    text_dir.mkdir()
    blocks = {
        "# Accessory names": ["", "", "Circlet", "Power Wrist", "Amulet", "Ancile"],
        "# Accessory descriptions": [
            "",
            "",
            "Immunity to Paralysis/Petrification/Gradual Petrif.",
            WIDE_WORD,
            "",
            "",
        ],
    }
    body = "\n".join("\n".join([h] + lines) for h, lines in blocks.items()) + "\n"
    (text_dir / "Kernel2.txt").write_text(body, encoding="utf-8", newline="\n")
    return str(text_dir), str(tree)


def run(tmp_path, monkeypatch, capsys, write: bool) -> tuple[list[list[str]], str, str]:
    text_dir, tree = build(tmp_path)
    argv = ["r07_kernel.py", text_dir, tree, "--report", str(tmp_path / "report.tsv")]
    if write:
        argv.append("--write")
    monkeypatch.setattr(sys, "argv", argv)
    K.main()
    out = capsys.readouterr().out
    rows = [line.split("\t") for line in out.splitlines() if line.count("\t") == 4]
    return rows, out, tree


def pick(rows: list[list[str]], rel: str, slot: str) -> list[str]:
    """The one reported row for `rel` at dump slot `slot`."""
    return next(r for r in rows if r[0] == rel and r[1] == slot)


def test_rewrite_lands_on_the_aligned_row(tmp_path, monkeypatch, capsys) -> None:
    """REWRITES keys are matched by content, so one lands on its own aligned row."""
    rows, out, _ = run(tmp_path, monkeypatch, capsys, write=False)
    row = pick(rows, HELP, "0")
    assert row[2] == ACCESSORY_HELP[0]
    assert row[3] == K.REWRITES["Immunity to Paralysis/Petrification/Gradual Petrif."]
    assert "rewritten to fit" in row[4]
    assert "corpus strings rewritten to fit their box" in out


def test_offset_comes_from_the_names_table(tmp_path, monkeypatch, capsys) -> None:
    """Corpus block entry 4 fills dump slot 2 - the block is not counted from its top."""
    rows, _, _ = run(tmp_path, monkeypatch, capsys, write=False)
    row = pick(rows, NAMES, "2")
    assert row[2:4] == ["Talisman", "Amulet"]


def test_unbreakable_word_is_vetoed_and_keeps_the_disc_wording(
    tmp_path, monkeypatch, capsys
) -> None:
    """A token wider than any box the disc proves is vetoed and never written."""
    rows, _, tree = run(tmp_path, monkeypatch, capsys, write=True)
    row = pick(rows, HELP, "1")
    assert row[2] == ACCESSORY_HELP[1]
    assert row[3] == WIDE_WORD
    assert row[4].startswith("!WIDE WORD")
    assert text.read_dump(os.path.join(tree, HELP))[1] == ACCESSORY_HELP[1]


def test_party_name_table_is_never_written(tmp_path, monkeypatch, capsys) -> None:
    """No report row touches the name table, and its disc spellings survive `--write`."""
    rows, _, tree = run(tmp_path, monkeypatch, capsys, write=True)
    assert not [r for r in rows if K.NAMES_FILE in r[0]]
    assert text.read_dump(os.path.join(tree, K.NAMES_FILE)) == PARTY
