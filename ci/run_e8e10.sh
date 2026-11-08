#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT=${1:-work/e8e10-ci}
[[ "$OUT" == work/* && ! -e "$OUT" ]] || { echo 'Choose a fresh work/ directory'; exit 1; }
mkdir -p "$OUT"
archive_evidence() {
  result=$?
  tar --exclude=.git --exclude=__pycache__ -czf "${OUT}.tar.gz" "$OUT" || true
  exit "$result"
}
trap archive_evidence EXIT
export PYTHONPATH="$PWD/labs/e8e10:$PWD/labs/e8e10/environment/services/buildchecker"
git rev-parse HEAD > "$OUT/student-source-commit.txt"
python3 --version > "$OUT/toolchain.txt"
gcc --version >> "$OUT/toolchain.txt"
make --version >> "$OUT/toolchain.txt"
strace --version >> "$OUT/toolchain.txt"
python3 -m unittest discover -s labs/e8e10 -p 'test_*.py' -v > "$OUT/unit-tests.log" 2>&1
for track in A B; do
  for stage in e8 e9 e10; do
    python3 labs/e8e10/lab.py "$stage" --track "$track" --out "$OUT/$track-$stage" > "$OUT/$track-$stage.log" 2>&1
  done
done
for stage in e8 e9 e10; do
  git -C "$OUT/A-$stage/project" bundle create \
    "$PWD/$OUT/A-$stage/project.bundle" --all
done
if test -f labs/e8e10/student_241880538.py; then
  python3 labs/e8e10/student_241880538.py --out "$OUT/student-extension" > "$OUT/student-extension.log" 2>&1
fi
if test -f labs/e8e10/run_wangzikuan.py; then
  python3 labs/e8e10/run_wangzikuan.py --out "$OUT/wangzikuan" > "$OUT/wangzikuan.log" 2>&1
  python3 labs/e8e10/collect_handoff.py --e9 "$OUT/wangzikuan/e9" --out "$OUT/wangzikuan/handoff" > "$OUT/handoff.log" 2>&1
fi
printf '{"passed":true,"tracks":["A","B"]}\n' > "$OUT/ci-gate.json"
cat "$OUT/ci-gate.json"
