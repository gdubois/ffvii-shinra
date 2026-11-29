"""Tests for tools/r07_field.py (R07 field wording into an ff7tools dump tree)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import r07_field as M


def test_pc_name_moves_a_leading_digit_after_the_letter_prefix() -> None:
    assert M.pc_name("5MIN1_2") == "min51_2"
    assert M.pc_name("4sbwy_1") == "sbwy4_1"
    assert M.pc_name("nvmin1_1") == "nvmin1_1"


def test_read_dump_keeps_every_slot_including_the_blanked_ones(tmp_path) -> None:
    path = tmp_path / "map.txt"
    path.write_text(
        "▶ 0 (map name)\nHouse,2F\n▶ 1 (unused)\n▶ 2 (CLINE action 4)\n"
        "{YELLOW}{CLOUD}{WHITE}\n“…”\n",
        encoding="utf-8",
    )
    slots = M.read_dump(str(path))
    assert [s[0] for s in slots] == [0, 1, 2]
    assert slots[1][2] == []
    assert slots[2][2] == ["{YELLOW}{CLOUD}{WHITE}", "“…”"]


def test_write_dump_preserves_the_slot_count_and_headers(tmp_path) -> None:
    path = tmp_path / "map.txt"
    path.write_text(
        "▶ 0 (map name)\nHouse,2F\n▶ 1 (unused)\n▶ 2 (CLINE action 4)\nold\n",
        encoding="utf-8",
    )
    slots = M.read_dump(str(path))
    slots[2][2][:] = ["new", "lines"]
    M.write_dump(str(path), slots)
    again = M.read_dump(str(path))
    assert [s[0] for s in again] == [0, 1, 2]
    assert again[0][1] == "map name" and again[2][1] == "CLINE action 4"
    assert again[2][2] == ["new", "lines"]
    assert not (tmp_path / "map.txt.orig").exists()


def test_read_corpus_strips_pc_annotations_and_the_trailing_separator(tmp_path) -> None:
    path = tmp_path / "0001_map.txt"
    path.write_text(
        "\ufeffHouse,2F\n------------------------------\n#cy 8\n"
        "#xy 24 30\n“one”{NEW}\n“two”\n------------------------------\nlast\n"
        "------------------------------\n",
        encoding="utf-8",
        newline="\r\n",
    )
    assert M.read_corpus(str(path)) == ["House,2F", "“one”{NEW}\n“two”", "last"]


def test_fits_uses_the_disc_string_as_the_budget() -> None:
    assert M.fits("a long line here", "brief")
    assert not M.fits("short", "a much much much longer line of field text")
    assert not M.fits("one line", "two\nlines")


def test_speaker_reads_the_name_code_on_the_first_drawn_line() -> None:
    assert M.speaker("{YELLOW}{TIFA}{WHITE}\n“Hi”") == "{TIFA}"
    assert M.speaker("“No speaker here”") == ""
    assert M.speaker("{NEW}{BARRET}") == "{BARRET}"


@pytest.fixture
def trees(tmp_path):
    """A two-map dump tree and the corpus that feeds it.

    `alpha` aligns (2 used slots, 2 blocks); `beta` does not (2 used slots, 3 blocks) and must
    be left completely alone.
    """
    dump = tmp_path / "dump"
    (dump / "field").mkdir(parents=True)
    (dump / "kernel").mkdir()
    (dump / "kernel" / "init_name.txt").write_text(
        "Cloud\nCait Sith\n", encoding="utf-8"
    )
    (dump / "field" / "alpha.txt").write_text(
        "▶ 0 (map name)\nHouse,2F\n▶ 1 (unused)\n▶ 2 (CLINE talk)\n"
        "{YELLOW}{CLOUD}{WHITE}\n“Old line.”\n",
        encoding="utf-8",
    )
    (dump / "field" / "beta.txt").write_text(
        "▶ 0 (map name)\nTrain\n▶ 1 (TIFA talk)\n“Old two.”\n", encoding="utf-8"
    )
    text = tmp_path / "text" / "Field"
    text.mkdir(parents=True)
    (text / "0001_alpha.txt").write_text(
        "2F House\n------------------------------\n"
        "{YELLOW}{CLOUD}{WHITE}\n“New line.”\n------------------------------\n",
        encoding="utf-8",
        newline="\r\n",
    )
    (text / "0002_beta.txt").write_text(
        "Train\n------------------------------\n#xy 10 10\n“x”\n"
        "------------------------------\n“y”\n------------------------------\n",
        encoding="utf-8",
    )
    return str(text.parent), str(dump)


def test_main_ports_a_scene_aligned_on_cast(trees, monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["r07_field.py", trees[0], trees[1], "--write"])
    M.main()
    alpha = M.read_dump(os.path.join(trees[1], "field", "alpha.txt"))
    assert alpha[0][2] == ["2F House"]
    assert alpha[2][2] == ["{YELLOW}{CLOUD}{WHITE}", "“New line.”"]
    assert [s[0] for s in alpha] == [0, 1, 2]  # the blanked slot is still there
    beta = M.read_dump(os.path.join(trees[1], "field", "beta.txt"))
    assert beta[1][2] == [
        "“x”"
    ]  # paired on cast; the extra “y” has no instruction to show it
    assert "1 maps aligned on cast" in capsys.readouterr().out


def test_main_vetoes_a_block_whose_speaker_moved(trees, monkeypatch, capsys) -> None:
    src = os.path.join(trees[0], "Field", "0001_alpha.txt")
    with open(src, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "2F House\n------------------------------\n"
            "{YELLOW}{TIFA}{WHITE}\n“Wrong mouth.”\n------------------------------\n"
        )
    monkeypatch.setattr(sys, "argv", ["r07_field.py", trees[0], trees[1], "--write"])
    M.main()
    assert "1 speaker mismatch" in capsys.readouterr().out
    alpha = M.read_dump(os.path.join(trees[1], "field", "alpha.txt"))
    assert alpha[2][2] == ["{YELLOW}{CLOUD}{WHITE}", "“Old line.”"]


def test_main_vetoes_a_block_the_window_cannot_draw(trees, monkeypatch, capsys) -> None:
    src = os.path.join(trees[0], "Field", "0001_alpha.txt")
    with open(src, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "2F House\n------------------------------\n"
            "{YELLOW}{CLOUD}{WHITE}\n"
            "“A field line far too wide for the window this slot draws today.”\n"
            "------------------------------\n"
        )
    monkeypatch.setattr(sys, "argv", ["r07_field.py", trees[0], trees[1], "--write"])
    M.main()
    assert "1 too wide" in capsys.readouterr().out
    alpha = M.read_dump(os.path.join(trees[1], "field", "alpha.txt"))
    assert alpha[2][2] == ["{YELLOW}{CLOUD}{WHITE}", "“Old line.”"]


def test_main_vetoes_pc_residue(trees, monkeypatch, capsys) -> None:
    src = os.path.join(trees[0], "Field", "0001_alpha.txt")
    with open(src, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "2F House\n------------------------------\n"
            "{YELLOW}{CLOUD}{WHITE}\n"
            "“Press ESC to leave the menu.”\n"
            "------------------------------\n"
        )
    monkeypatch.setattr(sys, "argv", ["r07_field.py", trees[0], trees[1], "--write"])
    M.main()
    assert "1 PC residue" in capsys.readouterr().out
    alpha = M.read_dump(os.path.join(trees[1], "field", "alpha.txt"))
    assert alpha[2][2] == ["{YELLOW}{CLOUD}{WHITE}", "“Old line.”"]


def test_audit_finds_pc_residue_in_a_written_tree(trees, capsys) -> None:
    tree = os.path.join(trees[1], "field", "alpha.txt")
    slots = M.read_dump(tree)
    slots[2][2][:] = ["{YELLOW}{CLOUD}{WHITE}", "Press ESC to leave."]
    M.write_dump(tree, slots)
    assert M.audit(trees[1]) == 1
    assert "ESC" in capsys.readouterr().out


def test_alignment_drops_a_beat_the_ps1_script_has_no_room_for(
    trees, monkeypatch, capsys
) -> None:
    src = os.path.join(trees[0], "Field", "0001_alpha.txt")
    with open(src, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "2F House\n------------------------------\n"
            "{TIFA}\n“Extra beat.”\n------------------------------\n"
            "{YELLOW}{CLOUD}{WHITE}\n“New line.”\n------------------------------\n"
        )
    monkeypatch.setattr(sys, "argv", ["r07_field.py", trees[0], trees[1], "--write"])
    M.main()
    alpha = M.read_dump(os.path.join(trees[1], "field", "alpha.txt"))
    assert alpha[2][2] == [
        "{YELLOW}{CLOUD}{WHITE}",
        "“New line.”",
    ]  # Cloud's line still pairs
    with open(os.path.join(trees[1], "field", "alpha.txt"), encoding="utf-8") as f:
        assert "Extra beat" not in f.read()  # no instruction shows it
    assert (
        "2 maps aligned on cast" in capsys.readouterr().out
    )  # alpha and beta both realign


def test_fold_rewrites_non_canonical_names() -> None:
    assert M.fold("Leno and Aerith ran off") == "Reno and Aerith ran off"
    assert M.fold("the Ex-Soldier") == "the Ex-SOLDIER"
    assert M.fold("back to District 8") == "back to Sector 8"  # disc labels, key_item.txt
    assert M.fold("in Soldier, colour it") == "in SOLDIER, color it"
    assert M.fold("Godot and Varvadoss") == "Godo and Varvados"
    assert M.fold("Leno’s Cabin") == "Reno's Cabin"  # curly apostrophes are 1px wider than the disc's
    assert M.fold("Weaponsmith‘ Cabin") == "Weaponsmith' Cabin"


def test_the_old_aeris_spelling_never_ships() -> None:
    assert M.RESIDUE.search("Aeris smiled")  # docs/names.md: official is Aerith


def test_growth_reports_the_extra_width_and_lines_a_string_needs() -> None:
    dw, dh = M.growth("short", "a much much much longer line of field text")
    assert dw > 32 and dh == 0  # width-only: growing the window can rescue it
    dw, dh = M.growth("one line", "two\nlines")
    assert dh > 0 and dw < 0  # taller: only shorter wording helps


def test_no_window_growth_buys_a_string_wider_than_the_screen() -> None:
    # `trans` refuses any string whose widest line is over 296 px, whatever the window says
    assert M.growth("short line", "W" * 20, 500)[0] <= 0  # room to grow inside the screen
    assert M.growth("short line", "W" * 60, 500)[0] > 0  # past the screen edge


def test_window_widths_reports_none_for_an_unparsable_map(tmp_path) -> None:
    (tmp_path / "ODD.DAT").write_bytes(b"\x00" * 64)
    assert M.window_widths("odd", str(tmp_path)) is None


def test_main_leaves_an_unparsable_map_exactly_as_shipped(
    trees, tmp_path, monkeypatch, capsys
) -> None:
    field_dir = tmp_path / "field_dir"
    field_dir.mkdir()
    (field_dir / "ALPHA.DAT").write_bytes(b"\x00" * 64)
    monkeypatch.setattr(
        sys,
        "argv",
        ["r07_field.py", trees[0], trees[1], "--write", "--windows", str(field_dir)],
    )
    M.main()
    assert "1 maps left shipped (parser cannot walk them)" in capsys.readouterr().out
    with open(os.path.join(trees[1], "field", "alpha.txt"), encoding="utf-8") as f:
        assert "Old line." in f.read()


def test_read_overrides_maps_a_slot_to_drafted_wording(tmp_path) -> None:
    path = tmp_path / "ov.tsv"
    path.write_text("# drafted wording\nalpha\t2\tshort\nbeta\t1\t\n", encoding="utf-8")
    assert M.read_overrides(str(path)) == {("ALPHA", 2): "short"}


def test_main_writes_drafted_wording_the_corpus_line_could_not_fit(
    trees, tmp_path, monkeypatch, capsys
) -> None:
    src = os.path.join(trees[0], "Field", "0001_alpha.txt")
    with open(src, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "2F House\n------------------------------\n"
            "{YELLOW}{CLOUD}{WHITE}\n"
            "“A field line far too wide for the window this slot draws today.”\n"
            "------------------------------\n"
        )
    overrides = tmp_path / "ov.tsv"
    overrides.write_text(
        "alpha\t2\t{YELLOW}{CLOUD}{WHITE}\\n“Shorter.”\n", encoding="utf-8"
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["r07_field.py", trees[0], trees[1], "--write", "--overrides", str(overrides)],
    )
    M.main()
    assert "1 used drafted wording" in capsys.readouterr().out
    alpha = M.read_dump(os.path.join(trees[1], "field", "alpha.txt"))
    assert alpha[2][2] == ["{YELLOW}{CLOUD}{WHITE}", "“Shorter.”"]


def test_recolor_carries_the_disc_colors_onto_the_new_wording() -> None:
    assert (
        M.recolor("Obtained Ether!", "Obtained an {BLUE}Ether{WHITE}!")
        == "Obtained {BLUE}Ether{WHITE}!"
    )
    assert (
        M.recolor("Wedge\n\u201cThis way.\u201d", "{YELLOW}Wedge{WHITE}\n\u201cOver here.\u201d")
        == "{YELLOW}Wedge{WHITE}\n\u201cThis way.\u201d"
    )


def test_recolor_leaves_a_span_it_cannot_place_uncolored() -> None:
    assert M.recolor("The item is yours.", "You got a {BLUE}Mythril{WHITE}!") == "The item is yours."
    # twice in the new wording: wrapping one of them would be a guess
    assert M.recolor("Materia and Materia", "{YELLOW}Materia{WHITE} rules") == "Materia and Materia"


def test_recolor_does_not_color_wording_that_already_has_the_pair() -> None:
    assert M.recolor("{BLUE}Ether{WHITE}!", "Obtained an {BLUE}Ether{WHITE}!") == "{BLUE}Ether{WHITE}!"


def test_a_carried_color_does_not_move_the_width_gate() -> None:
    old = "Obtained an {BLUE}Mythril Sword{WHITE}!"
    assert M.growth(old, "Obtained {BLUE}Mythril{WHITE}!") == M.growth(old, "Obtained Mythril!")
