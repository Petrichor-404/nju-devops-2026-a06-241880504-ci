"""E4 BuildChecker CLI: describe the skeleton or run a real toolchain smoke."""

import argparse
import json
import math
from pathlib import Path

from buildchecker import __version__
from buildchecker.smoke import smoke


def main(argv=None):
    parser = argparse.ArgumentParser(prog="buildchecker")
    parser.add_argument("--version", action="version", version="buildchecker " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("info", help="show the current implementation boundary")
    run = sub.add_parser("smoke", help="build and trace the E3 fixture; does not detect MD/RD")
    run.add_argument("--output", type=Path, required=True, help="new evidence directory")
    run.add_argument("--fixture", type=Path, help="override the E3 fixture location")
    run.add_argument("--timeout", type=float, default=60, help="total smoke deadline in seconds")
    args = parser.parse_args(argv)
    if args.command == "info":
        print(json.dumps({"service": "BuildChecker", "stage": "E4", "version": __version__,
                          "detector_implemented": False, "commands": ["info", "smoke"]}))
        return 0
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    try:
        report = smoke(args.output, args.fixture, args.timeout)
    except OSError as exc:
        report = {"status": "FAILED", "error": str(exc), "detector_implemented": False}
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
