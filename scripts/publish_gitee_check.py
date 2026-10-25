"""Publish a verified cloud run from a trusted local controller."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen


REPOSITORY = "yuisawe/nju-devops-2026-a06"
API = f"https://gitee.com/api/v5/repos/{REPOSITORY}"
NAME = "e7-a-quality-gate"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-record", type=Path, required=True)
    parser.add_argument("--pull", type=int, default=1)
    parser.add_argument("--token-file", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    record = json.loads(args.run_record.read_text(encoding="utf-8"))
    sha = record["head_sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Run record requires a full commit SHA")
    gate = record["gate_result"]
    expected = {
        "unit-tests", "original-1", "original-2", "original-3",
        "fixed", "build-failed", "unsupported", "timeout",
    }
    if len(gate["cases"]) != 8 or {case["case"] for case in gate["cases"]} != expected:
        raise ValueError("Run record requires all eight gate cases")
    passed = all(case["passed"] for case in gate["cases"])
    if passed != gate["passed"] or passed != (record["ci_exit_code"] == 0):
        raise ValueError("Gate cases, summary and CI exit code disagree")
    details = record["details_url"]
    if not details.startswith(f"https://gitee.com/{REPOSITORY}/gitee_go/pipelines/builds/"):
        raise ValueError("Run URL must identify this repository's Gitee build")
    create = {
        "name": NAME, "head_sha": sha,
        "status": "in_progress", "details_url": details,
    }
    complete = {
        "name": NAME, "status": "completed",
        "conclusion": "success" if passed else "failure",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "output": {
            "title": "E7 eight-case quality gate",
            "summary": json.dumps(gate, ensure_ascii=False),
        },
    }
    if args.dry_run:
        result = {"create": create, "complete": complete}
    else:
        if args.token_file is None:
            parser.error("Provide the local credential file for publishing")
        credential = args.token_file.read_text(encoding="utf-8").strip()

        def request(method, path, data=None):
            body = None if data is None else json.dumps(data).encode("utf-8")
            call = Request(
                API + path, data=body, method=method,
                headers={
                    "Authorization": "Bearer " + credential,
                    "Content-Type": "application/json",
                    "User-Agent": "e7-trusted-controller",
                },
            )
            try:
                with urlopen(call, timeout=30) as response:
                    return json.load(response)
            except HTTPError as exc:
                raise RuntimeError(f"Gitee {method} {path}: HTTP {exc.code}") from None

        pull = request("GET", f"/pulls/{args.pull}")
        if pull["head"]["sha"] != sha:
            raise ValueError("PR head changed; verify the newest build before publishing")
        request("GET", f"/commits/{sha}/check-runs")
        check = request("POST", "/check-runs", create)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(check, indent=2) + "\n", encoding="utf-8")
        result = request("PATCH", f"/check-runs/{check['id']}", complete)
        if result["status"] != "completed" or result["conclusion"] != complete["conclusion"]:
            raise ValueError("Gitee check completion differs from the verified run")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{NAME}: {complete['conclusion']} ({sha}); record: {args.out}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
