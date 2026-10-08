"""Secret scan failure gates using synthetic tokens, never real credentials."""

import importlib.util
import json
from pathlib import Path
import sys

import pytest


SCRIPT = Path("/scripts/secret_scan.py")
for parent in Path(__file__).resolve().parents:
    candidate = parent / "scripts/secret_scan.py"
    if candidate.is_file():
        SCRIPT = candidate
        break
spec = importlib.util.spec_from_file_location("secret_scan", SCRIPT)
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)


def test_fake_key_in_untracked_source_is_detected_and_masked(monkeypatch, tmp_path):
    (tmp_path / ".gitignore").write_text(".env\n")
    fake = "sk-" + "A" * 24
    (tmp_path / "candidate.py").write_text(fake)
    monkeypatch.setattr(scan, "ROOT", tmp_path)
    monkeypatch.setattr(scan, "is_work_tree", lambda: True)
    monkeypatch.setattr(scan, "git", lambda *args: "candidate.py\n")
    status, detail = scan.check_tracked_files()
    assert status == "FAIL"
    assert fake not in "\n".join(detail)
    assert "candidate.py" in "\n".join(detail)


def test_missing_image_does_not_produce_pass(monkeypatch, tmp_path):
    monkeypatch.setattr(scan, "check_tracked_files", lambda: ("PASS", []))
    monkeypatch.setattr(scan, "check_history", lambda: ("PASS", []))
    monkeypatch.setattr(scan, "check_image", lambda image: ("NOT CHECKED", ["missing image"]))
    monkeypatch.setattr(scan, "is_work_tree", lambda: False)
    path = tmp_path / "scan.json"
    monkeypatch.setattr(sys, "argv", ["scan", "--json", "--output", str(path)])
    assert scan.main() == 1
    assert json.loads(path.read_text())["result"] == "INCOMPLETE"


def test_git_failure_is_not_empty_success(monkeypatch):
    class Failed:
        returncode = 1
        stdout = ""
    monkeypatch.setattr(scan.subprocess, "run", lambda *a, **k: Failed())
    with pytest.raises(RuntimeError):
        scan.git("log", "--all", "-p")
