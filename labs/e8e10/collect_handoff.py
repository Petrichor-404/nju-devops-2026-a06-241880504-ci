"""Create local, version-checked MDFixer handoff evidence from the E9 run."""
import argparse
import json
from pathlib import Path

from lab import missing_handoff, run, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--e9', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    c2 = json.loads((args.e9/'C2.json').read_text())
    c3 = json.loads((args.e9/'C3.json').read_text())
    project = args.e9/'project'
    checkout = (args.out/'C2-project').resolve()
    run(['git', 'clone', '--no-hardlinks', str(project.resolve()), str(checkout)], args.out)
    run(['git', 'checkout', '--detach', c2['commit']], checkout)
    two = missing_handoff(checkout, c2)
    assert two['findings'] == [
        {'type': 'MISSING', 'target': 'main.o', 'dependency': 'config.h'},
        {'type': 'MISSING', 'target': 'main.o', 'dependency': 'extra.h'},
    ]
    three = missing_handoff(project, c3)
    assert three['findings'] == []
    save(args.out/'C2-missing-only.json', two)
    save(args.out/'C3-missing-only.json', three)
    try:
        missing_handoff(project, c2)
    except ValueError as exc:
        assert str(exc) == 'STALE_REPORT'
        save(args.out/'stale-report-rejection.json', {
            'error': str(exc), 'report_commit': c2['commit'],
            'project_commit': c3['commit'], 'expected_rejection': True,
        })
    else:
        raise AssertionError('Old report was incorrectly accepted')
    save(args.out/'gate.json', {'passed': True, 'b06_interop': 'NOT_RUN',
                              'cases': ['C2-current-missing', 'C3-empty', 'stale-rejected']})
    print('LOCAL_HANDOFF_PASS: C2=2 MISSING, C3=0, stale report rejected')


if __name__ == '__main__':
    main()
