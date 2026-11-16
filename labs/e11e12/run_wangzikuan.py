"""Collect A06/241880504 acceptance evidence inside the Linux integration image."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess

import pipeline
from lab import run


def verify_result(out, expected_stages):
    result = json.loads((out / 'result.json').read_text())
    assert result['status'] == 'SUCCEEDED', result.get('error')
    assert [s['name'] for s in result['stages']] == expected_stages
    for item in result['artifacts']:
        relative = item['uri'].split(result['job_id'] + '/', 1)[1]
        path = out / relative
        assert path.stat().st_size == item['bytes'], relative
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], relative
    for stage in result['stages']:
        path = out / (stage['name'] + '.json')
        envelope = pipeline.load_artifact(path, stage['artifact']['sha256'])
        expected_commit = result['base_commit'] if stage['name'] == 'full-check' else result['target_commit']
        pipeline.check_envelope(envelope, expected_commit, stage['name'], result['job_id'], result['trace_id'])
    if 'repair' in expected_stages:
        handoff = json.loads((out / 'repair-input.json').read_text())
        assert handoff['data']['findings']
        assert all(f['type'] == 'MISSING' for f in handoff['data']['findings'])
        assert json.loads((out / 'validation/validation.json').read_text())['accepted']
        final = json.loads((out / 'final-full/findings.json').read_text())
        assert not any(f['type'] == 'MISSING' for f in final['findings'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--real-base', required=True)
    parser.add_argument('--real-body', required=True)
    parser.add_argument('--real-target', required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    root = pipeline.ROOT
    sample = root / 'data/integration-sample'
    if not sample.exists():
        import prepare
        prepare.main()
    real = root / 'data/real-project'
    if not real.exists():
        run(['git', 'clone', '--no-hardlinks', str(root), str(real)], root)
    candidate = root / 'data/real-candidate.Dockerfile'
    candidate.write_bytes((sample / 'candidate.Dockerfile').read_bytes())
    dataset = {
        'source': 'https://gitee.com/yuisawe/nju-devops-2026-a06',
        'classification': 'team-maintained teaching C/Make project in actual repository history',
        'generated_by_prepare': False,
        'project_subdir': 'experiments/e11e12/dependency-counter',
        'origin': 'Adapted from existing team fixtures/md-rd; helper object added for the supported E8-E10 interface',
        'base_commit': args.real_base, 'body_commit': args.real_body,
        'target_commit': args.real_target,
        'changes': {'body': 'Equivalent helper expression; graph reused',
                    'target': 'Read OFFSET from extra.h in helper.c; conservative graph refresh'},
        'candidate_source': 'Recorded course dependency-install pattern replayed; no model/API call',
        'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
    }
    pipeline.save(out / 'real-dataset.json', dataset)
    history = run(['git', 'log', '-5', '--format=%H %an <%ae> %s',
                   '--', dataset['project_subdir']], root)
    (out / 'real-project-history.log').write_text(history)
    rows = []

    def execute_case(name, request, stages):
        result = pipeline.execute(request, out / name)
        verify_result(out / name, stages)
        row = {k: result[k] for k in ('job_id', 'trace_id', 'base_commit', 'target_commit', 'status')}
        row.update(case=name, request_sha256=hashlib.sha256((out/name/'request.json').read_bytes()).hexdigest())
        rows.append(row)
        print(name, result['status'], result['job_id'], flush=True)
        return result

    for mode in ('e11-a', 'e11-b', 'e12'):
        request = json.loads((sample / (mode + '.json')).read_text())
        stages = ['full-check', 'incremental-check'] if mode == 'e11-a' else (
            ['draft', 'fixed-md', 'repair', 'recheck'] if mode == 'e11-b' else
            ['draft', 'full-check', 'incremental-check', 'repair', 'recheck'])
        execute_case(mode + '-sample', request, stages)

    base_request = {'mode': 'e11-a', 'repo': str(real), 'base': args.real_base,
                    'target': args.real_body, 'project_subdir': dataset['project_subdir'],
                    'candidate': str(candidate), 'expected_output': '1', 'build_timeout': 600}
    execute_case('e11-a-real-body', base_request, ['full-check', 'incremental-check'])
    body = json.loads((out / 'e11-a-real-body/incremental-report.json').read_text())
    assert body['reused'] == ['main.o', 'helper.o'] and body['refreshed'] == []
    assert body['added'] == [] and body['resolved'] == []
    include_request = dict(base_request, base=args.real_body, target=args.real_target)
    execute_case('e11-a-real-include', include_request, ['full-check', 'incremental-check'])
    include = json.loads((out / 'e11-a-real-include/incremental-report.json').read_text())
    assert include['refreshed'] == ['main.o', 'helper.o'] and include['reused'] == []
    assert include['added'] == [['MISSING', 'helper.o', 'extra.h']]
    real_request = dict(include_request, mode='e12')
    pipeline.save(root / 'data/real-request.json', real_request)
    execute_case('e12-real', real_request, ['draft', 'full-check', 'incremental-check', 'repair', 'recheck'])

    # Replay the real report through the consumer with adversarial changes.
    source = out / 'e11-a-real-include'
    envelope = json.loads((source / 'incremental-check.json').read_text())
    project = source / 'target-project' / dataset['project_subdir']
    rejections = []
    cases = [('outer-commit', 'STALE_REPORT'), ('inner-commit', 'STALE_REPORT'),
             ('schema', 'SCHEMA_MISMATCH'), ('kind', 'ARTIFACT_TYPE_MISMATCH'),
             ('job', 'TASK_MISMATCH'), ('trace', 'TASK_MISMATCH'),
             ('findings', 'REPORT_MISMATCH')]
    for name, code in cases:
        changed = copy.deepcopy(envelope)
        if name == 'outer-commit': changed['commit'] = args.real_body
        elif name == 'inner-commit': changed['data']['commit'] = args.real_body
        elif name == 'schema': changed['schema_version'] = 'old'
        elif name == 'kind': changed['kind'] = 'fixed-md'
        elif name == 'job': changed['job_id'] = 'job-other'
        elif name == 'trace': changed['trace_id'] = 'trace-other'
        else: changed['data']['findings'] = []
        before = (project / 'Makefile').read_bytes()
        try:
            pipeline.repair_input(project, changed, args.real_target, 'incremental-check',
                                  envelope['job_id'], envelope['trace_id'])
        except pipeline.Failure as exc:
            assert exc.code == code, (name, exc.code)
            assert (project / 'Makefile').read_bytes() == before
            rejections.append({'case': name, 'expected': code, 'actual': exc.code,
                               'source_unchanged': True, 'passed': True, 'input': changed})
        else:
            raise AssertionError('Accepted invalid report: ' + name)
    copied = out / 'tampered-artifact.json'
    copied.write_text(json.dumps(dict(envelope, commit='0'*40)))
    expected_sha = hashlib.sha256((source / 'incremental-check.json').read_bytes()).hexdigest()
    try:
        pipeline.load_artifact(copied, expected_sha)
    except pipeline.Failure as exc:
        assert exc.code == 'ARTIFACT_HASH_MISMATCH'
        rejections.append({'case': 'content-hash', 'actual': exc.code, 'passed': True})
    else:
        raise AssertionError('Accepted tampered bytes')
    pipeline.save(out / 'negative-contracts.json', rejections)
    run(['git', 'bundle', 'create', str(out / 'real-project.bundle'), '--all'], real)
    sample_repo = sample / 'repo'
    run(['git', 'bundle', 'create', str(out / 'sample-project.bundle'), '--all'], sample_repo)
    pipeline.save(out / 'gate.json', {'passed': True, 'cases': rows,
                                     'negative_contracts': len(rejections),
                                     'b06_remote_participant': 'NOT_RUN'})
    print('ACCEPTANCE_PASS: 6 end-to-end runs, 8 negative contracts', flush=True)


if __name__ == '__main__':
    main()
