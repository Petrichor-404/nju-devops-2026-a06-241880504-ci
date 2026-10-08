"""Collect E3 MD/RD behavior and raw Linux trace evidence in a fresh directory."""

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "experiments/e3/fixtures/md-rd"
MAKE = ["make", "--no-print-directory", "CC=cc", "CFLAGS=-O0 -Wall -Wextra"]


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    evidence = ROOT / "work" / ("e3-md-rd-" + stamp)
    evidence.mkdir(parents=True, exist_ok=False)
    logs = evidence / "logs"
    logs.mkdir()
    sample = evidence / "sample"
    commands = []
    observations = {
        "status": "RUNNING",
        "provenance": "LOCAL_BEHAVIOR_AND_RAW_TRACE",
        "detector_implemented": False,
        "started_at": stamp,
        "checks": {},
    }
    env = dict(os.environ, LC_ALL="C", TZ="UTC")

    def run(label, argv, cwd=sample, accepted=(0,)):
        record = {"label": label, "argv": argv, "cwd": str(cwd), "timeout_seconds": 60}
        commands.append(record)
        started = time.monotonic()
        execution_error = None
        try:
            result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True,
                                    text=True, errors="replace", timeout=60)
            stdout, stderr = result.stdout, result.stderr
            record["exit_code"] = result.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            record["execution_error"] = str(exc)
            execution_error = exc
            stdout = getattr(exc, "stdout", "") or ""
            stderr = getattr(exc, "stderr", "") or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            stderr += "\n" + str(exc) + "\n"
        finally:
            record["elapsed_seconds"] = round(time.monotonic() - started, 6)
            save_json(evidence / "commands.json", commands)
        stdout_path = logs / (label + ".stdout.log")
        stderr_path = logs / (label + ".stderr.log")
        stdout_path.write_text(stdout, encoding="utf-8")
        stderr_path.write_text(stderr, encoding="utf-8")
        record["stdout"] = str(stdout_path.relative_to(evidence))
        record["stderr"] = str(stderr_path.relative_to(evidence))
        save_json(evidence / "commands.json", commands)
        if execution_error is not None:
            raise execution_error
        if result.returncode not in accepted:
            raise RuntimeError("{} exited {}; see logs".format(label, result.returncode))
        return stdout

    def check(name, condition, detail):
        observations["checks"][name] = {"passed": bool(condition), "detail": detail}
        save_json(evidence / "observations.json", observations)
        if not condition:
            raise RuntimeError("Failed observation: " + name)

    try:
        manifest = {}
        inputs = sorted(FIXTURE.iterdir()) + [Path(__file__).resolve()]
        for source in inputs:
            if source.is_file():
                manifest[str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
        save_json(evidence / "input-sha256.json", manifest)
        shutil.copytree(FIXTURE, evidence / "source-snapshot")
        shutil.copytree(FIXTURE, sample)
        shutil.copy2(__file__, evidence / "run_md_rd.py")
        commit = run("git-head", ["git", "rev-parse", "HEAD"], ROOT).strip()
        status = run("git-status", ["git", "status", "--porcelain"], ROOT)
        environment = {
            "repository_commit": commit,
            "working_tree_dirty": bool(status.strip()),
            "source_identity": "HEAD plus input-sha256.json and source-snapshot; dirty inputs are not committed evidence",
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "configuration_id": "e3-md-rd-cc-O0-Wall-Wextra",
            "build_argv": MAKE,
            "command_environment": {"LC_ALL": "C", "TZ": "UTC"},
            "tool_versions": {},
        }
        save_json(evidence / "env.json", environment)
        if platform.system() != "Linux":
            raise RuntimeError("Run in Linux: raw strace evidence is required for this baseline")
        for tool in ("git", "make", "cc", "strace"):
            environment["tool_versions"][tool] = run(tool + "-version", [tool, "--version"], ROOT)
            save_json(evidence / "env.json", environment)
        check("gnu_make", "GNU Make" in environment["tool_versions"]["make"], "GNU Make is required")
        run("initial-clean", MAKE + ["clean"])
        trace_prefix = logs / "trace.log"
        run("initial-traced-build", ["strace", "-ff", "-o", str(trace_prefix),
                                     "-e", "trace=%file,%process"] + MAKE)
        first = run("initial-app", ["./app"]).strip()
        check("initial_output", first == "1", {"expected": "1", "actual": first})
        run("make-database", MAKE + ["-pn"])
        trace_files = sorted(logs.glob("trace.log.*"))
        matching_lines = []
        for trace in trace_files:
            for line in trace.read_text(encoding="utf-8", errors="replace").splitlines():
                if "config.h" in line and "openat(" in line and "= -1" not in line:
                    matching_lines.append(trace.name + ": " + line)
        (logs / "config-h-openat.log").write_text("\n".join(matching_lines) + "\n", encoding="utf-8")
        check("raw_header_access", bool(matching_lines), "Successful openat of config.h; raw trace only, not inferred dependency graph")

        # Keep timestamps later than the object even on filesystems with coarse resolution.
        time.sleep(1.1)
        header = sample / "config.h"
        header.write_text(header.read_text(encoding="utf-8").replace("#define VALUE 1", "#define VALUE 2"), encoding="utf-8")
        object_before = (sample / "main.o").stat().st_mtime_ns
        run("md-incremental-build", MAKE)
        incremental = run("md-incremental-app", ["./app"]).strip()
        check("md_stale_output", incremental == "1" and (sample / "main.o").stat().st_mtime_ns == object_before,
              {"expected": "1, unchanged main.o", "actual": incremental})
        run("md-clean", MAKE + ["clean"])
        run("md-clean-build", MAKE)
        clean = run("md-clean-app", ["./app"]).strip()
        check("md_clean_output", clean == "2", {"expected": "2", "actual": clean})

        time.sleep(1.1)
        object_before = (sample / "main.o").stat().st_mtime_ns
        (sample / "unused.h").write_text("/* Changed comment; still not included. */\n", encoding="utf-8")
        rd_build = run("rd-incremental-build", MAKE)
        rd_output = run("rd-app", ["./app"]).strip()
        check("rd_extra_compile", "-c main.c -o main.o" in rd_build and (sample / "main.o").stat().st_mtime_ns > object_before,
              "Changing only unused.h triggered compilation of main.o")
        check("rd_same_output", rd_output == "2", {"expected": "2", "actual": rd_output})
        observations["status"] = "PASSED"
    except Exception as exc:
        observations["status"] = "FAILED"
        observations["error"] = str(exc)
    finally:
        observations["finished_at"] = datetime.now(timezone.utc).isoformat()
        save_json(evidence / "commands.json", commands)
        save_json(evidence / "observations.json", observations)
        print("EVIDENCE_DIR=" + str(evidence), flush=True)
        print("STATUS=" + observations["status"], flush=True)
    return 0 if observations["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
