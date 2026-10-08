#!/usr/bin/env python3
"""Summarise a recorded `docker image inspect` document for the build log.

`docker image inspect --format` 的模板要在 Makefile 与 shell 之间转义，容易出错；
这里改为把完整 JSON 记录到 image.json，再由本脚本读出需要的少量字段。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image-json", type=Path, required=True, help="docker image inspect 的输出")
    args = parser.parse_args()

    try:
        document = json.loads(args.image_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"image summary unavailable: {error}")
        return 1

    # `docker image inspect --format '{{json .}}'` prints one object; plain
    # `docker image inspect` prints an array. Accept both.
    if isinstance(document, list):
        if not document:
            print("image summary unavailable: inspect returned an empty document")
            return 1
        image = document[0]
    else:
        image = document
    if not isinstance(image, dict) or "Id" not in image:
        print(f"image summary unavailable: unexpected inspect document {type(image).__name__}")
        return 1
    digests = image.get("RepoDigests") or []
    print(f"image id: {image.get('Id')}")
    print(f"repo digests: {', '.join(digests) if digests else '(none: locally built image has no registry digest)'}")
    print(f"size bytes: {image.get('Size')}")
    print(f"config user: {(image.get('Config') or {}).get('User')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
