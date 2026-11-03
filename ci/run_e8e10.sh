#!/usr/bin/env bash
# Wang Zikuan (241880504): identical local/server/CI A-track verification.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=${1:?Usage: bash ci/run_e8e10.sh work/NEW_DIRECTORY}
ROOT=$PWD
OUT_ABS=$(realpath -m "$OUT")
case "$OUT_ABS" in "$ROOT"/work/*) ;; *) echo 'OUT must be inside work/' >&2; exit 2;; esac
test ! -e "$OUT_ABS" || { echo 'OUT must be new' >&2; exit 2; }
mkdir -p "$OUT_ABS"
OUT=${OUT_ABS#"$ROOT"/}
IMAGE=${IMAGE:-course-e8e10:241880504}
IMAGE_ID=$(docker image inspect "$IMAGE" --format '{{.Id}}')
git rev-parse HEAD > "$OUT/student-source-commit.txt"
git status --short > "$OUT/source-status.txt"
printf '%s\n' "$IMAGE_ID" > "$OUT/environment-image-id.txt"
git ls-files -z labs/e8e10 ci/run_e8e10.sh run_lab.py | xargs -0 sha256sum > "$OUT/source-sha256.txt"
docker run --rm --network none "$IMAGE_ID" cat /opt/toolchain.lock > "$OUT/toolchain.lock"
CONTAINER=(docker run --rm --network none --cap-add SYS_PTRACE
  --user "$(id -u):$(id -g)" -e HOME=/tmp
  -e PYTHONPATH=/course/labs/e8e10:/app
  -v "$ROOT:/course" -w /course "$IMAGE_ID")
set +e
"${CONTAINER[@]}" python3 -m unittest discover -s labs/e8e10 -p 'test_*.py' -v > "$OUT/unit-tests.log" 2>&1
UNIT_CODE=$?
printf 'TEST_EXIT_CODE=%s\n' "$UNIT_CODE" >> "$OUT/unit-tests.log"
cat "$OUT/unit-tests.log"
LAB_CODE=125
if [ "$UNIT_CODE" -eq 0 ]; then
  "${CONTAINER[@]}" python3 labs/e8e10/run_wangzikuan.py --out "$OUT/evidence" > "$OUT/experiments.log" 2>&1
  LAB_CODE=$?
  cat "$OUT/experiments.log"
  if [ "$LAB_CODE" -eq 0 ]; then
    "${CONTAINER[@]}" python3 labs/e8e10/collect_handoff.py --e9 "$OUT/evidence/e9" --out "$OUT/evidence/handoff" > "$OUT/handoff.log" 2>&1
    LAB_CODE=$?
    cat "$OUT/handoff.log"
  fi
fi
set -e
printf 'LAB_EXIT_CODE=%s\n' "$LAB_CODE" >> "$OUT/experiments.log"
CODE=1
if [ "$UNIT_CODE" -eq 0 ] && [ "$LAB_CODE" -eq 0 ]; then CODE=0; fi
python3 - "$OUT" "$UNIT_CODE" "$LAB_CODE" "$CODE" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
record = {
    'student': '241880504', 'track': 'A',
    'source_commit': (p/'student-source-commit.txt').read_text().strip(),
    'image_id': (p/'environment-image-id.txt').read_text().strip(),
    'unit_exit_code': int(sys.argv[2]), 'lab_exit_code': int(sys.argv[3]),
    'exit_code': int(sys.argv[4]), 'passed': sys.argv[4] == '0',
}
(p/'run-result.json').write_text(json.dumps(record, indent=2)+'\n')
for stage in ['e8', 'e9', 'e10', 'extensions']:
    target = p/'evidence'/stage
    if target.is_dir():
        for name in ['student-source-commit.txt', 'environment-image-id.txt']:
            (target/name).write_bytes((p/name).read_bytes())
PY
tar --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' -czf "$OUT.tar.gz" "$OUT"
printf 'E8_E10_EXIT_CODE=%s\nARCHIVE=%s.tar.gz\n' "$CODE" "$OUT"
exit "$CODE"
