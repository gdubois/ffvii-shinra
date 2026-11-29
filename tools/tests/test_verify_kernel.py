"""Tests for tools/verify_kernel.py (kernel tables read out of a built disc)."""

import io
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ff7tools"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "psxkit"))
import verify_kernel as V

from psxkit import text

ff7 = pytest.importorskip("ff7")  # tools/ff7tools is fetched, not committed (README "Inputs you supply")

ACCESSORIES = ["Circlet", "Power Wrist", "Talisman", "Ancile"]
HELP = [
    "Provides immunity to Poison, Sadness and Frog.",
    "Adds 5 to Magic at maximum level.",
    "Nullifies Fire and Lightning damage.",
    "Absorbs MP from paired magic damage",
]

SLOTS = {fn: num for _i, num, _c, _d, fn in ff7.data.kernelStringData}


def synthetic_kernel(worded: dict[str, list[str]]) -> bytes:
    """A kernel archive holding every table ff7 knows about.

    `worded` gives the strings for the tables it names; the rest are blank slots, which is
    how an untouched table looks. Every table is padded to the disc's slot count, as the
    real ones are. Written through ff7's own archive writer, so the reader under test sees
    real on-disc framing.
    """
    arch = ff7.kernel.Archive.__new__(ff7.kernel.Archive)
    arch.name = V.KERNEL_MEMBER
    arch.fileList = []
    for index, num, compressed, _dir, fn in ff7.data.kernelStringData:
        rows = worded.get(fn, [""] * num)
        assert len(rows) <= num, f"{fn}: {len(rows)} strings for {num} slots"
        table = ff7.kernel.StringList()
        table.setStrings(rows + [""] * (num - len(rows)))
        member = ff7.kernel.ArchiveFile(9, index)
        member.setData(table.getData(compressed))
        arch.addFile(member)
    out = io.BytesIO()
    arch.writeToFile(out)
    return out.getvalue()


@pytest.fixture
def tree(tmp_path) -> str:
    """A dump tree whose accessory tables match `synthetic_kernel` below."""
    root = tmp_path / "dump" / "kernel"
    root.mkdir(parents=True)
    worded = {"accessory.txt": ACCESSORIES, "accessory_help.txt": HELP}
    for fn, slots in SLOTS.items():
        rows = worded.get(fn, [])
        text.write_dump(str(root / fn), rows + [""] * (slots - len(rows)))
    return str(tmp_path / "dump")


def make(worded: dict[str, list[str]]) -> dict[str, list[str]]:
    return V.kernel_tables(synthetic_kernel(worded))


def test_kernel_tables_round_trip_the_written_strings() -> None:
    tables = make({"accessory.txt": ACCESSORIES, "accessory_help.txt": HELP})
    assert tables["accessory.txt"][:4] == ACCESSORIES
    assert tables["accessory_help.txt"][:4] == HELP
    assert set(tables) == {fn for *_x, fn in ff7.data.kernelStringData}


def test_diff_tables_is_empty_when_the_image_says_what_the_tree_says(tree) -> None:
    tables = make({"accessory.txt": ACCESSORIES, "accessory_help.txt": HELP})
    assert V.diff_tables(tables, tree) == []


def test_diff_tables_reports_the_entry_that_disagrees(tree) -> None:
    moved = list(HELP)
    moved[2] = "Nullifies Fire damage"
    tables = make({"accessory.txt": ACCESSORIES, "accessory_help.txt": moved})
    assert V.diff_tables(tables, tree) == [
        ("accessory_help.txt", 2, "Nullifies Fire damage", HELP[2])
    ]


def test_diff_tables_reports_a_table_of_the_wrong_length(tree) -> None:
    """Extra lines in the tree are a length disagreement, not a shifted comparison."""
    root = os.path.join(tree, "kernel", "accessory_help.txt")
    text.write_dump(root, HELP + ["An extra line the disc does not hold"])
    tables = make({"accessory.txt": ACCESSORIES, "accessory_help.txt": HELP})
    assert V.diff_tables(tables, tree) == [
        ("accessory_help.txt", 4, "", "An extra line the disc does not hold"),
        (
            "accessory_help.txt",
            -1,
            f"{SLOTS['accessory_help.txt']} entries",
            "5 entries",
        ),
    ]
