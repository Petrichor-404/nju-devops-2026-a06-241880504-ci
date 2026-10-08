#!/usr/bin/env python3
"""Turn a directory of downloaded distributions into a hashed requirements lock.

`make lock` 先用 pip download 解析依赖并下载全部发行包，再由本脚本按文件名取出
`name==version` 与 sha256，生成可用 `pip install --require-hashes` 安装的锁文件。
输出按包名排序，重跑同一批轮子得到同样的文件。
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

ARCHIVE_SUFFIXES = (".whl", ".tar.gz", ".zip")
HEADER = [
    "# 由 `make lock` 生成：先 pip download 解析依赖，再由 scripts/lock_dependencies.py 计算哈希。",
    "# 用法：python -m pip install --require-hashes -r requirements-dev.lock",
    "# 需要升级依赖时改 requirements-dev.in，重新执行 make lock，并在提交说明里写清改动原因。",
]


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def parse_name_version(filename: str) -> tuple[str, str]:
    if filename.endswith(".whl"):
        stem = filename[: -len(".whl")]
        name, version = stem.split("-")[0], stem.split("-")[1]
    else:
        suffix = next(item for item in ARCHIVE_SUFFIXES if filename.endswith(item))
        stem = filename[: -len(suffix)]
        name, version = stem.rsplit("-", 1)
    return name.replace("_", "-").lower(), version


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wheels", type=Path, required=True, help="pip download 的输出目录")
    parser.add_argument("--output", type=Path, required=True, help="锁文件路径")
    args = parser.parse_args()

    files = sorted(path for path in args.wheels.iterdir() if path.is_file() and path.name.endswith(ARCHIVE_SUFFIXES))
    if not files:
        raise SystemExit(f"no distributions found under {args.wheels}; run pip download first")

    packages: dict[tuple[str, str], set[str]] = {}
    for path in files:
        name, version = parse_name_version(path.name)
        packages.setdefault((name, version), set()).add(digest(path))

    lines = list(HEADER)
    for (name, version), hashes in sorted(packages.items()):
        joined = " ".join(f"--hash=sha256:{value}" for value in sorted(hashes))
        lines.append(f"{name}=={version} {joined}")

    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"lock file written: {args.output} ({len(packages)} packages, {len(files)} distributions)")
    if re.search(r"^[a-z0-9.-]+==", (args.output.read_text(encoding="utf-8")), flags=re.M) is None:
        raise SystemExit("lock file has no pinned packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
