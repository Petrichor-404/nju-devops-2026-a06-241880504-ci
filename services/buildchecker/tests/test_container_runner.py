"""Ensure test failures and cleanup failures cannot become successful evidence."""

import importlib.util
from pathlib import Path
import subprocess
import sys


SCRIPT = Path("/scripts/run_container.py")
for parent in Path(__file__).resolve().parents:
    candidate = parent / "scripts/run_container.py"
    if candidate.is_file():
        SCRIPT = candidate
        break
spec = importlib.util.spec_from_file_location("container_runner", SCRIPT)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_container_failure_keeps_nonzero_exit(monkeypatch, tmp_path):
    class Process:
        def wait(self, timeout=None):
            return 2
        def poll(self):
            return 2
    class Success:
        returncode = 0
    calls = []
    monkeypatch.setattr(runner.subprocess, "Popen", lambda *a, **k: Process())
    monkeypatch.setattr(runner.subprocess, "run", lambda argv, **k: calls.append(argv) or Success())
    monkeypatch.setattr(sys, "argv", ["runner", "--service", "buildchecker", "--log", str(tmp_path / "test.log"),
                                     "--command", "python", "-m", "pytest"])
    assert runner.main() == 2
    assert calls[-1][:3] == ["docker", "rm", "-f"]
    assert calls[-1][-1].startswith("e4-buildchecker-")


def test_stop_timeout_still_reaps_compose_and_attempts_cleanup(monkeypatch, tmp_path):
    class Process:
        pid = 12345
        reaped = False
        def wait(self, timeout=None):
            if timeout is not None:
                raise subprocess.TimeoutExpired("compose", timeout)
            self.reaped = True
            return -9
        def poll(self):
            return -9 if self.reaped else None
    process = Process()
    killed, commands = [], []
    class Success:
        returncode = 0
    def run(argv, **kwargs):
        commands.append(argv)
        if argv[1] == "stop":
            raise subprocess.TimeoutExpired("stop", 15)
        return Success()
    monkeypatch.setattr(runner.subprocess, "Popen", lambda *a, **k: process)
    monkeypatch.setattr(runner.subprocess, "run", run)
    monkeypatch.setattr(runner.os, "killpg", lambda pid, sig: killed.append(pid))
    monkeypatch.setattr(sys, "argv", ["runner", "--service", "buildchecker", "--log", str(tmp_path / "test.log"),
                                     "--command", "python", "-m", "pytest"])
    assert runner.main() != 0
    assert process.reaped and killed == [12345]
    assert commands[-1][:3] == ["docker", "rm", "-f"]
