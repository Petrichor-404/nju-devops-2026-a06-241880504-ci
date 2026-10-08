#!/usr/bin/env python3
"""Check the three places a secret can leak: tracked files, Git history, image layers.

对应 E4 课件的三次检查：仓库里有没有被跟踪的 .env、历史里有没有 Key、镜像每层的构建命令
是否带着 Key。输出只显示命中的前 4 个字符；其余用掩码代替。发现高危命中时以非零码退出。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HIGH_CONFIDENCE = {
    "openai_style_key": re.compile(r"sk-[A-Za-z0-9]{20,}"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
}
REVIEW_ONLY = {
    "assignment_like": re.compile(r"(?i)(api[_-]?key|secret|passwd|password|token)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{16,}"),
}


def mask(text: str) -> str:
    return text[:4] + "…" + f"({len(text)} chars)"


def git(*args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError("Git scan command failed (exit {})".format(proc.returncode))
    return proc.stdout


def is_work_tree() -> bool:
    """False when ROOT is a plain copy (for example a submission folder) rather than a clone."""
    if shutil.which("git") is None:
        return False
    proc = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"], cwd=ROOT, capture_output=True, text=True, check=False, timeout=30
    )
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def check_tracked_files() -> tuple[str, list[str]]:
    if not is_work_tree():
        return "NOT CHECKED", ["not a Git working tree: copy the repository or clone it to run this check"]
    tracked = git("ls-files", "--cached", "--others", "--exclude-standard").splitlines()
    offenders = [path for path in tracked if Path(path).name in (".env", ".env.local")]
    ignores_env = any(line.strip() in (".env", "/.env", "*.env") for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
    detail = [f"tracked and non-ignored untracked files: {len(tracked)}", f".gitignore ignores .env: {ignores_env}"]
    if offenders:
        detail.append("tracked .env files: " + ", ".join(offenders))
        return "FAIL", detail
    status = "PASS" if ignores_env else "FAIL"
    for relative in tracked:
        path = ROOT / relative
        if not path.is_file():
            continue
        content = path.read_bytes().decode("utf-8", errors="replace")
        for name, pattern in HIGH_CONFIDENCE.items():
            for match in pattern.finditer(content):
                detail.append(f"{relative}: {name}: {mask(match.group(0))}")
                status = "FAIL"
    return status, detail


def check_history() -> tuple[str, list[str]]:
    if not is_work_tree():
        return "NOT CHECKED", ["not a Git working tree: copy the repository or clone it to run this check"]
    history = git("log", "--all", "-p", "--no-color")
    detail = [f"history bytes scanned: {len(history)}"]
    status = "PASS"
    for name, pattern in HIGH_CONFIDENCE.items():
        hits = {mask(match.group(0)) for match in pattern.finditer(history)}
        if hits:
            status = "FAIL"
            detail.append(f"{name}: {', '.join(sorted(hits))}")
    for name, pattern in REVIEW_ONLY.items():
        hits = {mask(match.group(0).replace("\n", " ")) for match in pattern.finditer(history)}
        if hits:
            detail.append(f"REVIEW {name}: {', '.join(sorted(hits)[:5])}")
    return status, detail


def check_image(image: str | None) -> tuple[str, list[str]]:
    if shutil.which("docker") is None:
        return "NOT CHECKED", ["docker is not available on this host; run this check on the group server"]
    if not image:
        return "NOT CHECKED", ["no image name given (--image)"]
    probe = subprocess.run(["docker", "image", "inspect", image], capture_output=True, text=True, check=False, timeout=30)
    if probe.returncode != 0:
        return "NOT CHECKED", [f"image {image} is not present locally"]
    result = subprocess.run(["docker", "history", "--no-trunc", "--format", "{{.CreatedBy}}", image],
                            capture_output=True, text=True, check=False, timeout=30)
    if result.returncode != 0:
        return "ERROR", ["docker history failed; image command history was not scanned"]
    history = result.stdout
    detail = [f"image: {image}", f"history bytes scanned: {len(history)}"]
    status = "PASS"
    for name, pattern in {**HIGH_CONFIDENCE, **REVIEW_ONLY}.items():
        hits = {mask(match.group(0)) for match in pattern.finditer(history)}
        if hits:
            status = "FAIL" if name in HIGH_CONFIDENCE else status
            detail.append(f"{name}: {', '.join(sorted(hits))}")
    return status, detail


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, help="写入报告路径；省略时打印到标准输出")
    parser.add_argument("--image", help="要检查的镜像名；需要本机有 Docker 引擎")
    parser.add_argument("--json", action="store_true", help="输出 JSON 而不是文本")
    args = parser.parse_args()

    checks = {}
    for name, action in (("workspace_and_git_index", check_tracked_files),
                         ("git_history", check_history),
                         ("container_image", lambda: check_image(args.image))):
        try:
            checks[name] = action()
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            checks[name] = ("ERROR", [type(exc).__name__ + ": scan could not complete"])
    failed = [name for name, (status, _) in checks.items() if status == "FAIL"]
    incomplete = [name for name, (status, _) in checks.items() if status not in ("PASS", "FAIL")]
    try:
        commit = git("rev-parse", "HEAD").strip() if is_work_tree() else None
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        commit = None
    document = {
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repository_commit": commit,
        "checks": {name: {"status": status, "detail": detail} for name, (status, detail) in checks.items()},
        "result": "FAIL" if failed else ("INCOMPLETE" if incomplete else "PASS"),
        "failed_checks": failed,
        "incomplete_checks": incomplete,
    }

    if args.json:
        text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    else:
        lines = [f"secret scan @ {document['captured_at']}  (commit {document['repository_commit'] or 'not a Git working tree'})", ""]
        for name, entry in document["checks"].items():
            lines.append(f"[{entry['status']:11}] {name}")
            lines.extend(f"    {line}" for line in entry["detail"])
        lines += ["", f"RESULT: {document['result']}"]
        text = "\n".join(lines) + "\n"

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")

    print(f"secret_scan: {document['result']}", file=sys.stderr)
    return 1 if failed or incomplete else 0


if __name__ == "__main__":
    raise SystemExit(main())
