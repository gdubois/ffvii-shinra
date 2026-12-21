"""Unit tests for tools/qa/install_save.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))

import ff7save
import install_save
from test_ff7save import _build_save  # type: ignore[import-not-found]


def _block() -> bytes:
    """A self-consistent save padded out to one 8 KiB memcard block."""
    data = _build_save()
    return data + bytes(install_save.BLOCK_SIZE - len(data))


def test_install_block_preserves_header_and_other_blocks(tmp_path: Path) -> None:
    src = tmp_path / "src.mcr"
    dst = tmp_path / "card.mcd"
    src.write_bytes(_block())
    dst.write_bytes(b"H" * install_save.BLOCK_SIZE + b"X" * install_save.BLOCK_SIZE
                    + b"Y" * (install_save.CARD_SIZE - 2 * install_save.BLOCK_SIZE))
    install_save.install(src, dst, block=1)
    card = dst.read_bytes()
    assert card[:install_save.BLOCK_SIZE] == b"H" * install_save.BLOCK_SIZE
    assert card[2 * install_save.BLOCK_SIZE:] == b"Y" * (install_save.CARD_SIZE - 2 * install_save.BLOCK_SIZE)
    assert ff7save.parse_save(card[install_save.BLOCK_SIZE:2 * install_save.BLOCK_SIZE])["gil"] == 0x1234


def test_install_full_card_source_and_missing_dest(tmp_path: Path) -> None:
    src = tmp_path / "src.mcr"
    dst = tmp_path / "card.mcd"
    full = bytearray(install_save.CARD_SIZE)
    full[install_save.BLOCK_SIZE:2 * install_save.BLOCK_SIZE] = _block()
    src.write_bytes(bytes(full))
    install_save.install(src, dst, block=1)
    assert dst.stat().st_size == install_save.CARD_SIZE
    assert ff7save.parse_save(dst.read_bytes()[install_save.BLOCK_SIZE:2 * install_save.BLOCK_SIZE])["gil"] == 0x1234


def test_install_rejects_bad_sizes_and_garbage(tmp_path: Path) -> None:
    dst = tmp_path / "card.mcd"
    bad = tmp_path / "bad.mcr"
    bad.write_bytes(bytes(100))
    with pytest.raises(ValueError, match="want 8 KiB block or 128 KiB card"):
        install_save.install(bad, dst)
    bad.write_bytes(bytes(install_save.BLOCK_SIZE))
    with pytest.raises(ValueError, match="no self-consistent FF7 save"):
        install_save.install(bad, dst)
    good = tmp_path / "good.mcr"
    good.write_bytes(_block())
    with pytest.raises(ValueError, match="out of range"):
        install_save.install(good, dst, block=16)
