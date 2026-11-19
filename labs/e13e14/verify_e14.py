"""Verify a successful four-service run using its original artifacts."""

import argparse
import hashlib
import json
from pathlib import Path


STAGES = ('draft', 'full-check', 'incremental-check', 'repair', 'recheck')


def verify(root):
    root = root.resolve()

    def read(name):
        return json.loads((root / name).read_bytes())

    result = read('result.json')
    request = read('request.json')
    assert result['schema_version'] == 'e14-compose-1' and result['status'] == 'SUCCEEDED'
    assert (result['base_commit'], result['target_commit']) == (request['base'], request['target'])
    assert tuple(item['name'] for item in result['stages']) == STAGES
    job, trace = result['job_id'], result['trace_id']
    base, target = request['base'], request['target']
    files = {}

    for ref in result['artifacts']:
        name = ref['uri']
        path = (root / name).resolve()
        assert path.is_relative_to(root) and path.is_file() and name not in files, name
        assert path.stat().st_size == ref['bytes'], name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == ref['sha256'], name
        files[name] = ref

    def verified(ref):
        prefix = f'artifact://{job}/'
        assert ref['uri'].startswith(prefix), ref
        name = ref['uri'][len(prefix):]
        assert (ref['sha256'], ref['bytes']) == (files[name]['sha256'], files[name]['bytes']), name
        return read(name)

    reports = {}
    for stage in result['stages']:
        name, ref = stage['name'], stage['artifact']
        assert ref['uri'] == f'{name}.json' and ref['sha256'] == files[ref['uri']]['sha256']
        report = read(ref['uri'])
        assert (report['name'], report['commit']) == (name, base if name == 'full-check' else target)
        assert (report['job_id'], report['trace_id'], report['status']) == (job, trace, 'SUCCEEDED')
        reports[name] = report['data']

    increment = reports['incremental-check']
    comparison = read('incremental/comparison.json')
    cache = read('incremental/baseline-cache.json')
    current = verified(increment['report_artifact'])
    assert (current['job_id'], current['trace_id'], current['commit']) == (job, trace, target)
    assert current['status'] == 'SUCCEEDED' and current['kind'] == 'incremental-check'
    assert current['data']['commit'] == target and cache['commit'] == base
    assert comparison['passed'] and cache['baseline_source'] == comparison['baseline']

    for role, which, commit, scan in (('baseline', 'base', base, cache), ('target', 'target', target, current['data'])):
        observed = comparison[role]
        assert observed == reports['full-check'][which]['observation']
        assert (observed['job_id'], observed['trace_id'], observed['commit']) == (job, trace, commit)
        graph = verified(observed['actual_graph'])
        findings = verified(observed['findings'])
        assert findings['status'] == 'SUCCEEDED'
        targets = scan['actual']
        projected = {t: sorted({e['dependency'] for e in graph if e['target'] == t}) for t in targets}
        assert projected == targets
        full_findings = sorted((f['type'], f['target'], f['dependency']) for f in findings['findings']
                               if f['target'] in targets)
        assert full_findings == sorted((f['type'], f['target'], f['dependency']) for f in scan['findings'])

    repair = reports['repair']
    assert increment['report_artifact'] == repair['input_report']
    handoff = verified(repair['input_md'])
    assert (handoff['job_id'], handoff['trace_id'], handoff['commit']) == (job, trace, target)
    assert handoff['kind'] == 'missing-only' and handoff['data']['commit'] == target
    assert handoff['source_report'] == repair['input_report']
    missing = [f for f in current['data']['findings'] if f['type'] == 'MISSING']
    assert missing and handoff['data']['findings'] == missing
    assert repair['validation']['accepted'] and not repair['validation']['rollback']
    assert repair['sha256'] == files['repair-work/candidate.patch']['sha256']
    final = reports['recheck']['result']
    assert reports['recheck']['remaining_missing'] == 0 and final['result']['status'] == 'SUCCEEDED'
    assert not any(f['type'] == 'MISSING' for f in final['result']['findings'])
    return {'status': 'PASS', 'job_id': job, 'trace_id': trace, 'base_commit': base,
            'target_commit': target, 'artifact_count': len(files), 'remaining_missing': 0,
            'repair_input': missing, 'report_sha256': repair['input_report']['sha256'],
            'reused': current['data']['reused'], 'refreshed': current['data']['refreshed']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(json.dumps(verify(parser.parse_args().directory), indent=2))
