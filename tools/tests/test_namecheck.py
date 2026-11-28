"""Tests for tools/namecheck.py (drafted wording vs the spellings this disc prints)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import namecheck as M

DISC = """the Shinra Building
the mark of SOLDIER
Gast built Cait Sith
Dragon King Varvados
Godo seals his power
the LIMIT break
"""


def test_unknown_variants_of_disc_names_are_reported() -> None:
    found = dict(M.variants(DISC, "Kait Sith grins\npush the Limit button"))
    assert found["Kait"] == "Cait"
    assert found["Limit"] == "LIMIT"


def test_a_variant_the_build_already_folds_stays_quiet() -> None:
    assert M.variants(DISC, "the Shin-Ra tower\nGusto built it") == []


def test_ordinary_new_words_stay_quiet() -> None:
    assert M.variants(DISC, "nostalgic, isn't it, pal?") == []
