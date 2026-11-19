"""Collect A06's E13 evidence; peer execution and review remain separate facts."""
import argparse
import copy
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'labs/e11e12'), str(ROOT / 'labs/e8e10'),
               str(ROOT / 'labs/e11e12/vendor'), '/app']
import pipeline
from real_project import Project
from handoff_a_to_b import make_handoff


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(folder, succeeded=True):
    result = json.loads((folder / 'result.json').read_text())
    if succeeded:
        assert result['status'] == 'SUCCEEDED', result.get('error')
    prefix = 'artifact://' + result['job_id'] + '/'
    for item in result['artifacts']:
        assert item['uri'].startswith(prefix)
        path = (folder / item['uri'][len(prefix):]).resolve()
        assert path.is_relative_to(folder.resolve()) and path.is_file()
        assert digest(path) == item['sha256'] and path.stat().st_size == item['bytes'], path
    for stage in result['stages']:
        report = pipeline.load_artifact(folder / (stage['name'] + '.json'), stage['artifact']['sha256'])
        commit = result['base_commit'] if stage['name'] == 'full-check' else result['target_commit']
        pipeline.check_envelope(report, commit, stage['name'], result['job_id'], result['trace_id'])
    return {key: result.get(key) for key in ('status', 'job_id', 'trace_id', 'base_commit', 'target_commit', 'error')}


def execute(request, folder, succeeded=True):
    result = pipeline.execute(request, folder)
    summary = verify(folder, succeeded)
    summary['artifacts_verified'] = len(result['artifacts'])
    return result, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--executor', default='A06 / 241880538')
    parser.add_argument('--cases', nargs='+', choices=['C1-B06-project-local-E12', 'C1-A06-project-for-B06',
                        'C1-live-handoff-local', 'C2-old-report', 'C3-tampered-report', 'C4-timeout',
                        'C5-wrong-patch-rollback', 'C6-secret-probe', 'C7-failure-isolation',
                        'H1-jsmn', 'H2-inih', 'H3-tiny-aes'])
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to((ROOT / 'work').resolve()):
        parser.error('Use a fresh work/ directory')
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    b06 = json.loads((ROOT / 'experiments/e13e14/b06/request-e11-a.json').read_text())
    a06 = json.loads((ROOT / 'experiments/e13e14/a06/request-e11-a.json').read_text())

    def case(name, action):
        if args.cases and name not in args.cases:
            return
        folder = out / name
        folder.mkdir()
        try:
            value = action(folder)
            row = {'case': name, 'local_result': 'PASS', 'executor': args.executor, **value}
        except Exception as exc:
            row = {'case': name, 'local_result': 'FAIL', 'executor': args.executor,
                   'error': type(exc).__name__ + ': ' + str(exc)}
        pipeline.save(folder / 'case.json', row)
        rows.append(row)
        pipeline.save(out / 'summary.json', {'source_commit': source, 'cases': rows,
                      'peer_target_acknowledgement': 'PENDING', 'peer_execution': 'PENDING',
                      'e13_gate': 'BLOCKED_PENDING_PEER_AND_PLATFORM_REVIEW'})
        print(name, row['local_result'], row.get('error', ''), flush=True)

    def c1_b06(folder):
        result, summary = execute(dict(b06, mode='e12'), folder / 'job')
        assert json.loads((folder / 'job/validation/validation.json').read_text())['accepted']
        assert not any(f['type'] == 'MISSING' for f in json.loads((folder / 'job/final-full/findings.json').read_text())['findings'])
        return {'scope': 'A06 local integrated services on B06 actual project; not execution on B06 host', **summary}
    case('C1-B06-project-local-E12', c1_b06)

    def c1_a06(folder):
        _, summary = execute(a06, folder / 'job')
        handoff = make_handoff(folder / 'job/result.json', a06['target'])
        pipeline.save(folder / 'fixed-md.json', handoff)
        findings = json.loads((folder / 'job/incremental-report.json').read_text())['findings']
        missing = {(f['target'], f['dependency']) for f in findings if f['type'] == 'MISSING'}
        assert missing == {('main.o', 'config.h'), ('helper.o', 'extra.h')}
        return {'scope': 'A06 project detector run prepared for B06 confirmation and repair',
                'handoff_sha256': digest(folder / 'fixed-md.json'), **summary}
    case('C1-A06-project-for-B06', c1_a06)

    def c1_handoff(folder):
        _, a_summary = execute(b06, folder / 'a-job')
        handoff = make_handoff(folder / 'a-job/result.json', b06['target'])
        pipeline.save(folder / 'fixed-md.json', handoff)
        request = dict(b06, mode='e11-b', fixed_report=str(folder / 'fixed-md.json'),
                       fixed_report_sha256=digest(folder / 'fixed-md.json'))
        _, b_summary = execute(request, folder / 'b-job')
        received = json.loads((folder / 'b-job/fixed-md-input.json').read_text())
        assert received['source_report'] == handoff['source_report']
        return {'scope': 'A06 local A-to-B compatibility replay on B06 actual project',
                'a': a_summary, 'b': b_summary, 'source_report': received['source_report']}
    case('C1-live-handoff-local', c1_handoff)

    def c2(folder):
        old_request = dict(b06, target=b06['base'])
        _, old_summary = execute(old_request, folder / 'old-a-job')
        pipeline.save(folder / 'old-fixed-md.json', make_handoff(folder / 'old-a-job/result.json', b06['base']))
        request = dict(b06, mode='e11-b', fixed_report=str(folder / 'old-fixed-md.json'),
                       fixed_report_sha256=digest(folder / 'old-fixed-md.json'))
        result, summary = execute(request, folder / 'job', False)
        assert result['status'] == 'FAILED' and result['error']['code'] == 'STALE_REPORT', result.get('error')
        return {'old_report': old_summary, 'rejection': summary, 'report_sha256': digest(folder / 'old-fixed-md.json')}
    case('C2-old-report', c2)

    def c3(folder):
        source = out / 'C1-live-handoff-local/fixed-md.json'
        original = source.read_bytes()
        path = folder / 'tampered-fixed-md.json'
        path.write_bytes(original + b'\n')
        request = dict(b06, mode='e11-b', fixed_report=str(path),
                       fixed_report_sha256=hashlib.sha256(original).hexdigest())
        result, summary = execute(request, folder / 'job', False)
        assert result['status'] == 'FAILED' and result['error']['code'] == 'ARTIFACT_HASH_MISMATCH'
        return {'original_sha256': hashlib.sha256(original).hexdigest(), 'tampered_sha256': digest(path),
                'rejection': summary}
    case('C3-tampered-report', c3)

    def c4(folder):
        result, summary = execute(dict(b06, mode='e12', build_timeout=0.01), folder / 'job', False)
        inner = json.loads((folder / 'job/draft-build/result.json').read_text())
        assert result['status'] == 'TIMED_OUT' and inner['status'] == 'TIMED_OUT'
        processes = []
        for path in sorted(Path('/proc').glob('[0-9]*/cmdline')):
            try:
                command = path.read_bytes().replace(b'\0', b' ').decode(errors='replace').strip()
                processes.append({'pid': int(path.parent.name), 'command': command})
            except (OSError, ValueError):
                continue
        matches = [x for x in processes if 'docker build' in x['command'] and str(folder / 'job') in x['command']]
        pipeline.save(folder / 'processes-after.json', processes)
        containers = subprocess.check_output(['docker', 'ps', '--no-trunc', '--format', '{{.ID}} {{.Names}} {{.Image}}'], text=True)
        (folder / 'containers-after.txt').write_text(containers)
        assert not matches, matches
        cid = folder / 'job/draft-build/verify-container-id.txt'
        if cid.exists():
            assert cid.read_text().strip() not in containers
        return {'result': summary, 'inner_status': inner['status'], 'matching_docker_build_clients': matches,
                'verification_container_started': cid.exists()}
    case('C4-timeout', c4)

    def c5(folder):
        adapter = Project(b06['project'])
        sha, project = pipeline.snapshot(Path(b06['repo']), b06['target'], folder / 'project', folder / 'logs',
                                         adapter.subdir, adapter)
        original = (project / 'Makefile').read_text()
        changed = original.replace('main.o: main.c', 'main.o: main.c config.h').replace('\nclean:', '\n\tfalse\n\nclean:')
        candidate = folder / 'wrong.patch'
        candidate.write_text(''.join(difflib.unified_diff(original.splitlines(True), changed.splitlines(True),
                                                        fromfile='a/Makefile', tofile='b/Makefile')))
        verdict = adapter.validate(project, candidate, folder / 'validation')
        after = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=project, text=True).strip()
        assert not verdict['accepted'] and verdict['rollback'] and after == sha
        assert (project / 'Makefile').read_text() == original
        return {'before_commit': sha, 'after_commit': after, 'validation': verdict, 'patch_sha256': digest(candidate)}
    case('C5-wrong-patch-rollback', c5)

    def c6(folder):
        probe = folder / 'probe.log'
        probe.write_text('api_key = "' + 'sk-' + 'demo1234567890abcdefghijk' + '"\n')
        before = digest(probe)
        script = ROOT / 'labs/e13e14/scan_runtime_logs.py'
        hit = subprocess.run(['python3', str(script), str(probe)], capture_output=True, text=True)
        (folder / 'hit-scan.txt').write_text(hit.stdout + hit.stderr)
        probe.write_text('probe completed; clean content\n')
        clean = subprocess.run(['python3', str(script), str(probe)], capture_output=True, text=True)
        (folder / 'clean-scan.txt').write_text(clean.stdout + clean.stderr)
        assert hit.returncode == 1 and clean.returncode == 0
        return {'original_sha256': before, 'cleaned_sha256': digest(probe),
                'hit_exit_code': hit.returncode, 'clean_exit_code': clean.returncode,
                'scope': 'isolated runtime-log fake-key probe; workspace/history/image scans recorded separately'}
    case('C6-secret-probe', c6)

    def c7(folder):
        bad, bad_summary = execute(dict(b06, base='0' * 40), folder / 'failed', False)
        good, good_summary = execute(b06, folder / 'success')
        assert bad['status'] == 'FAILED' and good['status'] == 'SUCCEEDED'
        assert bad['job_id'] != good['job_id'] and bad['trace_id'] != good['trace_id']
        return {'failure': bad_summary, 'success': good_summary}
    case('C7-failure-isolation', c7)

    def hidden(name):
        def action(folder):
            repo = ROOT / 'data/e13-upstream-student' / name / 'repo'
            target, base = subprocess.check_output(['git', 'rev-list', '--max-count=2', 'HEAD'], cwd=repo, text=True).splitlines()
            request = {'mode': 'e12', 'repo': str(repo), 'base': base, 'target': target,
                       'candidate': str(repo.parent / 'candidate.Dockerfile'), 'expected_output': '1', 'build_timeout': 600}
            _, summary = execute(request, folder / 'job')
            return {'upstream': (repo / 'UPSTREAM.md').read_text(), **summary}
        return action
    for name in ('H1-jsmn', 'H2-inih', 'H3-tiny-aes'):
        case(name, hidden(name))
    return 0 if all(x['local_result'] == 'PASS' for x in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
