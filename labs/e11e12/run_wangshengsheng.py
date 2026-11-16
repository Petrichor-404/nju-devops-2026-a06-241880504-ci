"""Verify BuildChecker's shared-header edge in the A06 teaching project."""
import argparse
import json
from pathlib import Path
import sys

import pipeline

sys.path.insert(0, str(pipeline.ROOT / 'labs/e11e12'))
from run_wangzikuan import verify_result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--base', required=True)
    parser.add_argument('--target', required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    request = {
        'repo': str(pipeline.ROOT / 'data/real-project'),
        'base': args.base,
        'target': args.target,
        'project_subdir': 'experiments/e11e12/dependency-counter',
        'candidate': str(args.candidate.resolve()),
        'expected_output': '1',
        'build_timeout': 600,
    }
    rows = []
    for mode in ('e11-a', 'e12'):
        result = pipeline.execute(dict(request, mode=mode), out / mode)
        stages = ['full-check', 'incremental-check']
        if mode == 'e12':
            stages = ['draft', *stages, 'repair', 'recheck']
        verify_result(out / mode, stages)
        comparison = json.loads((out / mode / 'comparison.json').read_text())
        assert comparison['passed']
        assert comparison['added'] == [['MISSING', 'helper.o', 'config.h']]
        assert comparison['resolved'] == []
        assert 'config.h' in comparison['actual']['helper.o']
        if mode == 'e12':
            handoff = json.loads((out / mode / 'repair-input.json').read_text())
            missing = {(f['target'], f['dependency']) for f in handoff['data']['findings']}
            assert missing == {('main.o', 'config.h'), ('helper.o', 'config.h')}
        rows.append({key: result[key] for key in ('job_id', 'trace_id', 'status')})
        print(mode, result['status'], result['job_id'], flush=True)
    pipeline.save(out / 'gate.json', {'passed': True, 'cases': rows})


if __name__ == '__main__':
    main()
