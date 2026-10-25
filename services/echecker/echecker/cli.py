"""EChecker command line skeleton.

E4 only builds the service skeleton. The commands below implement the parts of the E2
INCREMENTAL_CHECK contract that can be checked without a build environment, so the
service can be unit tested and smoke tested before the detector exists.

    baseline-check  validate the baseline consistency rules of ADR-0003
    delta           compare a baseline ERROR_REPORT with the current one

Exit codes: 0 success, 1 rejected or unsatisfied, 2 usage or input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_REJECTED = 1
EXIT_USAGE = 2

COMPLETE_SHA = re.compile(r"^[0-9a-f]{40}$")


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"input not found: {path}")
    except json.JSONDecodeError as error:
        raise SystemExit(f"input is not valid JSON: {path}: {error}")


def baseline_error(request: dict) -> str | None:
    """Return the error code the service must answer with, or None when the task may run.

    The checks mirror docs/e2/adr/0003-baseline-compatibility.md.
    """
    inp = request.get("input", {})
    baseline = inp.get("baseline")
    if not baseline:
        return "BASELINE_2001"
    if request.get("job_type") != "INCREMENTAL_CHECK":
        return "REQUEST_1001"
    # Shape checks first: the JSON Schema rejects a short or malformed SHA before any
    # baseline comparison happens, so the CLI must answer the same way.
    if not COMPLETE_SHA.fullmatch(str(inp.get("base_commit", ""))) or not COMPLETE_SHA.fullmatch(
        str(inp.get("repository", {}).get("commit", ""))
    ):
        return "REQUEST_1001"
    if inp["base_commit"] == inp["repository"]["commit"]:
        return "REQUEST_1001"
    if (
        baseline["commit"] != inp["base_commit"]
        or baseline["actual_graph"]["repository_commit"] != inp["base_commit"]
        or baseline["error_report"]["repository_commit"] != inp["base_commit"]
    ):
        return "BASELINE_2002"
    configuration = inp["runtime_environment"]["configuration_id"]
    if (
        baseline["configuration_id"] != configuration
        or baseline["actual_graph"]["configuration_id"] != configuration
        or baseline["error_report"]["configuration_id"] != configuration
    ):
        return "BASELINE_2003"
    if baseline["actual_graph"]["producer_job_id"] != baseline["error_report"]["producer_job_id"]:
        return "BASELINE_2001"
    return None


def finding_key(finding: dict) -> tuple:
    return (finding["finding_id"], finding["type"], finding["target"], finding["dependency"])


def compute_delta(baseline: dict, current: dict) -> dict:
    """Partition baseline and current findings into added, removed and unchanged."""
    baseline_findings = {finding_key(item): item for item in baseline["findings"]}
    current_findings = {finding_key(item): item for item in current["findings"]}
    added = sorted(current_findings.keys() - baseline_findings.keys())
    removed = sorted(baseline_findings.keys() - current_findings.keys())
    unchanged = sorted(current_findings.keys() & baseline_findings.keys())
    return {
        "base_commit": baseline["repository_commit"],
        "repository_commit": current["repository_commit"],
        "configuration_id": current["configuration_id"],
        "added": [current_findings[key]["finding_id"] for key in added],
        "removed": [baseline_findings[key]["finding_id"] for key in removed],
        "unchanged": [current_findings[key]["finding_id"] for key in unchanged],
        "counts": {
            "current": {
                "missing": sum(item["type"] == "MISSING" for item in current["findings"]),
                "redundant": sum(item["type"] == "REDUNDANT" for item in current["findings"]),
            },
            "delta": {"added": len(added), "removed": len(removed), "unchanged": len(unchanged)},
        },
        "handoff_candidates": [
            item["finding_id"] for item in current["findings"] if item["type"] == "MISSING"
        ],
    }


def cmd_baseline_check(args: argparse.Namespace) -> int:
    request = load(args.request)
    code = baseline_error(request)
    report = {"request": str(args.request), "code": code, "may_run": code is None}
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    elif code is None:
        print(f"OK  {args.request}: baseline consistent, the task may run")
    else:
        print(f"REJECTED  {args.request}: {code}")
    return EXIT_OK if code is None else EXIT_REJECTED


def cmd_delta(args: argparse.Namespace) -> int:
    baseline = load(args.baseline_report)
    current = load(args.current_report)
    if baseline["repository_commit"] == current["repository_commit"]:
        print("ERROR baseline report and current report are from the same commit", file=sys.stderr)
        return EXIT_USAGE
    if baseline["configuration_id"] != current["configuration_id"]:
        print("ERROR baseline report and current report use different configurations", file=sys.stderr)
        return EXIT_USAGE
    result = compute_delta(baseline, current)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"base {result['base_commit']} -> {result['repository_commit']}")
        print(f"added={result['counts']['delta']['added']} removed={result['counts']['delta']['removed']} "
              f"unchanged={result['counts']['delta']['unchanged']}")
        print(f"MDFixer candidates (current MISSING only): {', '.join(result['handoff_candidates']) or 'none'}")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="echecker", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version="echecker 0.1.0")
    subparsers = parser.add_subparsers(dest="command", required=True)

    baseline = subparsers.add_parser("baseline-check", help="validate the baseline consistency rules")
    baseline.add_argument("request", type=Path, help="INCREMENTAL_CHECK request JSON")
    baseline.add_argument("--json", action="store_true", help="print a JSON summary")
    baseline.set_defaults(func=cmd_baseline_check)

    delta = subparsers.add_parser("delta", help="compare a baseline and a current ERROR_REPORT")
    delta.add_argument("baseline_report", type=Path)
    delta.add_argument("current_report", type=Path)
    delta.add_argument("--json", action="store_true", help="print the full DELTA_REPORT summary")
    delta.set_defaults(func=cmd_delta)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
