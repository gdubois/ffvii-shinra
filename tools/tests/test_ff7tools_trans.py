"""Tests for the vendored ff7tools patch in tools/ff7tools/trans."""

import os
import struct
import sys

import pytest

SRC = os.path.join(os.path.dirname(__file__), "..", "ff7tools", "trans")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ff7tools"))
ff7 = pytest.importorskip("ff7")  # tools/ff7tools is fetched, not committed (README "Inputs you supply")


def probe():
    """The field-map skip probe lifted out of `trans`.

    `trans` is a top-level script (its body runs a whole-disc build), so it cannot be imported;
    the function is compiled straight out of the shipped file text instead.
    """
    with open(SRC, encoding="utf-8") as f:
        text = f.read()
    start = text.index("def canTranslateFieldMap")
    end = text.index("\n\n\n", start)
    namespace = {"os": os, "struct": struct, "ff7": ff7}
    exec(compile(text[start:end], SRC, "exec"), namespace)  # noqa: S102 - our own file text
    return namespace["canTranslateFieldMap"]


def test_a_map_with_an_unwalkable_event_section_is_reported_untranslatable(
    tmp_path,
) -> None:
    (tmp_path / "BAD.DAT").write_bytes(b"\x00" * 64)
    assert probe()(str(tmp_path), "", "BAD.DAT") is False
