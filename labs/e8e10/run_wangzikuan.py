"""Reproducible A-track E8-E10 evidence, with independent expected graphs."""
import argparse
from contextlib import contextmanager, redirect_stdout
import csv
import io
import json
from pathlib import Path
from statistics import median
import time
import traceback

from lab import buildchecker, commit, fixture, run, save, scan

TARGETS = ['main.o', 'helper.o']


@contextmanager
def step(out, name):
    output = io.StringIO()
    try:
        with redirect_stdout(output):
            print('STEP=' + name)
            yield
            print('STEP_EXIT_CODE=0')
    except BaseException:
        output.write(traceback.format_exc() + '\nSTEP_EXIT_CODE=1\n')
        raise
    finally:
        log = out/'steps'/(name+'.log')
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(output.getvalue())
        print(output.getvalue(), end='')


def oracle(headers, repaired=False):
    actual = {'main.o': sorted(['main.c', *headers]), 'helper.o': ['helper.c']}
    declared = {'main.o': sorted(['main.c', 'unused.h', *(headers if repaired else [])]),
                'helper.o': ['helper.c']}
    findings = ([] if repaired else [
        {'type': 'MISSING', 'target': 'main.o', 'dependency': h} for h in sorted(headers)])
    findings += [{'type': 'REDUNDANT', 'target': 'main.o', 'dependency': 'unused.h'}]
    return {'actual': actual, 'declared': declared, 'findings': findings}


def check(report, expected, reuse=False):
    for key in ['actual', 'declared', 'findings']:
        assert report[key] == expected[key], (key, report[key], expected[key])
    assert report['reused'] == (TARGETS if reuse else [])
    assert report['refreshed'] == ([] if reuse else TARGETS)


def preserve(project, out):
    assert not run(['git', 'status', '--porcelain'], project).strip()
    (out/'project-history.log').write_text(run(['git', 'log', '--reverse', '--format=%H %s'], project))
    run(['git', 'bundle', 'create', str((out/'project.bundle').resolve()), '--all'], project)
    (out/'bundle-verify.log').write_text(run(['git', 'bundle', 'verify', str((out/'project.bundle').resolve())], project))


def e8(out):
    p = out/'project'
    with step(out, '01-baseline-oracle'):
        fixture(p)
        expected = oracle(['config.h'])
        save(out/'expected.json', expected)
        baseline = scan(p)
        check(baseline, expected)
        save(out/'gcc-baseline.json', baseline)
        print('GCC_BASELINE_PASS', baseline['findings'])
    with step(out, '02-buildchecker-history'):
        dynamic = buildchecker(p, out/'buildchecker')
        edges = json.loads((out/'buildchecker/actual-graph.json').read_text())
        baseline['actual'] = {t: sorted({e['dependency'] for e in edges if e['target'] == t}) for t in TARGETS}
        baseline['baseline_source'] = 'BuildChecker actual-graph.json projected to object targets'
        check(baseline, expected)
        save(out/'baseline.json', baseline)
        assert dynamic['status'] == 'SUCCEEDED'
        print('BUILDCHECKER_BASELINE_PASS', baseline['actual'])
    with step(out, '03-reuse-and-trace'):
        inc = scan(p, baseline)
        check(inc, expected, reuse=True)
        assert inc['added'] == inc['resolved'] == []
        save(out/'incremental.json', inc)
        references = []
        for file in sorted((out/'buildchecker/trace').glob('*')):
            for number, line in enumerate(file.read_text().splitlines(), 1):
                if 'config.h' in line:
                    references.append(f'{file.name}:{number}: {line}')
        assert references
        (out/'trace-config-h.txt').write_text('\n'.join(references)+'\n')
        preserve(p, out)
        print('REUSE_PASS', inc['reused'])
    (out/'结论.txt').write_text('main.o 缺失 config.h、冗余 unused.h；真实 BuildChecker 历史图投影与 GCC 一致，未变输入复用两个目标。\n')


def e9(out):
    p = out/'project'
    with step(out, '01-C0'):
        fixture(p)
        (out/'C0-build.log').write_text(run(['make', 'app'], p))
        assert run(['./app'], p).strip() == '1'
        old = scan(p)
        check(old, oracle(['config.h']))
        save(out/'baseline.json', old)
        print('C0', old['commit'])
    with step(out, '02-C1-body'):
        time.sleep(1.05)
        f = p/'main.c'
        f.write_text(f.read_text().replace('VALUE+helper()', 'VALUE+helper()+0'))
        commit(p, 'C1 body change')
        log = run(['make', 'app'], p)
        (out/'C1-build.log').write_text(log)
        assert '-c main.c' in log and '-c helper.c' not in log
        assert run(['./app'], p).strip() == '1'
        one = scan(p, old)
        check(one, oracle(['config.h']), reuse=True)
        assert one['added'] == one['resolved'] == []
        save(out/'C1.json', one)
        print('C1_REUSE_PASS', one['commit'], log)
    with step(out, '03-C2-include'):
        time.sleep(1.05)
        f.write_text('#include "extra.h"\n'+f.read_text())
        commit(p, 'C2 include change')
        log = run(['make', 'app'], p)
        (out/'C2-build.log').write_text(log)
        assert '-c main.c' in log and '-c helper.c' not in log
        assert run(['./app'], p).strip() == '1'
        two = scan(p, one)
        check(two, oracle(['config.h', 'extra.h']))
        assert two['added'] == [['MISSING', 'main.o', 'extra.h']] and two['resolved'] == []
        save(out/'C2.json', two)
        print('C2_ADDED_PASS', two['commit'], two['added'])
    with step(out, '04-C3-declaration'):
        f = p/'Makefile'
        f.write_text(f.read_text().replace('main.c unused.h', 'main.c unused.h config.h extra.h'))
        commit(p, 'C3 repair declarations')
        three = scan(p, two)
        check(three, oracle(['config.h', 'extra.h'], repaired=True), reuse=True)
        assert three['added'] == []
        assert three['resolved'] == [['MISSING', 'main.o', 'config.h'], ['MISSING', 'main.o', 'extra.h']]
        assert three['unchanged'] == [['REDUNDANT', 'main.o', 'unused.h']]
        save(out/'C3.json', three)
        preserve(p, out)
        print('C3_RESOLVED_PASS', three['commit'], three['resolved'])
    save(out/'expected.json', {'C0': oracle(['config.h']), 'C1': oracle(['config.h']),
         'C2': oracle(['config.h', 'extra.h']), 'C3': oracle(['config.h', 'extra.h'], True)})
    (out/'结论.txt').write_text('C1 源码仍重编 main.o，但依赖图复用；C2 新增 extra.h 的 MD 并刷新；C3 只补声明即可消除两项 MD，RD 保留。\n')


def repeat_case(p, out, name, old, expected, reuse):
    rows = []
    save(out/(name+'-expected.json'), expected)
    for repeat in range(1, 6):
        inc, full = scan(p, old), scan(p)
        # Save failed observations too; full equality alone is not the oracle.
        save(out/f'{name}-r{repeat}-incremental.json', inc)
        save(out/f'{name}-r{repeat}-full.json', full)
        check(inc, expected, reuse)
        check(full, expected)
        assert all(inc[k] == full[k] for k in ['actual', 'declared', 'findings'])
        rows.append({'case': name, 'repeat': repeat, 'equal': True,
                     'incremental_s': inc['elapsed_s'], 'full_s': full['elapsed_s'],
                     'reused': len(inc['reused']), 'refreshed': len(inc['refreshed'])})
    save(out/(name+'.json'), inc)
    return inc, rows


def statistics(out, rows):
    with (out/'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    summaries = []
    for name in dict.fromkeys(r['case'] for r in rows):
        group = [r for r in rows if r['case'] == name]
        inc = [r['incremental_s'] for r in group]
        full = [r['full_s'] for r in group]
        assert len(group) == 5
        summaries.append({'case': name, 'n': 5, 'inc_median_s': median(inc),
            'full_median_s': median(full), 'inc_min_s': min(inc), 'inc_max_s': max(inc),
            'full_min_s': min(full), 'full_max_s': max(full), 'full_over_inc': median(full)/median(inc)})
    with (out/'performance-summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader(); writer.writerows(summaries)


def e10(out):
    matrix = out/'matrix'
    p = matrix/'project'
    with step(out, '01-matrix-baseline'):
        fixture(p)
        old = scan(p)
        save(matrix/'baseline.json', old)
    rows = []
    for case in ['unchanged', 'body', 'include', 'declaration', 'flags', 'header']:
        with step(out, '02-'+case):
            if case == 'body': (p/'helper.c').write_text('int helper(void){return 0+0;}\n')
            if case == 'include': (p/'main.c').write_text('#include "extra.h"\n'+(p/'main.c').read_text())
            if case == 'declaration':
                f = p/'Makefile'; f.write_text(f.read_text().replace('main.c unused.h', 'main.c unused.h config.h extra.h'))
            if case == 'flags':
                f = p/'Makefile'; f.write_text(f.read_text().replace('-O0', '-O1'))
            if case == 'header': (p/'config.h').write_text('#include "extra.h"\n#define VALUE 1\n')
            if case != 'unchanged': commit(p, case)
            headers = ['config.h'] if case in ['unchanged', 'body'] else ['config.h', 'extra.h']
            expected = oracle(headers, case in ['declaration', 'flags', 'header'])
            old, values = repeat_case(p, matrix, case, old, expected, case in ['unchanged', 'body', 'declaration'])
            rows.extend(values)
            print(case, 'PASS', 'reused=', old['reused'], 'refreshed=', old['refreshed'])
    with step(out, '03-final-dynamic-crosscheck'):
        assert len(rows) == 30
        statistics(matrix, rows)
        dynamic = buildchecker(p, matrix/'final-buildchecker')
        assert not [f for f in dynamic['findings'] if f['type'] == 'MISSING' and f['target'] in TARGETS]
        save(matrix/'gate.json', {'track': 'A', 'passed': True, 'rows': 30, 'independent_oracles': True})
        preserve(p, matrix)
        print('DYNAMIC_CROSSCHECK_AND_MATRIX_PASS')
    (out/'结论.txt').write_text('六类场景各五次，共30行完整 actual/declared/findings 对照通过；另用真实 BuildChecker 动态重检。计时为 scan，不是 clean build。\n')


def extensions(out):
    rows = []
    for case in ['nested_include', 'conditional_flags']:
        with step(out, case):
            target = out/case
            p = target/'project'
            fixture(p)
            if case == 'conditional_flags':
                (p/'config.h').write_text('#if MODE\n#include "extra.h"\n#endif\n#define VALUE 1\n')
                commit(p, 'conditional include with MODE disabled')
            old = scan(p)
            check(old, oracle(['config.h']))
            save(target/'baseline.json', old)
            if case == 'nested_include':
                (p/'config.h').write_text('#include "extra.h"\n#define VALUE 1\n')
                (p/'extra.h').write_text('#include "leaf.h"\n#define EXTRA 0\n')
                (p/'leaf.h').write_text('#define LEAF 0\n')
                expected = oracle(['config.h', 'extra.h', 'leaf.h'])
            else:
                f = p/'Makefile'; f.write_text(f.read_text().replace('-O0', '-O0 -DMODE=1'))
                expected = oracle(['config.h', 'extra.h'])
            commit(p, case)
            result, values = repeat_case(p, target, case, old, expected, False)
            rows.extend(values)
            preserve(p, target)
            print(case, '5/5 PASS', result['actual'])
    statistics(out, rows)
    save(out/'gate.json', {'passed': True, 'rows': len(rows), 'independent_oracles': True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    work = (Path.cwd()/'work').resolve()
    if not out.is_relative_to(work) or out == work:
        parser.error('--out must be a fresh child of work/')
    out.mkdir(parents=True, exist_ok=False)
    for name, function in [('e8', e8), ('e9', e9), ('e10', e10), ('extensions', extensions)]:
        function(out/name)
    save(out/'gate.json', {'passed': True, 'track': 'A', 'student': '241880504',
                          'matrix_rows': 30, 'extension_rows': 10})
    print('ALL_E8_E10_A_PASS', out)


if __name__ == '__main__':
    main()
