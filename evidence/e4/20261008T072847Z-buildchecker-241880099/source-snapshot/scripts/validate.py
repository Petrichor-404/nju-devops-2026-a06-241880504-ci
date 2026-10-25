#!/usr/bin/env python3
"""Run the A06 E2 contract validation suites from one stable entry point."""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def validate_json_syntax() -> int:
    documents = sorted((ROOT / "contracts").rglob("*.json"))
    for path in documents:
        with path.open(encoding="utf-8") as stream:
            json.load(stream)
    print(f"PASS JSON syntax: {len(documents)} documents")
    return len(documents)


def run_suite(label: str, relative_script: str) -> None:
    print(f"\n=== {label} ===", flush=True)
    subprocess.run(
        [sys.executable, str(ROOT / relative_script)],
        cwd=ROOT,
        check=True,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--online",
        action="store_true",
        help="also verify the immutable B06 tag and anonymously download its accepted REPAIR artifacts",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if sys.version_info < (3, 9):
        print("ERROR Python 3.9 or newer is required.", file=sys.stderr)
        return 2

    missing = [
        package
        for package in ("jsonschema", "referencing")
        if importlib.util.find_spec(package) is None
    ]
    if missing:
        print(
            "ERROR missing validation dependencies: "
            + ", ".join(missing)
            + ". Install them with: python -m pip install -r requirements-dev.txt",
            file=sys.stderr,
        )
        return 2

    try:
        validate_json_syntax()
        run_suite(
            "BuildChecker FULL_CHECK contract",
            "contracts/examples/full-check/validate_examples.py",
        )
        run_suite(
            "EChecker INCREMENTAL_CHECK contract",
            "contracts/examples/incremental-check/validate_examples.py",
        )
        suites = 2
        if args.online:
            run_suite("B06 REPAIR interoperability baseline", "scripts/validate_b06_interop.py")
            suites += 1
    except (json.JSONDecodeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"\nFAIL project validation: {exc}", file=sys.stderr)
        return 1

    mode = "online" if args.online else "offline"
    print(f"\nPASS A06 E2 project validation: {suites} suites ({mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
