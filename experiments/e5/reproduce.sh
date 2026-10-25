#!/usr/bin/env bash
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$root"
out=${1:-work/e5-$(date -u +%Y%m%dT%H%M%SZ)}
image=${2:-e4-buildchecker:241880099}
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)
mkdir "$out/evidence"

git rev-parse HEAD > "$out/source-commit.txt"
git status --short > "$out/source-status.txt"
git branch --show-current > "$out/source-branch.txt"
sha256sum experiments/e5/reproduce.sh fixtures/md-rd/* > "$out/input-sha256.txt"
cp experiments/e5/reproduce.sh "$out/reproduce.sh"
cp /etc/os-release "$out/os-release.txt"
uname -a > "$out/kernel.txt"
docker image inspect "$image" > "$out/image.json"
image_id=$(docker image inspect --format '{{.Id}}' "$image")
docker run --rm --network none "$image_id" \
    cat /opt/toolchain.lock > "$out/toolchain.lock"

# E5 commands follow the A-track student package's lab_cloud.py.
set +e
docker run --rm --network none \
    --user "$(id -u):$(id -g)" \
    --env HOME=/tmp \
    --cap-add SYS_PTRACE \
    --mount "type=bind,src=$root/fixtures/md-rd,dst=/fixture,readonly" \
    --mount "type=bind,src=$out/evidence,dst=/evidence" \
    "$image_id" bash -eu -c '
        cp -R /fixture/. /evidence/
        cd /evidence
        mkdir trace
        make clean
        strace -ff -s 4096 -o trace/t \
            -e trace=%file,%process make -p app \
            > make-db.txt 2> build-stderr.log
        ./app > program-output.txt
        grep -n config.h trace/t.*
        grep -n "^main.o:" make-db.txt
        cat program-output.txt
    ' > "$out/stdout.log" 2> "$out/stderr.log"
code=$?
set -e
printf '%s\n' "$code" > "$out/exit-code.txt"
cat "$out/stdout.log"
cat "$out/stderr.log" >&2
printf 'E5_EXIT_CODE=%s\nEVIDENCE_DIR=%s\n' "$code" "$out"
exit "$code"
