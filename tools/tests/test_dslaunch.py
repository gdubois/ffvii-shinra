"""Unit tests for the DuckStation launcher in tools/qa/dslaunch.py.

The emulator is never booted here. argv assembly, the settings gates, the
port-ownership readiness poll and the launch/teardown flow are exercised
against fixtures and fakes - the places a wrong assumption would either
mistime a launch or quietly boot the wrong configuration (e.g. RawInput
still on, pad taps void, a stale instance holding the GDB port).
"""
import os
import sys
from pathlib import Path
from typing import NoReturn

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

    def poll(self) -> None:
        return None


def _stub_env(monkeypatch, tmp_path) -> list:
    """Point DS_EXE at a real temp file, neutralize the gates, record subprocesses.

    The returned list collects ("run", argv) / ("popen", argv) in call order.
    """
    exe = tmp_path / "duckstation.exe"
    exe.write_text("", encoding="utf-8")
    monkeypatch.setattr(dslaunch, "DS_EXE", exe)
    # Isolate the recorded-PID file: a real harness run leaves PIDs here,
    # and kill_stale() must never reap them from a unit test.
    monkeypatch.setattr(dslaunch, "_PID_FILE", tmp_path / "ds_pids.json")
    monkeypatch.setattr(dslaunch, "check_settings", lambda *a, **k: [])
    # Readiness now parks the GUI window via dsinput (real tasklist +
    # EnumWindows); these tests assert argv/kill order, not parking.
    monkeypatch.setattr(dslaunch, "park_window", lambda: True)
    calls: list = []

    def fake_run(argv, **k):
        calls.append(("run", argv))

    monkeypatch.setattr(dslaunch.subprocess, "run", fake_run)
    return calls


def test_launch_kills_stale_instances_before_spawn(monkeypatch, tmp_path) -> None:
    # Zombies make pad focus, shots and MCP reads land on different instances
    # (2026-12-20): the kill must precede the spawn, every launch. Only PIDs
    # the harness recorded are reaped (killing by image name kills the
    # user's own instance, forbidden 2026-12-21).
    calls = _stub_env(monkeypatch, tmp_path)
    dslaunch._PID_FILE.write_text("[4242]", encoding="utf-8")
    monkeypatch.setattr(dslaunch, "_pid_is_ds", lambda pid: True)

    spawned = False

    def fake_popen(argv):
        nonlocal spawned
        spawned = True
        calls.append(("popen", argv))
        return _FakePopen(argv)

    monkeypatch.setattr(dslaunch.subprocess, "Popen", fake_popen)
    # Port is free before spawn (pre-spawn refusal) and owned by our
    # instance once spawned (readiness loop).
    monkeypatch.setattr(dslaunch, "port_owner", lambda port: 4242 if spawned else None)
    dslaunch.launch(dslaunch.LaunchOptions(statefile=Path("slot.sav")))
    assert [kind for kind, _ in calls] == ["run", "popen"]
    assert calls[0][1] == ["taskkill", "/PID", "4242", "/F"]
    # Reap list was consumed, then _record_pid re-created it for the spawn.
    assert dslaunch._PID_FILE.read_text(encoding="utf-8") == "[4242]"


def test_launch_returns_proc_when_gdb_ready(monkeypatch, tmp_path) -> None:
    _stub_env(monkeypatch, tmp_path)
    captured: dict = {}
    spawned = False

    def fake_popen(argv: list[str]) -> _FakePopen:
        nonlocal spawned
        spawned = True
        captured["argv"] = argv
        return _FakePopen(argv)

    monkeypatch.setattr(dslaunch.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(dslaunch, "port_owner", lambda port: 4242 if spawned else None)
    proc = dslaunch.launch(dslaunch.LaunchOptions(statefile=Path("slot.sav")))
    assert proc.pid == 4242
    assert captured["argv"] == [str(dslaunch.DS_EXE), "-statefile", "slot.sav"]


def test_launch_raises_when_port_held_by_stale_instance(monkeypatch, tmp_path) -> None:
    # A days-old instance holding the port used to satisfy the readiness probe
    # and the smoke then drove the wrong emulator (2026-12-19). The pre-spawn
    # refusal covers a port held before spawn; this covers a port taken over
    # by a foreign instance while our process starts.
    _stub_env(monkeypatch, tmp_path)
    made: dict = {}
    spawned = False

    def fake_popen(argv: list[str]) -> _FakePopen:
        nonlocal spawned
        spawned = True
        made["proc"] = _FakePopen(argv)
        return made["proc"]

    monkeypatch.setattr(dslaunch.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(dslaunch, "port_owner", lambda port: 999 if spawned else None)
    with pytest.raises(TimeoutError, match="999"):
        dslaunch.launch(dslaunch.LaunchOptions(disc=Path("game.cue")))
    assert made["proc"].terminated is True


def test_launch_terminates_and_raises_on_timeout(monkeypatch, tmp_path) -> None:
    _stub_env(monkeypatch, tmp_path)
    made: dict = {}

    def fake_popen(argv: list[str]) -> _FakePopen:
        made["proc"] = _FakePopen(argv)
        return made["proc"]

    monkeypatch.setattr(dslaunch.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(dslaunch, "port_owner", lambda port: None)
    monkeypatch.setattr(dslaunch, "POLL_SECONDS", 0.01)
    with pytest.raises(TimeoutError):
        dslaunch.launch(dslaunch.LaunchOptions(disc=Path("game.cue"), timeout=0.05))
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


class _FakeRun:
    def __init__(self, stdout: str) -> None:
        self.stdout = stdout


def test_port_owner_reads_listening_row(monkeypatch) -> None:
    out = (
        "  TCP    127.0.0.1:2345           0.0.0.0:0"
        "              LISTENING       4242\n"
        "  TCP    127.0.0.1:2346           0.0.0.0:0"
        "              LISTENING       999\n"
    )
    monkeypatch.setattr(dslaunch.subprocess, "run", lambda *a, **k: _FakeRun(out))
    assert dslaunch.port_owner(2345) == 4242


def test_port_owner_none_when_no_listener(monkeypatch) -> None:
    monkeypatch.setattr(
        dslaunch.subprocess, "run", lambda *a, **k: _FakeRun("  TCP    x:y  z:w  LISTENING  7\n")
    )
    assert dslaunch.port_owner(2345) is None


def test_main_success_reports_pid(monkeypatch, capsys) -> None:
    def fake_launch(opts: dslaunch.LaunchOptions) -> _FakePopen:
        return _FakePopen([])

    monkeypatch.setattr(dslaunch, "launch", fake_launch)
    monkeypatch.setattr(dslaunch, "park_window", lambda: None)  # no real DS window in tests
    assert dslaunch.main(["--statefile", "slot.sav"]) == 0
    assert "4242" in capsys.readouterr().out


def test_main_launch_failure_returns_1(monkeypatch) -> None:
    def boom(opts: dslaunch.LaunchOptions) -> NoReturn:
        raise ValueError("gates fail")

    monkeypatch.setattr(dslaunch, "launch", boom)
    assert dslaunch.main(["--disc", "game.cue"]) == 1