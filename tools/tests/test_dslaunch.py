"""Unit tests for the DuckStation launcher in tools/qa/dslaunch.py.

The emulator is never booted here. argv assembly, the settings gates, the GDB
readiness poll and the launch/teardown flow are exercised against fixtures and
fakes - the places a wrong assumption would either mistime a launch or quietly
boot the wrong configuration (e.g. RawInput still on, pad taps void).
"""
import os
import sys
from pathlib import Path
from typing import NoReturn, Self

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "qa"))

import dslaunch

GOOD_SETTINGS = """
[Main]
PauseOnFocusLoss = false
[InputSources]
RawInput = false
[Debug]
EnableGDBServer = true
GDBServerPort = 2345
"""


def _settings(tmp_path, text: str) -> Path:
    path = tmp_path / "settings.ini"
    path.write_text(text, encoding="utf-8")
    return path


def test_check_settings_all_gates_pass(tmp_path) -> None:
    assert dslaunch.check_settings(_settings(tmp_path, GOOD_SETTINGS)) == []


def test_check_settings_flags_wrong_value(tmp_path) -> None:
    text = GOOD_SETTINGS.replace("RawInput = false", "RawInput = true")
    problems = dslaunch.check_settings(_settings(tmp_path, text))
    assert len(problems) == 1
    assert "RawInput" in problems[0] and "true" in problems[0]


def test_check_settings_missing_section_and_key(tmp_path) -> None:
    # Only [InputSources] present: PauseOnFocusLoss and EnableGDBServer are both missing.
    problems = dslaunch.check_settings(_settings(tmp_path, "[InputSources]\nRawInput = false\n"))
    assert len(problems) == 2
    assert any("PauseOnFocusLoss" in p for p in problems)
    assert any("EnableGDBServer" in p for p in problems)


def test_check_settings_is_case_and_space_insensitive(tmp_path) -> None:
    text = (
        "[Main]\nPauseOnFocusLoss = FALSE \n"
        "[InputSources]\nRawInput=False\n"
        "[Debug]\nEnableGDBServer = True\n"
    )
    assert dslaunch.check_settings(_settings(tmp_path, text)) == []


def test_check_settings_missing_file_raises(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        dslaunch.check_settings(tmp_path / "nope.ini")


def test_build_argv_disc_only() -> None:
    opts = dslaunch.LaunchOptions(disc=Path("game.cue"))
    assert dslaunch.build_argv(opts) == [str(dslaunch.DS_EXE), "--", "game.cue"]


def test_build_argv_statefile() -> None:
    opts = dslaunch.LaunchOptions(statefile=Path("slot.sav"))
    argv = dslaunch.build_argv(opts)
    assert argv == [str(dslaunch.DS_EXE), "-statefile", "slot.sav"]


def test_build_argv_neither_raises() -> None:
    with pytest.raises(ValueError):
        dslaunch.build_argv(dslaunch.LaunchOptions())


class _FakePopen:
    def __init__(self, argv: list[str]) -> None:
        self.argv = argv
        self.pid = 4242
        self.terminated = False

    def terminate(self) -> None:
        self.terminated = True


def _stub_env(monkeypatch, tmp_path) -> None:
    """Point DS_EXE at a real temp file and neutralize the settings gates."""
    exe = tmp_path / "duckstation.exe"
    exe.write_text("", encoding="utf-8")
    monkeypatch.setattr(dslaunch, "DS_EXE", exe)
    monkeypatch.setattr(dslaunch, "check_settings", lambda *a, **k: [])


def test_launch_returns_proc_when_gdb_ready(monkeypatch, tmp_path) -> None:
    _stub_env(monkeypatch, tmp_path)
    captured: dict = {}

    def fake_popen(argv: list[str]) -> _FakePopen:
        captured["argv"] = argv
        return _FakePopen(argv)

    monkeypatch.setattr(dslaunch.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(dslaunch, "wait_for_gdb", lambda port, timeout: True)
    proc = dslaunch.launch(dslaunch.LaunchOptions(statefile=Path("slot.sav")))
    assert proc.pid == 4242
    assert captured["argv"] == [str(dslaunch.DS_EXE), "-statefile", "slot.sav"]


def test_launch_terminates_and_raises_on_timeout(monkeypatch, tmp_path) -> None:
    _stub_env(monkeypatch, tmp_path)
    made: dict = {}

    def fake_popen(argv: list[str]) -> _FakePopen:
        made["proc"] = _FakePopen(argv)
        return made["proc"]

    monkeypatch.setattr(dslaunch.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(dslaunch, "wait_for_gdb", lambda port, timeout: False)
    with pytest.raises(TimeoutError):
        dslaunch.launch(dslaunch.LaunchOptions(disc=Path("game.cue")))
    assert made["proc"].terminated is True


def test_launch_raises_when_gates_fail(monkeypatch, tmp_path) -> None:
    exe = tmp_path / "duckstation.exe"
    exe.write_text("", encoding="utf-8")
    monkeypatch.setattr(dslaunch, "DS_EXE", exe)
    monkeypatch.setattr(
        dslaunch,
        "check_settings",
        lambda *a, **k: ["[InputSources] RawInput = true, expected 'false'"],
    )
    with pytest.raises(ValueError):
        dslaunch.launch(dslaunch.LaunchOptions(disc=Path("game.cue")))


class _FakeSocket:
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_wait_for_gdb_true_when_port_accepts(monkeypatch) -> None:
    def fake_connect(addr: tuple[str, int], timeout: float) -> _FakeSocket:
        return _FakeSocket()

    monkeypatch.setattr(dslaunch.socket, "create_connection", fake_connect)
    assert dslaunch.wait_for_gdb(2345, timeout=1.0) is True


def test_wait_for_gdb_false_on_timeout(monkeypatch) -> None:
    def refuse(addr: tuple[str, int], timeout: float) -> NoReturn:
        raise ConnectionRefusedError("refused")

    monkeypatch.setattr(dslaunch.socket, "create_connection", refuse)
    monkeypatch.setattr(dslaunch, "POLL_SECONDS", 0.01)
    assert dslaunch.wait_for_gdb(2345, timeout=0.05) is False


def test_main_success_reports_pid(monkeypatch, capsys) -> None:
    def fake_launch(opts: dslaunch.LaunchOptions) -> _FakePopen:
        return _FakePopen([])

    monkeypatch.setattr(dslaunch, "launch", fake_launch)
    assert dslaunch.main(["--statefile", "slot.sav"]) == 0
    assert "4242" in capsys.readouterr().out


def test_main_launch_failure_returns_1(monkeypatch) -> None:
    def boom(opts: dslaunch.LaunchOptions) -> NoReturn:
        raise ValueError("gates fail")

    monkeypatch.setattr(dslaunch, "launch", boom)
    assert dslaunch.main(["--disc", "game.cue"]) == 1