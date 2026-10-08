"""Trace and build E3 inputs, preserving evidence; never produces a detector report."""

import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import shutil
import subprocess
import time
from datetime import datetime, timezone


def find_fixture():
    here = Path(__file__).resolve()
    for parent in here.parents:
        for relative in ("experiments/e3/fixtures/md-rd", "fixtures/md-rd"):
            candidate = parent / relative
            if candidate.is_dir():
                return candidate
    raise FileNotFoundError("E3 md-rd fixture not found")


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def smoke(output, fixture=None, timeout=60):
    output = Path(output).resolve()
    # Reject reuse before writing anything: existing evidence must never be replaced.
    output.mkdir(parents=True, exist_ok=False)
    report = {"kind": "environment_smoke", "detector_implemented": False,
              "started_at": datetime.now(timezone.utc).isoformat(), "status": "RUNNING",
              "platform": platform.platform(), "checks": {}, "commands": []}
    deadline = time.monotonic() + timeout
    sample = output / "sample"

    def run(label, argv):
        record = {"label": label, "argv": argv, "cwd": str(sample)}
        report["commands"].append(record)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            record["error"] = "total deadline exceeded"
            raise TimeoutError(record["error"])
        with (output / (label + ".stdout.log")).open("w", encoding="utf-8") as stdout, \
             (output / (label + ".stderr.log")).open("w", encoding="utf-8") as stderr:
            try:
                process = subprocess.Popen(argv, cwd=sample, stdout=stdout, stderr=stderr,
                                           env=dict(os.environ, LC_ALL="C"), start_new_session=True)
            except OSError as exc:
                record["error"] = str(exc)
                stderr.write(str(exc) + "\n")
                raise
            try:
                record["exit_code"] = process.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                # Terminate strace and its make/compiler children together.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                record["exit_code"] = process.returncode
                record["error"] = "total deadline exceeded"
                raise TimeoutError(record["error"])
        if record["exit_code"] != 0:
            raise RuntimeError(label + " exited " + str(record["exit_code"]))
        return (output / (label + ".stdout.log")).read_text(encoding="utf-8").strip()

    try:
        if platform.system() != "Linux":
            raise RuntimeError("Linux is required for strace")
        source = Path(fixture).resolve() if fixture else find_fixture()
        report["input_sha256"] = {}
        for name in ("main.c", "config.h", "unused.h", "Makefile", "oracle.json"):
            report["input_sha256"][name] = hashlib.sha256((source / name).read_bytes()).hexdigest()
        shutil.copytree(source, sample)
        report["tool_versions"] = {tool: run(tool + "-version", [tool, "--version"]).splitlines()[0]
                                   for tool in ("make", "cc", "strace", "git")}
        make = ["make", "--no-print-directory", "CC=cc", "CFLAGS=-O0 -Wall -Wextra"]
        run("clean", make + ["clean"])
        run("traced-build", ["strace", "-ff", "-o", str(output / "trace.log"),
                             "-e", "trace=%file,%process"] + make)
        actual = run("app", ["./app"])
        accesses = []
        for trace in sorted(output.glob("trace.log.*")):
            for line in trace.read_text(encoding="utf-8", errors="replace").splitlines():
                if '"config.h"' in line and "openat(" in line and "= -1" not in line:
                    accesses.append(trace.name + ": " + line)
        (output / "config-h-openat.log").write_text("\n".join(accesses) + "\n", encoding="utf-8")
        report["checks"] = {
            "gnu_make": "GNU Make" in report["tool_versions"]["make"],
            "main_object_generated": (sample / "main.o").is_file(),
            "app_generated": (sample / "app").is_file(),
            "app_output_1": actual == "1",
            "successful_config_header_access": bool(accesses),
        }
        report["program_output"] = actual
        report["status"] = "PASSED" if all(report["checks"].values()) else "FAILED"
    except Exception as exc:
        report["status"] = "FAILED"
        report["error"] = str(exc)
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        save_json(output / "smoke.json", report)
    return report
