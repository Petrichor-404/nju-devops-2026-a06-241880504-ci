"""Smoke test for the EChecker skeleton (E4).

Runs the CLI against the fixed E2 samples in contracts/examples/incremental-check/
and compares each outcome with the expectation recorded in that directory's README.
It only proves that the environment and the CLI wiring work; the detector itself is
not implemented yet.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from echecker.cli import baseline_error, compute_delta, load

SAMPLES_RELATIVE = Path("contracts") / "examples" / "incremental-check"


def find_samples() -> Path:
    """Locate the fixed E2 samples in the repository or inside the service image.

    Repository layout: <root>/services/echecker/echecker/smoke.py with the samples at
    <root>/contracts/examples/incremental-check. Image layout: /app/echecker/smoke.py with
    the samples at /contracts/examples/incremental-check (see the Dockerfile). Walking up
    from this file covers both; ECHECKER_SAMPLES overrides the search.
    """
    override = os.environ.get("ECHECKER_SAMPLES")
    if override:
        return Path(override)
    here = Path(__file__).resolve()
    for parent in [here, *here.parents]:
        candidate = parent / SAMPLES_RELATIVE
        if candidate.is_dir():
            return candidate
    return here.parent / SAMPLES_RELATIVE


SAMPLES = find_samples()

BASELINE_EXPECTATIONS = {
    "request-valid.json": None,
    "request-invalid-missing-baseline.json": "BASELINE_2001",
    "request-invalid-base-commit.json": "REQUEST_1001",
    "request-invalid-job-type.json": "REQUEST_1001",
    "request-invalid-baseline-commit-mismatch.json": "BASELINE_2002",
    "request-invalid-baseline-report-commit.json": "BASELINE_2002",
    "request-invalid-baseline-configuration-mismatch.json": "BASELINE_2003",
    "request-invalid-baseline-split-producer.json": "BASELINE_2001",
    "request-invalid-same-commit.json": "REQUEST_1001",
}

DELTA_EXPECTATION = {
    "counts": {"current": {"missing": 2, "redundant": 2}, "delta": {"added": 2, "removed": 1, "unchanged": 2}},
    "handoff_candidates": 2,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the smoke result as JSON")
    args = parser.parse_args()

    if not SAMPLES.is_dir():
        print(f"ERROR sample directory not found: {SAMPLES}", file=sys.stderr)
        return 2

    results = []
    for name, expected in BASELINE_EXPECTATIONS.items():
        observed = baseline_error(load(SAMPLES / name))
        results.append({"check": f"baseline-check {name}", "observed": observed, "expected": expected,
                        "ok": observed == expected})

    delta = compute_delta(load(SAMPLES / "baseline-error-report.json"), load(SAMPLES / "current-error-report.json"))
    for key, expected in (("counts", DELTA_EXPECTATION["counts"]),):
        observed = delta[key]
        results.append({"check": f"delta {key}", "observed": observed, "expected": expected, "ok": observed == expected})
    candidates = len(delta["handoff_candidates"])
    results.append({"check": "delta handoff_candidates", "observed": candidates,
                    "expected": DELTA_EXPECTATION["handoff_candidates"],
                    "ok": candidates == DELTA_EXPECTATION["handoff_candidates"]})

    passed = sum(1 for item in results if item["ok"])
    if args.json:
        print(json.dumps({"passed": passed, "total": len(results), "checks": results}, indent=2, ensure_ascii=False))
    else:
        for item in results:
            print(f"{'PASS' if item['ok'] else 'FAIL'} {item['check']}: observed={item['observed']} expected={item['expected']}")
        print(f"\nsmoke: {passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
