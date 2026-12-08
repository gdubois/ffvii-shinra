"""flow_check: the pause/flow verdict over consecutive QA shots."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))
import flow_check


def _png(tag: bytes) -> bytes:
    return b"\x89PNG\r\n\x1a\n" + tag


def test_identical_pair_is_paused(tmp_path):
    (tmp_path / "f000000.png").write_bytes(_png(b"a"))
    (tmp_path / "f000020.png").write_bytes(_png(b"a"))
    (tmp_path / "f000040.png").write_bytes(_png(b"a"))
    assert [v for _, _, v in flow_check.verdict(flow_check.shots(str(tmp_path)))] == [
        "PAUSED",
        "PAUSED",
    ]


def test_changed_pair_is_flow(tmp_path):
    (tmp_path / "f000000.png").write_bytes(_png(b"a"))
    (tmp_path / "f000020.png").write_bytes(_png(b"b"))
    assert [v for _, _, v in flow_check.verdict(flow_check.shots(str(tmp_path)))] == ["FLOW"]


def test_unrelated_files_ignored(tmp_path):
    (tmp_path / "f000000.png").write_bytes(_png(b"a"))
    (tmp_path / "f000020.png").write_bytes(_png(b"a"))
    (tmp_path / "final.png").write_bytes(_png(b"zzz"))
    assert len(flow_check.shots(str(tmp_path))) == 2