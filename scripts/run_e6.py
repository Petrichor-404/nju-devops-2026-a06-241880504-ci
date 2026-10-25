"""Run the A-track E06 detector on the Linux course host."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def save_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help="Fresh directory below work/")
    parser.add_argument("--image", default="e6-buildchecker:241880099")
    parser.add_argument("--fixed", action="store_true")
    args = parser.parse_args(argv)
    if sys.platform != "linux":
        parser.error("Run on the Linux course host after SSH login")
    output = (ROOT / args.out).resolve()
    if ROOT / "work" not in output.parents:
        parser.error("Keep results below this repository work/ directory")
    output.mkdir(parents=True, exist_ok=False)
    fixture = output / "fixture"
    shutil.copytree(ROOT / "fixtures/md-rd", fixture)
    if args.fixed:
        makefile = fixture / "Makefile"
        text = makefile.read_text(encoding="utf-8")
        original = "main.o: main.c unused.h"
        if text.count(original) != 1:
            raise ValueError("Review the fixture before applying the E06 repair")
        makefile.write_text(
            text.replace(original, "main.o: main.c config.h", 1),
            encoding="utf-8",
        )
    image = json.loads(subprocess.check_output(
        ["docker", "image", "inspect", args.image], text=True,
    ))[0]
    save_json(output / "image.json", image)
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
    ).strip()
    source_files = [Path(__file__).resolve()]
    source_files += sorted((ROOT / "services/buildchecker/buildchecker").glob("*.py"))
    save_json(output / "invocation.json", {
        "stage": "E06",
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": commit,
        "source_sha256": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source_files
        },
        "image_id": image["Id"],
        "fixed": args.fixed,
    })
    evidence = output / "evidence"
    evidence.mkdir()
    cid_file = output / "container-id.txt"
    command = [
        "docker", "run", "--rm", "--network", "none",
        "--user", f"{os.getuid()}:{os.getgid()}", "--env", "HOME=/tmp",
        "--cap-add", "SYS_PTRACE", "--cidfile", str(cid_file),
        "--mount", f"type=bind,src={fixture},dst=/fixture,readonly",
        "--mount", f"type=bind,src={evidence},dst=/evidence",
        image["Id"], "python3", "-m", "buildchecker", "full-check",
        "--fixture", "/fixture", "--out", "/evidence", "--fail-on-findings",
    ]
    save_json(output / "command.json", command)
    with (output / "stdout.log").open("w") as stdout, \
            (output / "stderr.log").open("w") as stderr:
        try:
            code = subprocess.run(
                command, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=180,
            ).returncode
        except subprocess.TimeoutExpired:
            code = 124
            if cid_file.exists():
                container_id = cid_file.read_text().strip()
                if len(container_id) == 64 and all(c in "0123456789abcdef" for c in container_id):
                    subprocess.run(
                        ["docker", "rm", "-f", container_id],
                        stdout=stderr, stderr=stderr, timeout=20,
                    )
    report_path = evidence / "findings.json"
    report = json.loads(report_path.read_text()) if report_path.exists() else {}
    result = {
        "exit_code": code,
        "status": report.get("status", "FAILED"),
        "findings_count": len(report.get("findings", [])),
        "evidence_directory": str(evidence),
    }
    save_json(output / "run-result.json", result)
    print(json.dumps(result, indent=2))
    if report.get("status") != "SUCCEEDED":
        return code or 1
    expected = 1 if report["findings"] else 0
    return code if code == expected else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"ERROR: {exc}")
