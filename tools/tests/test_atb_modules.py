"""Tests for tools/atb_modules.py (ATB module vs retail engine diffing)."""

import gzip
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import atb_modules as M


def test_hunks_reports_maximal_differing_runs() -> None:
    assert M.hunks(b"abcXdYefgh", b"abcYdXefgh") == [(3, 1), (5, 1)]
    assert M.hunks(b"abc", b"abc") == []
    assert M.hunks(b"abc", b"xyz") == [(0, 3)]


def test_hunks_rejects_different_lengths() -> None:
    with pytest.raises(ValueError):
        M.hunks(b"abc", b"abcd")


def test_engine_strips_the_module_container_header() -> None:
    assert M.engine(b"12345678" + gzip.compress(b"engine bytes")) == b"engine bytes"


def test_classify_splits_identical_edited_and_missing() -> None:
    changed = [False] * 32
    for i in (2, 3, 6, 7, 8):
        changed[i] = True
    identical, edited, missing = M.classify(
        [(2, 2), (6, 1), (20, 3)], [(2, 2), (6, 3)], changed
    )
    assert identical == [(2, 2)]
    assert edited == [(6, 1)]
    assert missing == [(20, 3)]
