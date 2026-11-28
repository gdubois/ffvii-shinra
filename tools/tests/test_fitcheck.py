"""Tests for tools/fitcheck.py (drafted field wording checked against the build's gate)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fitcheck as M


def test_a_wider_draft_is_only_accepted_when_the_window_may_grow() -> None:
    old = "one two three"
    new = "one two three four five"
    dw = M.verdict(old, new, 0, True)[1]
    assert dw > 0
    assert M.verdict(old, new, 0, True)[0] == "WIDE"  # no growth allowed
    assert M.verdict(old, new, dw, True)[0] == ""  # the box grows by exactly that
    assert M.verdict(old, new, dw, False)[0] == "WIDE"  # no WSIZE window to grow


def test_a_draft_that_moves_the_speaker_is_vetoed() -> None:
    assert M.verdict("{CLOUD} hi", "{TIFA} hey", 32, True)[0] == "SPEAKER"


def test_a_draft_with_a_different_choice_count_is_vetoed() -> None:
    assert M.verdict("{CHOICE} yes", "yes", 32, True)[0] == "CHOICES"


def test_pc_name_leftovers_are_vetoed() -> None:
    assert M.verdict("talk to him", "talk to Aeris", 32, True)[0].startswith("RESIDUE")


def test_a_character_the_field_set_lacks_reports_as_unencodable() -> None:
    assert M.verdict("ok", "{RUFUS}", 32, True)[0].startswith("ENCODE")


def test_draft_wording_is_measured_after_the_build_folds_it() -> None:
    # Reunion's `Shin-Ra` is wider than the disc's `Shinra`, which is the spelling that encodes
    assert M.verdict("Shinra Bldg.", "Shin-Ra Bldg.", 0, True)[0] == ""
