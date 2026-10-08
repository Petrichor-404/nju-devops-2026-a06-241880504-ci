#!/usr/bin/env python3
"""Independently validate the accepted B06 E2 REPAIR baseline.

This script uses only the Python standard library. It validates the immutable
Git tag, downloads every interop example and artifact, and checks the semantic
links between the A06 finding and the B06 repair result.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = ROOT / "contracts/baselines/b06-repair-e2-contract-v1.json"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def fetch(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "A06-E2-validator/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"GET {url} returned HTTP {response.status}")
        return response.read(), response.headers.get("Content-Type", "")


def decode_json(data: bytes, label: str) -> dict[str, Any]:
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"{label} is not UTF-8 JSON") from exc


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    baseline = load_json(BASELINE_PATH)
    checks: list[tuple[str, bool]] = []

    def check(name: str, condition: bool) -> None:
        checks.append((name, condition))
        print(("PASS" if condition else "FAIL") + " " + name)

    tag_ref = f"refs/tags/{baseline['tag']}^{{}}"
    ls_remote = subprocess.run(
        ["git", "ls-remote", "--tags", baseline["repository"], tag_ref],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    remote_commit = ls_remote.split()[0] if ls_remote else ""
    check("immutable tag commit", remote_commit == baseline["tag_commit"])

    resources = baseline["resources"]
    schema = decode_json(fetch(resources["schema"])[0], "B06 schema")
    request = decode_json(fetch(resources["request"])[0], "REPAIR request")
    success = decode_json(fetch(resources["success"])[0], "REPAIR success")
    check("schema declares repair input", "repairInput" in schema.get("$defs", {}))
    check("request job type", request.get("job_type") == "REPAIR")

    repair_input = request["input"]
    expected_commit = baseline["source_fixture_commit"]
    expected_configuration = baseline["configuration_id"]
    expected_finding = baseline["finding_id"]
    check("request repository commit", repair_input["repository"]["commit"] == expected_commit)
    check(
        "request configuration",
        repair_input["configuration"]["configuration_id"] == expected_configuration,
    )
    check(
        "request MISSING finding",
        repair_input["finding"]["type"] == "MISSING"
        and repair_input["finding"]["finding_id"] == expected_finding,
    )
    check(
        "request finding commit and configuration",
        repair_input["finding"]["commit"] == expected_commit
        and repair_input["finding"]["configuration_id"] == expected_configuration,
    )
    check(
        "request report URI and read URL",
        repair_input["error_report"]["artifact"]["uri"]
        == repair_input["error_report"]["read_method"]["url"],
    )

    a06_report_bytes, _ = fetch(repair_input["error_report"]["read_method"]["url"])
    report_artifact = repair_input["error_report"]["artifact"]
    check(
        "A06 report integrity",
        len(a06_report_bytes) == report_artifact["size_bytes"]
        and digest(a06_report_bytes) == report_artifact["sha256"],
    )

    check("success status", success.get("status") == "SUCCEEDED" and success.get("error") is None)
    check("success repeats accepted input", success.get("input") == repair_input)
    output = success["output"]
    check("manual reference provenance", output.get("provenance") == "MANUAL_REFERENCE")
    check("detector recheck not run", output["verification"]["recheck"]["status"] == "NOT_RUN")

    for name, item in resources["rejects"].items():
        reject_request = decode_json(fetch(item["request"])[0], f"{name} request")
        reject_response = decode_json(fetch(item["response"])[0], f"{name} response")
        check(
            f"reject {name}",
            reject_response["error"]["code"] == item["error_code"]
            and reject_response["error"]["retryable"] is False
            and reject_request["job_type"] == "REPAIR",
        )

    patch_bytes, _ = fetch(resources["artifacts"]["patch"])
    report_bytes, _ = fetch(resources["artifacts"]["repair_report"])
    log_bytes, _ = fetch(resources["artifacts"]["verification_log"])
    patch_ref = output["patch"]
    report_ref = output["repair_report"]
    repair_report = decode_json(report_bytes, "repair report")
    log_ref = repair_report["verification"]["log"]
    check(
        "patch integrity",
        len(patch_bytes) == patch_ref["size_bytes"] and digest(patch_bytes) == patch_ref["sha256"],
    )
    check(
        "repair report integrity",
        len(report_bytes) == report_ref["size_bytes"] and digest(report_bytes) == report_ref["sha256"],
    )
    check(
        "verification log integrity",
        len(log_bytes) == log_ref["size_bytes"] and digest(log_bytes) == log_ref["sha256"],
    )
    check(
        "patch changes the expected rule",
        b"-main.o: main.c" in patch_bytes and b"+main.o: main.c config.h" in patch_bytes,
    )
    check(
        "repair report identity",
        repair_report["repository_commit"] == expected_commit
        and repair_report["configuration_id"] == expected_configuration
        and repair_report["finding_id"] == expected_finding,
    )
    check(
        "repair report provenance and recheck",
        repair_report["provenance"] == "MANUAL_REFERENCE"
        and repair_report["verification"]["recheck"]["status"] == "NOT_RUN",
    )

    failed = [name for name, passed in checks if not passed]
    print(f"{len(checks) - len(failed)}/{len(checks)} checks passed")
    if failed:
        print("Failed checks: " + ", ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
