"""tools/check_release.py: the published tables must match the artifacts on disk."""

import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import check_release as C

IMAGE = "archeology_ctb_chicago_color/Final Fantasy 7 (SAC)[Disc 1].bin"
DELTA = "dist/sac-ctb-chicago-color-disc1.xdelta"


def digest(path, algo):
    return hashlib.new(algo, open(path, "rb").read()).hexdigest()


def artifacts(tmp):
    """One fake image and one fake delta, at the paths the checker globs."""
    (tmp / "archeology_ctb_chicago_color").mkdir()
    (tmp / "dist").mkdir()
    (tmp / IMAGE).write_bytes(b"disc one")
    (tmp / DELTA).write_bytes(b"delta one")


def claims(tmp):
    """README rows stating the true size and digest of each artifact."""
    artifacts(tmp)
    return "\n".join([
        f"| 1 | {os.path.getsize(tmp / IMAGE):,} | `{digest(str(tmp / IMAGE), 'sha1')}` |",
        f"| 1 | {os.path.getsize(tmp / DELTA):,} | `{digest(str(tmp / DELTA), 'sha256')}` |",
    ])


def test_matching_claims_pass(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "README.md").write_text(claims(tmp_path), encoding="utf-8")
    assert C.main([]) == 0


def test_stale_size_is_reported(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    body = claims(tmp_path).replace(
        f"| 1 | {os.path.getsize(tmp_path / IMAGE):,} |", "| 1 | 9,999,999 |")
    (tmp_path / "README.md").write_text(body, encoding="utf-8")
    assert C.main([]) == 1
    assert f"{IMAGE} size" in capsys.readouterr().out


def test_stale_digest_is_reported(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    body = claims(tmp_path).replace(digest(str(tmp_path / DELTA), "sha256"), "0" * 64)
    (tmp_path / "README.md").write_text(body, encoding="utf-8")
    assert C.main([]) == 1
    assert f"{DELTA} sha256" in capsys.readouterr().out


def test_unbuilt_checkout_skips_unless_verifying(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "README.md").write_text("# nothing shipped here\n", encoding="utf-8")
    assert C.main([]) == 0  # the hook runs this on docs-only commits, in any clone
    assert C.main(["--roundtrip"]) == 1  # asked to verify, but nothing is built
    assert "SKIP: no images" in capsys.readouterr().out
