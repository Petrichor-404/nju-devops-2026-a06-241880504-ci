#!/usr/bin/env bash
# A06/241880504: pin the image and preserve source identity for every run.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=${1:?Usage: bash ci/run_e11e12.sh work/NEW BASE BODY TARGET}
BASE=${2:?Full baseline commit required}
BODY=${3:?Full body-change commit required}
TARGET=${4:?Full header-change commit required}
ROOT=$PWD
OUT_ABS=$(realpath -m "$OUT")
case "$OUT_ABS" in "$ROOT"/work/*) ;; *) echo 'OUT must be below work/' >&2; exit 2;; esac
test ! -e "$OUT_ABS" || { echo 'OUT must be new' >&2; exit 2; }
mkdir -p "$OUT_ABS"
OUT=${OUT_ABS#"$ROOT"/}
SID=$(git config --local user.name)
[[ "$SID" =~ ^[0-9]{6,16}$ ]] || { echo 'Set numeric local Git user.name'; exit 2; }
IMAGE=${IMAGE:-course-e11e12:$SID}
IMAGE_ID=$(docker image inspect "$IMAGE" --format '{{.Id}}')
git rev-parse HEAD > "$OUT/student-source-commit.txt"
git status --short > "$OUT/source-status.txt"
git ls-files -z labs/e11e12 labs/e8e10/lab.py ci/run_e11e12.sh run_e11e12.py experiments/e11e12 | xargs -0 sha256sum > "$OUT/source-sha256.txt"
printf '%s\n' "$IMAGE_ID" > "$OUT/environment-image-id.txt"
docker run --rm --network none "$IMAGE_ID" cat /opt/toolchain.lock > "$OUT/toolchain.lock"
COMMON=(--rm --cap-add SYS_PTRACE --user "$(id -u):$(id -g)" -e HOME=/tmp
  -e PYTHONPATH=/course/labs/e11e12:/course/labs/e8e10:/course/labs/e11e12/vendor:/app
  -v "$ROOT:/course" -w /course)
docker run "${COMMON[@]}" --network none "$IMAGE_ID" python3 -m unittest discover -s labs/e11e12 -p 'test_*.py' -v > "$OUT/unit-tests.log" 2>&1
cat "$OUT/unit-tests.log"
docker run "${COMMON[@]}" --network none "$IMAGE_ID" python3 -m unittest discover -s labs/e8e10 -p 'test_*.py' -v > "$OUT/e8e10-regression.log" 2>&1
cat "$OUT/e8e10-regression.log"
docker run "${COMMON[@]}" --network bridge --group-add "$(stat -c %g /var/run/docker.sock)" -v /var/run/docker.sock:/var/run/docker.sock "$IMAGE_ID" python3 labs/e11e12/run_wangzikuan.py --out "$OUT/evidence" --real-base "$BASE" --real-body "$BODY" --real-target "$TARGET" > "$OUT/experiments.log" 2>&1
cat "$OUT/experiments.log"
python3 - "$OUT" "$SID" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
gate=json.loads((p/'evidence/gate.json').read_text())
(p/'run-result.json').write_text(json.dumps({
    'student':sys.argv[2],'track':'A','passed':gate['passed'],
    'source_commit':(p/'student-source-commit.txt').read_text().strip(),
    'image_id':(p/'environment-image-id.txt').read_text().strip(),
    'exit_code':0,'end_to_end_runs':len(gate['cases']),
    'negative_contracts':gate['negative_contracts'],
},indent=2)+'\n')
PY
printf 'E11_E12_EXIT_CODE=0\n'
