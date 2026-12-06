"""Tests for tools/colorport.py (R06g -> SAC color porting)."""

import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import colorport as C


def dump(blocks: list) -> str:
    """Render ff7tools dump text from [(header, body_lines)]."""
    return "".join(h + "\n" + ("\n".join(b) + "\n" if b else "") for h, b in blocks)


def test_speaker_label_line_gets_colored() -> None:
    new, notes = C.colorize(
        ["{AERITH}", "“Hey!”"], ["{YELLOW}{AERITH}{WHITE}", "“Hojo!”"]
    )
    assert new == ["{YELLOW}{AERITH}{WHITE}", "“Hey!”"]
    assert notes == ["label YELLOW"]


def test_partial_leading_span_is_not_treated_as_label() -> None:
    new, notes = C.colorize(
        ["Obtained the Underwater materia!"],
        ["{PURPLE}Ó{WHITE}   Obtained {PURPLE}Aqualung{WHITE} materia!"],
    )
    assert new is None
    assert all(n.startswith("skip inline") for n in notes)


def test_item_name_inside_a_line_gets_colored() -> None:
    new, notes = C.colorize(["Obtained an Ether!"], ["   Obtained {BLUE}Ether{WHITE}!"])
    assert new == ["Obtained an {BLUE}Ether{WHITE}!"]
    assert notes == ["inline BLUE 'Ether'"]


def test_already_colored_text_is_left_alone() -> None:
    body = ["{PURPLE}[SAVE]{WHITE} to save your game."]
    new, notes = C.colorize(body, ["{PURPLE}SAVE{WHITE} to save your game."])
    assert new is None
    assert "already colored" in " ".join(notes)


def test_ambiguous_word_is_not_colored() -> None:
    new, notes = C.colorize(["Save the Save point."], ["{PURPLE}Save{WHITE} once more"])
    assert new is None
    assert "(2 hits)" in " ".join(notes)


def test_speech_first_line_is_not_colored_as_label() -> None:
    new, notes = C.colorize(["“Where are you going?”"], ["{YELLOW}Wait for me!{WHITE}"])
    assert new is None
    assert notes[0].startswith("skip inline")


def test_matching_pairs_by_content_not_order() -> None:
    sac = [(0, ["Obtained an Oversoul!"]), (1, ["Obtained the Apocalypse!"])]
    pairs = C.match_group(sac, [(0, ["Obtained {BLUE}Apocalypse{WHITE}!"])])
    assert [ai for ai, _, _ in pairs] == [1]


def test_matching_drops_unrelated_content() -> None:
    sac = [(0, ["The train leaves at noon."])]
    assert C.match_group(sac, [(0, ["{YELLOW}My name is Typhon{WHITE}"])]) == []


def test_each_side_used_once() -> None:
    sac = [(0, ["Obtained an Ether!"])]
    r06g = [
        (0, ["Obtained {BLUE}Ether{WHITE}!"]),
        (1, ["Obtained {BLUE}Ether{WHITE}!"]),
    ]
    assert len(C.match_group(sac, r06g)) == 1


def test_port_tree_writes_only_changed_maps(tmp_path) -> None:
    sac, r06g, out = (tmp_path / name for name in ("sac", "r06g", "out"))
    (sac / "field").mkdir(parents=True)
    (r06g / "field").mkdir(parents=True)
    (sac / "field" / "a.txt").write_text(
        dump([("▶ 0 (x talk)", ["Hojo"])]), encoding="utf-8"
    )
    (sac / "field" / "b.txt").write_text(
        dump([("▶ 0 (y talk)", ["Cloud"])]), encoding="utf-8"
    )
    (r06g / "field" / "a.txt").write_text(
        dump([("▶ 0 (x talk)", ["{YELLOW}Hojo{WHITE}"])]), encoding="utf-8"
    )
    (r06g / "field" / "b.txt").write_text(
        dump([("▶ 0 (y talk)", ["{YELLOW}Cloud{WHITE}"])]), encoding="utf-8"
    )

    nmap = C.port_tree(str(sac / "field"), str(r06g / "field"), str(out), io.StringIO())

    assert nmap == 2
    assert sorted(os.listdir(str(out))) == ["a.txt", "b.txt"]
    with open(out / "a.txt", encoding="utf-8") as f:
        assert f.read() == dump([("▶ 0 (x talk)", ["{YELLOW}Hojo{WHITE}"])])


def test_leftover_pairs_by_label_across_maps(tmp_path) -> None:
    sac, r06g, out = (tmp_path / name for name in ("sac", "r06g", "out"))
    sac.mkdir(); r06g.mkdir()
    (sac / "a.txt").write_text(
        dump([("▶ 4 (cait action 7)", ["{CAIT SITH}", "Wait! I won't run."])]),
        encoding="utf-8",
    )
    (sac / "b.txt").write_text(dump([("▶ 0 (map name)", ["Town"])]), encoding="utf-8")
    (r06g / "a.txt").write_text(dump([("▶ 0 (map name)", ["Town"])]), encoding="utf-8")
    (r06g / "b.txt").write_text(
        dump([("▶ 2 (cait action 7)", ["{YELLOW}{CAIT SITH}{WHITE}", "Wait! I won't run."])]),
        encoding="utf-8",
    )

    nmap = C.port_tree(str(sac), str(r06g), str(out), io.StringIO())

    assert nmap == 1
    assert sorted(os.listdir(str(out))) == ["a.txt"]
    with open(out / "a.txt", encoding="utf-8") as f:
        assert f.read() == dump(
            [("▶ 4 (cait action 7)", ["{YELLOW}{CAIT SITH}{WHITE}", "Wait! I won't run."])]
        )


def test_lone_code_falls_back_to_same_map_content(tmp_path) -> None:
    sac, r06g, out = (tmp_path / name for name in ("sac", "r06g", "out"))
    sac.mkdir(); r06g.mkdir()
    (sac / "a.txt").write_text(
        dump([("▶ 12 (tifa action 25)", ["{TIFA}", "Not even a goodbye?"])]), encoding="utf-8"
    )
    (r06g / "a.txt").write_text(
        dump([("▶ 3 (tifa action 23)", ["{YELLOW}{TIFA}{WHITE}", "Not even a goodbye?"])]),
        encoding="utf-8",
    )

    nmap = C.port_tree(str(sac), str(r06g), str(out), io.StringIO())

    assert nmap == 1
    with open(out / "a.txt", encoding="utf-8") as f:
        assert f.read() == dump(
            [("▶ 12 (tifa action 25)", ["{YELLOW}{TIFA}{WHITE}", "Not even a goodbye?"])]
        )


def test_prose_leftover_gets_no_same_map_fallback(tmp_path) -> None:
    sac, r06g, out = (tmp_path / name for name in ("sac", "r06g", "out"))
    sac.mkdir(); r06g.mkdir()
    (sac / "a.txt").write_text(
        dump([("▶ 0 (odd label)", ["The train leaves at noon."])]), encoding="utf-8"
    )
    (r06g / "a.txt").write_text(
        dump([("▶ 0 (other label)", ["{YELLOW}My name is Typhon.{WHITE}"])]), encoding="utf-8"
    )

    nmap = C.port_tree(str(sac), str(r06g), str(out), io.StringIO())

    assert nmap == 0
    assert not any(out.iterdir())


def test_duplicate_conversation_in_two_maps_both_get_colored(tmp_path) -> None:
    sac, r06g, out = (tmp_path / name for name in ("sac", "r06g", "out"))
    sac.mkdir(); r06g.mkdir()
    conv = ("{CAIT SITH}", "Yes, I was a spy.")
    (sac / "a.txt").write_text(dump([("▶ 4 (cait action 7)", list(conv))]), encoding="utf-8")
    (sac / "b.txt").write_text(dump([("▶ 4 (cait action 7)", list(conv))]), encoding="utf-8")
    (r06g / "a.txt").write_text(dump([("▶ 0 (map name)", ["Town"])]), encoding="utf-8")
    (r06g / "b.txt").write_text(
        dump([("▶ 4 (cait action 7)", ["{YELLOW}{CAIT SITH}{WHITE}", "Yes, I was a spy."])]),
        encoding="utf-8",
    )

    nmap = C.port_tree(str(sac), str(r06g), str(out), io.StringIO())

    assert nmap == 2
    colored = dump([("▶ 4 (cait action 7)", ["{YELLOW}{CAIT SITH}{WHITE}", "Yes, I was a spy."])])
    for fn in ("a.txt", "b.txt"):
        with open(out / fn, encoding="utf-8") as f:
            assert f.read() == colored
