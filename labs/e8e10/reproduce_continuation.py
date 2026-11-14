"""Compare an unchanged course module with the student's continuation fix."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path


def measure(module_file, output):
    spec = importlib.util.spec_from_file_location('measured_lab', module_file)
    lab = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lab)
    project = output/'project'
    lab.fixture(project)
    source = project/'main.c'
    source.write_text('#include \\\n"config.h"\nint main(void){return 0;}\n')
    lab.commit(project, 'continued include baseline')
    old = lab.scan(project)
    source.write_text(source.read_text().replace('"config.h"', '"extra.h"'))
    lab.commit(project, 'change only continued operand')
    inc, full = lab.scan(project, old), lab.scan(project)
    lab.save(output/'baseline.json', old)
    lab.save(output/'incremental.json', inc)
    lab.save(output/'full.json', full)
    expected = {'main.o': ['extra.h', 'main.c'], 'helper.o': ['helper.c']}
    assert full['actual'] == expected
    lab.run(['git', 'bundle', 'create', str((output/'project.bundle').resolve()), '--all'], project)
    return {
        'module_sha256': hashlib.sha256(module_file.read_bytes()).hexdigest(),
        'expected_actual': expected, 'incremental_actual': inc['actual'],
        'incremental_matches_expected': inc['actual'] == expected,
        'full_matches_expected': full['actual'] == expected,
        'reused': inc['reused'], 'refreshed': inc['refreshed'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    before = measure(args.reference, args.out/'before')
    after = measure(Path(__file__).with_name('lab.py'), args.out/'after')
    assert not before['incremental_matches_expected'], 'Reference defect was not reproduced'
    assert after['incremental_matches_expected'], 'Student fix did not correct the defect'
    result = {'defect_reproduced': True, 'fix_verified': True, 'before': before, 'after': after}
    (args.out/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
