#!/usr/bin/env python3
"""Record host and repository identity for one E4 run.

Writes env.json (E4 最低交付的“环境记录”)，并就地给出可读的告警：缺少 Docker 引擎、
Git 提交身份不是学号、.env 权限过宽。它只报告，不修改任何配置。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def capture(argv: list[str], cwd: Path | None = None) -> str | None:
    if shutil.which(argv[0]) is None:
        return None
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    text = (proc.stdout or proc.stderr).strip()
    return text.splitlines()[0].strip() if text else None


def docker_server_version() -> str | None:
    if shutil.which("docker") is None:
        return None
    proc = subprocess.run(
        ["docker", "version", "--format", "{{.Server.Version}}"], capture_output=True, text=True, check=False
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return proc.stdout.strip()


def git_config(key: str) -> dict:
    value = capture(["git", "config", "--get", key], cwd=ROOT)
    local = capture(["git", "config", "--local", "--get", key], cwd=ROOT)
    return {"value": value, "set_locally": local is not None}


def in_container() -> bool:
    return Path("/.dockerenv").exists()


def is_tracked(relative_path: str) -> bool:
    """True only when git reports the path as tracked (exit code 0)."""
    if shutil.which("git") is None:
        return False
    proc = subprocess.run(
        ["git", "ls-files", "--error-unmatch", relative_path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def collect() -> tuple[dict, list[str]]:
    warnings: list[str] = []
    name = git_config("user.name")
    email = git_config("user.email")
    env_file = ROOT / ".env"
    document = {
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hostname": platform.node(),
        "os": platform.platform(),
        "kernel": capture(["uname", "-a"]),
        "architecture": platform.machine(),
        "cpu_count": os.cpu_count(),
        "in_container": in_container(),
        "python": sys.version.split()[0],
        "git": capture(["git", "--version"]),
        "gnu_make": capture(["make", "--version"]),
        "docker_client": capture(["docker", "--version"]),
        "docker_server": docker_server_version(),
        "git_identity": {"name": name["value"], "email": email["value"],
                         "name_set_locally": name["set_locally"], "email_set_locally": email["set_locally"]},
        "env_file": {
            "exists": env_file.exists(),
            "mode": oct(env_file.stat().st_mode & 0o777) if env_file.exists() else None,
            "tracked": "y" if is_tracked(".env") else "n",
        },
        "repository": {
            "path": str(ROOT),
            "commit": capture(["git", "rev-parse", "HEAD"], cwd=ROOT),
            "branch": capture(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT),
            "working_tree_dirty": bool(capture(["git", "status", "--porcelain"], cwd=ROOT)),
        },
    }
    # Identify actual local inputs even before a commit exists; no secret contents are emitted.
    paths = [ROOT / name for name in ("Dockerfile", "compose.yaml", "Makefile", "requirements-dev.lock")]
    for directory in ("services", "scripts", "experiments/e3/fixtures/md-rd"):
        paths.extend(path for path in (ROOT / directory).rglob("*")
                     if path.is_file() and "__pycache__" not in path.parts and ".pytest_cache" not in path.parts)
    document["source_sha256"] = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in sorted(paths) if path.is_file()}

    if document["docker_server"] is None:
        warnings.append("Docker 引擎不可用：make build / test / smoke 无法在本机完成，见 docs/e4/ENVIRONMENT.md")
    identity = name["value"] or ""
    if not re.fullmatch(r"\d{6,}", identity):
        warnings.append(
            f"Git user.name 是 {identity!r}，不是学号；E4 要求提交身份统一用学号，请在服务器上执行 "
            "git config user.name <学号>（只对本仓库生效）"
        )
    if not name["set_locally"]:
        warnings.append("Git 身份不是本仓库的 local 配置，可能来自共享的 --global 设置")
    if document["env_file"]["exists"] and document["env_file"]["mode"] not in (None, "0o600"):
        warnings.append(f".env 权限是 {document['env_file']['mode']}，建议 chmod 600 .env")
    if document["env_file"]["tracked"] == "y":
        warnings.append(".env 已被 Git 跟踪，必须移除并作废其中的 Key")
    return document, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, help="写入路径；省略时打印到标准输出")
    parser.add_argument("--strict", action="store_true", help="有告警时以非零码退出")
    args = parser.parse_args()

    document, warnings = collect()
    document["warnings"] = warnings
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")

    for warning in warnings:
        print(f"WARN {warning}", file=sys.stderr)
    print(f"doctor: {len(warnings)} warning(s)", file=sys.stderr)
    return 1 if warnings and args.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
