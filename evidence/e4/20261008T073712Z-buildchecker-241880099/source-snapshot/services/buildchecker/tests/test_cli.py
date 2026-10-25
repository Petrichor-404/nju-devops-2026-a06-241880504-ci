"""Failure/evidence behavior of the E4 entrypoint; no mock detector tests."""

import json
from pathlib import Path

import pytest

from buildchecker import cli
from buildchecker import smoke as smoke_module


def test_cli_failure_returns_nonzero(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(cli, "smoke", lambda *args: {"status": "FAILED", "error": "build exited 2"})
    assert cli.main(["smoke", "--output", str(tmp_path / "new")]) == 1
    assert json.loads(capsys.readouterr().out)["error"] == "build exited 2"


@pytest.mark.parametrize("deadline", ["0", "-1", "nan", "inf"])
def test_nonpositive_deadline_rejected_before_running(monkeypatch, tmp_path, deadline):
    def unexpected(*args):
        raise AssertionError("invalid deadline reached smoke")
    monkeypatch.setattr(cli, "smoke", unexpected)
    with pytest.raises(SystemExit) as exc:
        cli.main(["smoke", "--output", str(tmp_path / "new"), "--timeout", deadline])
    assert exc.value.code == 2


def test_existing_evidence_is_preserved(tmp_path):
    marker = tmp_path / "smoke.json"
    marker.write_text("previous run", encoding="utf-8")
    with pytest.raises(FileExistsError):
        smoke_module.smoke(tmp_path)
    assert marker.read_text(encoding="utf-8") == "previous run"


def test_missing_fixture_preserves_failure_report(tmp_path):
    output = tmp_path / "evidence"
    report = smoke_module.smoke(output, tmp_path / "missing")
    assert report["status"] == "FAILED"
    assert report["detector_implemented"] is False
    assert json.loads((output / "smoke.json").read_text())["error"]


def test_failed_command_is_recorded(monkeypatch, tmp_path):
    source = tmp_path / "fixture"
    source.mkdir()
    for name in ("main.c", "config.h", "unused.h", "Makefile", "oracle.json"):
        (source / name).write_text("fixture", encoding="utf-8")
    class FailedProcess:
        def __init__(self, *args, **kwargs):
            pass
        def wait(self, timeout):
            return 2
    monkeypatch.setattr(smoke_module.subprocess, "Popen", FailedProcess)
    report = smoke_module.smoke(tmp_path / "evidence", source)
    assert report["status"] == "FAILED"
    assert report["commands"][0]["exit_code"] == 2
    assert report["error"] == "make-version exited 2"
