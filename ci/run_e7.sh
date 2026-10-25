#!/usr/bin/env bash
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
out=${1:-work/e7-ci-$(date -u +%Y%m%dT%H%M%SZ)}
image=${IMAGE:-e7-buildchecker:241880099}
runtime=${E7_RUNTIME:-docker}
case "$runtime" in
    docker|native) ;;
    *) printf 'Unsupported E7_RUNTIME: %s\n' "$runtime" >&2; exit 2 ;;
esac
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)

finish() {
    code=$?
    trap - EXIT
    printf '{"exit_code":%d}\n' "$code" > "$out/ci-result.json"
    if ! tar -czf "$out.tar.gz" -C "$out" .; then
        code=1
    fi
    exit "$code"
}
trap finish EXIT

git rev-parse HEAD > "$out/commit.txt"
git status --short > "$out/source-status.txt"
sha256sum ci/run_e7.sh scripts/run_e7_a_gate.py \
    services/buildchecker/buildchecker/*.py \
    services/buildchecker/tests/*.py tests/e7/*.py > "$out/source-sha256.txt"
if [[ "$runtime" == docker ]]; then
    docker version > "$out/docker-version.txt"
else
    {
        python3 --version
        gcc --version
        make --version
        strace --version
    } > "$out/tool-versions.txt" 2>&1
fi
python3 -m compileall -q \
    services/buildchecker/buildchecker scripts/run_e7_a_gate.py tests/e7
python3 -m unittest discover -s tests/e7 -v 2>&1 | tee "$out/oracle-tests.log"
python3 scripts/secret_scan.py . --history 2>&1 | tee "$out/source-scan.log"
if [[ "$runtime" == docker ]]; then
    docker build --progress=plain \
        -f services/buildchecker/Dockerfile \
        -t "$image" . 2>&1 | tee "$out/build.log"
    docker image inspect "$image" > "$out/image.json"
    python3 scripts/secret_scan.py . --image "$image" 2>&1 | tee "$out/image-scan.log"
fi

args=()
if [[ ${FAIL_DEMO:-false} == true ]]; then
    args+=(--inject-bad-oracle)
fi
python3 scripts/run_e7_a_gate.py \
    --runtime "$runtime" \
    --image "$image" \
    --out "$out/gate" \
    "${args[@]}" 2>&1 | tee "$out/gate-console.log"
