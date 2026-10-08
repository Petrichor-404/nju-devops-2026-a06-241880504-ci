"""Unit tests for the EChecker skeleton.

They reuse the fixed E2 samples, so a contract change that the CLI does not follow
makes the suite fail instead of silently drifting.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from echecker import cli
from echecker.smoke import BASELINE_EXPECTATIONS, SAMPLES

BASELINE_CASES = sorted(BASELINE_EXPECTATIONS.items())


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def request(name: str) -> dict:
    return load(SAMPLES / name)


def report(name: str) -> dict:
    return load(SAMPLES / name)


@pytest.mark.parametrize("name,expected", BASELINE_CASES)
def test_baseline_rules(name, expected):
    assert cli.baseline_error(request(name)) == expected


def test_delta_partition_matches_the_published_report():
    baseline = report("baseline-error-report.json")
    current = report("current-error-report.json")
    result = cli.compute_delta(baseline, current)
    published = load(SAMPLES / "delta-report.json")
    assert result["base_commit"] == published["base_commit"]
    assert result["repository_commit"] == published["repository_commit"]
    assert result["configuration_id"] == published["configuration_id"]
    assert result["counts"] == published["finding_counts"]
    assert sorted(result["added"]) == sorted(entry["finding"]["finding_id"] for entry in published["delta"]["added"])
    assert sorted(result["removed"]) == sorted(entry["finding"]["finding_id"] for entry in published["delta"]["removed"])
    assert sorted(result["unchanged"]) == sorted(entry["finding"]["finding_id"] for entry in published["delta"]["unchanged"])


def test_handoff_candidates_are_only_current_missing_findings():
    result = cli.compute_delta(report("baseline-error-report.json"), report("current-error-report.json"))
    by_id = {item["finding_id"]: item for item in report("current-error-report.json")["findings"]}
    assert result["handoff_candidates"], "expected at least one repair candidate"
    for finding_id in result["handoff_candidates"]:
        assert by_id[finding_id]["type"] == "MISSING"
        assert by_id[finding_id]["commit"] == result["repository_commit"]


def test_cli_delta_rejects_a_baseline_from_another_configuration(tmp_path, capsys):
    baseline = report("baseline-error-report.json")
    baseline["configuration_id"] = "gcc-O2-linux-amd64"
    path = tmp_path / "baseline-other-configuration.json"
    path.write_text(json.dumps(baseline), encoding="utf-8")
    code = cli.main(["delta", str(path), str(SAMPLES / "current-error-report.json")])
    assert code == cli.EXIT_USAGE
    assert "different configurations" in capsys.readouterr().err


def test_cli_baseline_check_exit_codes(capsys):
    assert cli.main(["baseline-check", str(SAMPLES / "request-valid.json")]) == cli.EXIT_OK
    assert cli.main(["baseline-check", str(SAMPLES / "request-invalid-same-commit.json")]) == cli.EXIT_REJECTED
    capsys.readouterr()


def test_cli_delta_json_output(capsys):
    code = cli.main(
        [
            "delta",
            str(SAMPLES / "baseline-error-report.json"),
            str(SAMPLES / "current-error-report.json"),
            "--json",
        ]
    )
    assert code == cli.EXIT_OK
    printed = json.loads(capsys.readouterr().out)
    assert printed["counts"]["delta"] == {"added": 2, "removed": 1, "unchanged": 2}
