"""Cai Liyang's independent A-track cases; teaching scan() is unchanged."""
import argparse
import csv
from pathlib import Path
from statistics import median

from lab import buildchecker, commit, fixture, save, scan


CASES = ('e8-transitive', 'e9-remove-transitive', 'e10-macro-switch')


def prepare_case(case, project):
    fixture(project)
    if case == 'e9-remove-transitive':
        (project / 'config.h').write_text('#include "detail.h"\n#define VALUE 1\n')
        (project / 'detail.h').write_text('#include "leaf.h"\n')
        (project / 'leaf.h').write_text('#define LEAF 38\n')
        commit(project, 'student: initial two-level indirect includes')
    elif case == 'e10-macro-switch':
        (project / 'config.h').write_text(
            '#ifdef MODE\n#include "feature.h"\n#endif\n#define VALUE 1\n')
        (project / 'feature.h').write_text('#define FEATURE 538\n')
        commit(project, 'student: conditional include before macro activation')
    previous = scan(project)
    if case == 'e8-transitive':
        (project / 'config.h').write_text('#include "detail.h"\n#define VALUE 1\n')
        (project / 'detail.h').write_text('#include "leaf.h"\n')
        (project / 'leaf.h').write_text('#define LEAF 38\n')
    elif case == 'e9-remove-transitive':
        (project / 'config.h').write_text('#define VALUE 1\n')
        (project / 'detail.h').unlink()
        (project / 'leaf.h').unlink()
    elif case == 'e10-macro-switch':
        makefile = project / 'Makefile'
        makefile.write_text(makefile.read_text().replace('-O0', '-O0 -DMODE=1'))
    else:
        raise ValueError('UNKNOWN_STUDENT_CASE ' + case)
    commit(project, 'student: ' + case)
    return previous


def check_expected(case, report):
    headers = {
        'e8-transitive': {'config.h', 'detail.h', 'leaf.h'},
        'e9-remove-transitive': {'config.h'},
        'e10-macro-switch': {'config.h', 'feature.h'},
    }[case]
    assert report['actual'] == {
        'main.o': sorted(headers | {'main.c'}), 'helper.o': ['helper.c']}
    assert report['declared'] == {
        'main.o': ['main.c', 'unused.h'], 'helper.o': ['helper.c']}
    findings = {(f['type'], f['target'], f['dependency']) for f in report['findings']}
    assert findings == ({('MISSING', 'main.o', h) for h in headers}
                        | {('REDUNDANT', 'main.o', 'unused.h')})
    assert len(report['findings']) == len(headers) + 1
    assert report['reused'] == []
    assert report['refreshed'] == ['main.o', 'helper.o']
    if case == 'e9-remove-transitive':
        assert report['added'] == []
        assert report['resolved'] == [
            ['MISSING', 'main.o', 'detail.h'], ['MISSING', 'main.o', 'leaf.h']]
    elif case == 'e8-transitive':
        assert report['added'] == [
            ['MISSING', 'main.o', 'detail.h'], ['MISSING', 'main.o', 'leaf.h']]
    else:
        assert report['added'] == [['MISSING', 'main.o', 'feature.h']]


def measure(case, destination, repeats=5):
    destination.mkdir(parents=True, exist_ok=False)
    project = destination / 'project'
    previous = prepare_case(case, project)
    save(destination / 'baseline.json', previous)
    rows = []
    for repeat in range(1, repeats + 1):
        incremental, full = scan(project, previous), scan(project)
        check_expected(case, incremental)
        equal = all(incremental[k] == full[k] for k in ('actual', 'declared', 'findings'))
        assert equal
        save(destination / f'r{repeat}-incremental.json', incremental)
        save(destination / f'r{repeat}-full.json', full)
        rows.append(dict(case=case, repeat=repeat, equal=equal,
                         incremental_s=incremental['elapsed_s'], full_s=full['elapsed_s'],
                         reused=len(incremental['reused']), refreshed=len(incremental['refreshed'])))
    with (destination / 'results.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    inc, full = ([row[key] for row in rows] for key in ('incremental_s', 'full_s'))
    summary = dict(case=case, n=repeats, passed=True, inc_median_s=median(inc),
                   full_median_s=median(full), inc_min_s=min(inc), inc_max_s=max(inc),
                   full_min_s=min(full), full_max_s=max(full),
                   full_over_inc=median(full) / median(inc))
    buildchecker(project, destination / 'buildchecker')
    save(destination / 'summary.json', summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    summaries = [measure(case, args.out / case) for case in CASES]
    save(args.out / 'gate.json', dict(student_id='241880538', passed=True, cases=summaries))
    print(summaries)
