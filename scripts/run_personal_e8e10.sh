set -euo pipefail
cd /root/241880538/e8e10-20261103
mkdir -p work
source scripts/classroom_helpers.sh
lab_ready
lab_new_run e8 A
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys
from lab import fixture
out=Path(sys.argv[1]); fixture(out/'project')
print('CREATED',out/'project')
PY
pwd
cat "$OUT/student-source-commit.txt"
cat "$OUT/project/Makefile"
cat "$OUT/project/main.c"
cat "$OUT/project/config.h"
cat "$OUT/project/helper.c"
git -C "$OUT/project" log -1 --oneline
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys
from lab import scan,save
out=Path(sys.argv[1]); report=scan(out/'project')
save(out/'baseline.json',report)
print('actual =',report['actual'])
print('declared =',report['declared'])
print('findings =',report['findings'])
assert report['actual']['main.o']==['config.h','main.c']
assert {(f['type'],f['target'],f['dependency']) for f in report['findings']}=={
 ('MISSING','main.o','config.h'),('REDUNDANT','main.o','unused.h')}
print('BASELINE_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import json,sys
from lab import buildchecker,save
out=Path(sys.argv[1]); buildchecker(out/'project',out/'buildchecker')
r=json.loads((out/'baseline.json').read_text())
edges=json.loads((out/'buildchecker/actual-graph.json').read_text())
r['actual']={t:sorted({e['dependency'] for e in edges if e['target']==t}) for t in ['main.o','helper.o']}
r['baseline_source']='BuildChecker actual-graph.json projected to object targets'
save(out/'baseline.json',r)
print('BUILDCHECKER_BASELINE_PASS',r['actual'])
PY
cat "$OUT/buildchecker/findings.json"
grep -n 'main.o:' "$OUT/buildchecker/make-db.txt" | head -n 8
grep -n 'config.h' "$OUT/buildchecker/trace/"* | head -n 12
python3 -m json.tool "$OUT/baseline.json"
lab_python "$OUT" <<'PY'
from pathlib import Path
import json,sys
from lab import scan,save
out=Path(sys.argv[1]); old=json.loads((out/'baseline.json').read_text())
r=scan(out/'project',old);save(out/'incremental.json',r)
assert r['actual']==old['actual']
assert r['findings']==old['findings']
assert r['reused']==['main.o','helper.o'] and r['refreshed']==[]
print('REUSE_PASS',r['reused'],r['refreshed'])
PY
git -C "$OUT/project" status --short
printf 'A E8：main.o缺config.h，冗余unused.h；历史图来源为本次BuildChecker；未变化时两个目标复用。
' > "$OUT/结论.txt"
cat "$OUT/结论.txt"
ls "$OUT"
printf "%s\n" "$OUT" > work/last-e8-A.path
lab_ready
lab_new_run e9 A
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys
from lab import fixture
out=Path(sys.argv[1]); fixture(out/'project')
print('CREATED',out/'project')
PY
pwd
cat "$OUT/student-source-commit.txt"
cat "$OUT/project/Makefile"
cat "$OUT/project/main.c"
cat "$OUT/project/config.h"
cat "$OUT/project/helper.c"
git -C "$OUT/project" log -1 --oneline
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys
from lab import scan,save,run
out=Path(sys.argv[1]);p=out/'project'
(out/'C0-build.log').write_text(run(['make','app'],p))
save(out/'baseline.json',scan(p))
assert run(['./app'],p).strip()=='1'
print('C0_BUILD_AND_BASELINE_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys,time
from lab import commit,run
out=Path(sys.argv[1]);p=out/'project';time.sleep(1.05)
f=p/'main.c';f.write_text(f.read_text().replace('VALUE+helper()','VALUE+helper()+0'))
print('C1',commit(p,'C1 body change'))
(out/'C1-build.log').write_text(run(['make','app'],p))
print((out/'C1-build.log').read_text())
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import json,sys
from lab import scan,save
out=Path(sys.argv[1]);old=json.loads((out/'baseline.json').read_text())
r=scan(out/'project',old);save(out/'C1.json',r)
assert r['reused']==['main.o','helper.o'] and r['refreshed']==[]
assert r['findings']==old['findings'] and r['added']==[] and r['resolved']==[]
print('C1_REUSE_PASS',r['reused'])
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys,time
from lab import commit,run
out=Path(sys.argv[1]);p=out/'project';time.sleep(1.05)
f=p/'main.c';f.write_text('#include "extra.h"\n'+f.read_text())
print('C2',commit(p,'C2 include change'))
(out/'C2-build.log').write_text(run(['make','app'],p))
print((out/'C2-build.log').read_text())
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import json,sys
from lab import scan,save
out=Path(sys.argv[1]);old=json.loads((out/'C1.json').read_text())
r=scan(out/'project',old);save(out/'C2.json',r)
assert set(r['refreshed'])=={'main.o','helper.o'}
assert ['MISSING','main.o','extra.h'] in r['added']
assert 'extra.h' in r['actual']['main.o']
print('C2_REFRESH_PASS',r['added'])
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys
from lab import commit
out=Path(sys.argv[1]);p=out/'project';f=p/'Makefile'
f.write_text(f.read_text().replace('main.c unused.h','main.c unused.h config.h extra.h'))
print('C3',commit(p,'C3 repair declarations'))
print(f.read_text())
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import json,sys
from lab import scan,save
out=Path(sys.argv[1]);old=json.loads((out/'C2.json').read_text())
r=scan(out/'project',old);save(out/'C3.json',r)
assert r['reused']==['main.o','helper.o']
assert sorted(r['resolved'])==[['MISSING','main.o','config.h'],['MISSING','main.o','extra.h']]
assert r['findings']==[{'type':'REDUNDANT','target':'main.o','dependency':'unused.h'}]
print('C3_RESOLVED_PASS',r['resolved'])
PY
git -C "$OUT/project" log --oneline --reverse
python3 - "$OUT" <<'PY'
from pathlib import Path
import sys,json
out=Path(sys.argv[1])
for name in ['baseline','C1','C2','C3']:
 r=json.loads((out/(name+'.json')).read_text())
 print(name,r['commit'],r['reused'],r['refreshed'],r['added'],r['resolved'])
PY
printf "%s\n" "$OUT" > work/last-e9-A.path
lab_ready
lab_new_run e10 A
lab_python "$OUT" <<'PY'
from pathlib import Path
import sys
from lab import fixture,scan,save
out=Path(sys.argv[1])/'matrix';out.mkdir()
fixture(out/'project');save(out/'baseline.json',scan(out/'project'))
print('MATRIX_BASELINE_READY',out)
print((out/'project/Makefile').read_text())
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,json,sys
from lab import scan,save,commit
out=Path(sys.argv[1])/'matrix';p=out/'project'
previous=json.loads((out/'baseline.json').read_text())
print('NO_SOURCE_CHANGE')
rows=[]
for repeat in range(1,6):
 inc=scan(p,previous);full=scan(p)
 equal=all(inc[k]==full[k] for k in ['actual','declared','findings'])
 save(out/f'unchanged-r{repeat}-incremental.json',inc)
 save(out/f'unchanged-r{repeat}-full.json',full)
 assert equal,'unchanged: dependency graph or findings differ'
 row={'case':'unchanged','repeat':repeat,'equal':equal,'incremental_s':inc['elapsed_s'],'full_s':full['elapsed_s'],'reused':len(inc['reused']),'refreshed':len(inc['refreshed'])}
 rows.append(row);print(row)
with (out/'results.csv').open('a',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]))
 if f.tell()==0:writer.writeheader()
 writer.writerows(rows)
save(out/'unchanged.json',inc)
print('UNCHANGED_FIVE_REPEATS_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,json,sys
from lab import scan,save,commit
out=Path(sys.argv[1])/'matrix';p=out/'project'
previous=json.loads((out/'unchanged.json').read_text())
(p/'helper.c').write_text('int helper(void){return 0+0;}\n')
print('COMMIT',commit(p,'body'))
rows=[]
for repeat in range(1,6):
 inc=scan(p,previous);full=scan(p)
 equal=all(inc[k]==full[k] for k in ['actual','declared','findings'])
 save(out/f'body-r{repeat}-incremental.json',inc)
 save(out/f'body-r{repeat}-full.json',full)
 assert equal,'body: dependency graph or findings differ'
 row={'case':'body','repeat':repeat,'equal':equal,'incremental_s':inc['elapsed_s'],'full_s':full['elapsed_s'],'reused':len(inc['reused']),'refreshed':len(inc['refreshed'])}
 rows.append(row);print(row)
with (out/'results.csv').open('a',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]))
 if f.tell()==0:writer.writeheader()
 writer.writerows(rows)
save(out/'body.json',inc)
print('BODY_FIVE_REPEATS_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,json,sys
from lab import scan,save,commit
out=Path(sys.argv[1])/'matrix';p=out/'project'
previous=json.loads((out/'body.json').read_text())
(p/'main.c').write_text('#include "extra.h"\n'+(p/'main.c').read_text())
print('COMMIT',commit(p,'include'))
rows=[]
for repeat in range(1,6):
 inc=scan(p,previous);full=scan(p)
 equal=all(inc[k]==full[k] for k in ['actual','declared','findings'])
 save(out/f'include-r{repeat}-incremental.json',inc)
 save(out/f'include-r{repeat}-full.json',full)
 assert equal,'include: dependency graph or findings differ'
 row={'case':'include','repeat':repeat,'equal':equal,'incremental_s':inc['elapsed_s'],'full_s':full['elapsed_s'],'reused':len(inc['reused']),'refreshed':len(inc['refreshed'])}
 rows.append(row);print(row)
with (out/'results.csv').open('a',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]))
 if f.tell()==0:writer.writeheader()
 writer.writerows(rows)
save(out/'include.json',inc)
print('INCLUDE_FIVE_REPEATS_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,json,sys
from lab import scan,save,commit
out=Path(sys.argv[1])/'matrix';p=out/'project'
previous=json.loads((out/'include.json').read_text())
f=p/'Makefile';f.write_text(f.read_text().replace('main.c unused.h','main.c unused.h config.h extra.h'))
print('COMMIT',commit(p,'declaration'))
rows=[]
for repeat in range(1,6):
 inc=scan(p,previous);full=scan(p)
 equal=all(inc[k]==full[k] for k in ['actual','declared','findings'])
 save(out/f'declaration-r{repeat}-incremental.json',inc)
 save(out/f'declaration-r{repeat}-full.json',full)
 assert equal,'declaration: dependency graph or findings differ'
 row={'case':'declaration','repeat':repeat,'equal':equal,'incremental_s':inc['elapsed_s'],'full_s':full['elapsed_s'],'reused':len(inc['reused']),'refreshed':len(inc['refreshed'])}
 rows.append(row);print(row)
with (out/'results.csv').open('a',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]))
 if f.tell()==0:writer.writeheader()
 writer.writerows(rows)
save(out/'declaration.json',inc)
print('DECLARATION_FIVE_REPEATS_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,json,sys
from lab import scan,save,commit
out=Path(sys.argv[1])/'matrix';p=out/'project'
previous=json.loads((out/'declaration.json').read_text())
f=p/'Makefile';f.write_text(f.read_text().replace('-O0','-O1'))
print('COMMIT',commit(p,'flags'))
rows=[]
for repeat in range(1,6):
 inc=scan(p,previous);full=scan(p)
 equal=all(inc[k]==full[k] for k in ['actual','declared','findings'])
 save(out/f'flags-r{repeat}-incremental.json',inc)
 save(out/f'flags-r{repeat}-full.json',full)
 assert equal,'flags: dependency graph or findings differ'
 row={'case':'flags','repeat':repeat,'equal':equal,'incremental_s':inc['elapsed_s'],'full_s':full['elapsed_s'],'reused':len(inc['reused']),'refreshed':len(inc['refreshed'])}
 rows.append(row);print(row)
with (out/'results.csv').open('a',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]))
 if f.tell()==0:writer.writeheader()
 writer.writerows(rows)
save(out/'flags.json',inc)
print('FLAGS_FIVE_REPEATS_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,json,sys
from lab import scan,save,commit
out=Path(sys.argv[1])/'matrix';p=out/'project'
previous=json.loads((out/'flags.json').read_text())
(p/'config.h').write_text('#include "extra.h"\n#define VALUE 1\n')
print('COMMIT',commit(p,'header'))
rows=[]
for repeat in range(1,6):
 inc=scan(p,previous);full=scan(p)
 equal=all(inc[k]==full[k] for k in ['actual','declared','findings'])
 save(out/f'header-r{repeat}-incremental.json',inc)
 save(out/f'header-r{repeat}-full.json',full)
 assert equal,'header: dependency graph or findings differ'
 row={'case':'header','repeat':repeat,'equal':equal,'incremental_s':inc['elapsed_s'],'full_s':full['elapsed_s'],'reused':len(inc['reused']),'refreshed':len(inc['refreshed'])}
 rows.append(row);print(row)
with (out/'results.csv').open('a',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]))
 if f.tell()==0:writer.writeheader()
 writer.writerows(rows)
save(out/'header.json',inc)
print('HEADER_FIVE_REPEATS_PASS')
PY
lab_python "$OUT" <<'PY'
from pathlib import Path
import csv,sys
from lab import buildchecker,save
out=Path(sys.argv[1])/'matrix';rows=list(csv.DictReader((out/'results.csv').open()))
assert len(rows)==30 and all(r['equal']=='True' for r in rows)
buildchecker(out/'project',out/'final-buildchecker')
save(out/'gate.json',{'track':'A','passed':True,'rows':len(rows)})
print('DYNAMIC_CROSSCHECK_AND_MATRIX_PASS')
PY
cat "$OUT/matrix/gate.json"
python3 - "$OUT" <<'PY'
from pathlib import Path
from collections import Counter
import csv,json,sys
out=Path(sys.argv[1])/'matrix';rows=list(csv.DictReader((out/'results.csv').open()))
assert len(rows)==30 and all(r['equal']=='True' for r in rows)
counts=Counter(r['case'] for r in rows)
assert set(counts)=={'unchanged','body','include','declaration','flags','header'}
assert all(v==5 for v in counts.values())
assert json.loads((out/'gate.json').read_text())['passed'] is True
print('MATRIX_PASS',dict(counts))
PY
python3 - "$OUT" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1])/'matrix'
for name in ['unchanged','body','include','declaration','flags','header']:
 r=json.loads((p/(name+'.json')).read_text())
 print(name,'reuse=',r['reused'],'refresh=',r['refreshed'],'findings=',r['findings'])
PY
python3 - "$OUT" <<'PY'
from pathlib import Path
from statistics import median
import csv,sys
p=Path(sys.argv[1])/'matrix';rows=list(csv.DictReader((p/'results.csv').open()))
with (p/'performance-summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['case','n','inc_median_s','full_median_s','inc_min_s','inc_max_s','full_over_inc'])
 for case in ['unchanged','body','include','declaration','flags','header']:
  group=[r for r in rows if r['case']==case]
  inc=[float(r['incremental_s']) for r in group];full=[float(r['full_s']) for r in group]
  mi,mf=median(inc),median(full);ratio=mf/mi if mi>0 else None
  result=[case,len(group),mi,mf,min(inc),max(inc),ratio]
  w.writerow(result);print(result)
print('SAVED',p/'performance-summary.csv')
PY
cat "$OUT/matrix/final-buildchecker/findings.json"
grep -n 'main.o:' "$OUT/matrix/final-buildchecker/make-db.txt" | head -n 8
ls "$OUT/matrix/final-buildchecker/trace" | head -n 8
grep -nE 'for repeat|passed=all|assert passed' labs/e8e10/lab.py
cat "$OUT/matrix/performance-summary.csv"
printf 'A E10：六类各五次，完整actual/declared/findings对照；性能为本机扫描耗时，最终另做BuildChecker对象目标交叉核对。
' > "$OUT/结论.txt"
printf "%s\n" "$OUT" > work/last-e10-A.path
TEST_OUT=$(mktemp -d work/student-tests.XXXXXX)
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/course" -w /course course-e8e10:241880538 python3 -m unittest discover -s labs/e8e10 -p test_profile.py -v > "$TEST_OUT/unit-tests.log" 2>&1
cat "$TEST_OUT/unit-tests.log"
printf "%s\n" "$TEST_OUT" > work/last-tests.path
EXT_OUT="work/student-extension-$(date -u +%Y%m%dT%H%M%SZ)"
docker run --rm --network none --cap-add SYS_PTRACE --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONPATH=/course/labs/e8e10:/app -v "$PWD:/course" -w /course course-e8e10:241880538 python3 labs/e8e10/student_241880538.py --out "$EXT_OUT" > "$TEST_OUT/extensions.log" 2>&1
cat "$TEST_OUT/extensions.log"
printf "%s\n" "$EXT_OUT" > work/last-extension.path
echo ALL_PERSONAL_EXPERIMENTS_PASSED
