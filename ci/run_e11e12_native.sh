#!/usr/bin/env bash
# Gitee native coverage; Docker replay is verified separately on the cloud host.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=${1:-work/e11e12-native-ci}
[[ "$OUT" == work/* && ! -e "$OUT" ]] || { echo 'Choose a fresh work/ directory'; exit 2; }
mkdir -p "$OUT"
archive_evidence() {
  result=$?
  tar --exclude=.git --exclude=__pycache__ -czf "${OUT}.tar.gz" "$OUT"
  exit "$result"
}
trap archive_evidence EXIT
export PYTHONPATH="$PWD/labs/e11e12:$PWD/labs/e8e10:$PWD/labs/e11e12/vendor:$PWD/labs/e11e12/environment/services/buildchecker"
export PYTHONDONTWRITEBYTECODE=1
git rev-parse HEAD > "$OUT/student-source-commit.txt"
python3 --version > "$OUT/toolchain.txt"
gcc --version >> "$OUT/toolchain.txt"
make --version >> "$OUT/toolchain.txt"
strace --version >> "$OUT/toolchain.txt"
python3 -m unittest discover -s labs/e11e12 -p 'test_*.py' -v > "$OUT/contracts.log" 2>&1
python3 -m unittest discover -s labs/e8e10 -p 'test_*.py' -v > "$OUT/e8e10-regression.log" 2>&1
python3 - "$OUT" <<'PY'
import json,sys
from pathlib import Path
import pipeline
from run_wangzikuan import verify_result
from run_cailiyang import BASE,TARGET
out=Path(sys.argv[1]).resolve()
rows=[]
for name,base,target in [
    ('body','085fe6f3dbcdf75b7bad6d38f18abc635c90fd0f','7b0b556ddffaeb489b402ae30e1013da76665259'),
    ('include','7b0b556ddffaeb489b402ae30e1013da76665259',BASE),
    ('removal',BASE,TARGET)]:
    result=pipeline.execute({'mode':'e11-a','repo':str(pipeline.ROOT),
        'base':base,'target':target,'project_subdir':'experiments/e11e12/dependency-counter'},out/name)
    verify_result(out/name,['full-check','incremental-check'])
    current=json.loads((out/name/'incremental-report.json').read_text())
    if name=='body':assert current['reused']==['main.o','helper.o'] and current['refreshed']==[]
    elif name=='include':assert current['added']==[['MISSING','helper.o','extra.h']]
    else:assert current['resolved']==[['MISSING','helper.o','extra.h']]
    rows.append({'case':name,'status':result['status'],'job_id':result['job_id'],'trace_id':result['trace_id']})
pipeline.save(out/'gate.json',{'passed':True,'scope':['contracts','E8-E10 unit regressions','E11-A real-commit integration'],
    'cases':rows,'docker_e11b_e12':'NOT_RUN in native CI; see cloud-host evidence'})
print('NATIVE_GATE_PASS: contracts, regressions, three E11-A real-commit cases')
PY
