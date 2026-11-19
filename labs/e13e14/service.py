"""One HTTP boundary per E14 teaching capability, using the existing implementations."""
import hashlib
import json
import os
import sys
import time
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path[:0] = ['/course/labs/e11e12', '/course/labs/e8e10', '/course/labs/e11e12/vendor', '/app']
from lab import run as run_command, scan, patch, validate
from draft.autobuild import auto_build
from pipeline import Failure, artifact, full, load_artifact, normalized, repair_input

ROOT = Path('/course').resolve()
ROLE = os.environ['E14_ROLE']


def local(value, area='work'):
    path = Path(value).resolve()
    allowed = ROOT / area
    if not path.is_relative_to(allowed):
        raise ValueError(f'Path must be inside {allowed}')
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read_run_artifact(item, job_dir, job_id):
    prefix = f'artifact://{job_id}/'
    if not item['uri'].startswith(prefix):
        raise Failure('TASK_MISMATCH', 'Artifact belongs to another job')
    path = (job_dir / item['uri'][len(prefix):]).resolve()
    if not path.is_relative_to(job_dir) or not path.is_file():
        raise Failure('ARTIFACT_PATH_MISMATCH', 'Artifact must be a file inside this job')
    return load_artifact(path, item['sha256'])


def full_observation(observation, job_dir, data, commit, targets):
    job_id, trace_id = data['job_id'], data['trace_id']
    if (observation['job_id'], observation['trace_id']) != (job_id, trace_id):
        raise Failure('TASK_MISMATCH', 'Full-check observation belongs to another task')
    if observation['commit'] != commit:
        raise Failure('STALE_REPORT', 'Full-check observation belongs to another commit')
    edges = read_run_artifact(observation['actual_graph'], job_dir, job_id)
    findings = read_run_artifact(observation['findings'], job_dir, job_id)
    if findings['status'] != 'SUCCEEDED':
        raise Failure('UPSTREAM_FAILED', 'Full check did not succeed')
    graph = {target: sorted({edge['dependency'] for edge in edges if edge['target'] == target})
             for target in targets}
    return graph, normalized(findings['findings'], targets)


def run(data):
    project = local(data['project'])
    out = local(data['out'])
    adapter = None
    if data.get('project_config') is not None:
        from real_project import Project
        adapter = Project(data['project_config'])
        adapter.directory(project)
    scan_project = adapter.scan if adapter else scan
    patch_project = adapter.patch if adapter else patch
    validate_project = adapter.validate if adapter else validate
    targets = tuple(adapter.sources) if adapter else ('main.o', 'helper.o')
    if out.exists():
        raise ValueError('Output already exists')
    if ROLE == 'draft':
        candidate = local(data['candidate'], 'data')
        if data.get('candidate_sha256') and sha(candidate) != data['candidate_sha256']:
            raise ValueError('CANDIDATE_HASH_MISMATCH')
        result = auto_build(project, candidate, out, data.get('expected_output', '1'),
                            timeout=float(data.get('build_timeout', 600)))
        if result['status'] != 'SUCCEEDED':
            raise ValueError('DRAFT_' + result['status'] + ': ' + str(result.get('error')))
        return {'status': 'SUCCEEDED', 'result': result, 'artifact': str(out / 'result.json')}
    if ROLE == 'buildchecker':
        commit = run_command(['git', 'rev-parse', 'HEAD'], project).strip()
        if commit != data['commit']:
            raise Failure('STALE_REPORT', 'Full-check snapshot has the wrong commit')
        result = full(project, out, adapter)
        job_id = data['job_id']
        observation = {'commit': commit, 'job_id': job_id, 'trace_id': data['trace_id'],
                       'actual_graph': artifact(out / 'actual-graph.json', out.parent, job_id),
                       'findings': artifact(out / 'findings.json', out.parent, job_id)}
        return {'status': 'SUCCEEDED', 'result': result, 'artifact': str(out / 'findings.json'),
                'observation': observation}
    if ROLE == 'echecker':
        base = local(data['base'])
        old = scan_project(base)
        baseline = data['baseline']
        base_graph, base_findings = full_observation(baseline, out.parent, data, old['commit'], targets)
        if old['actual'] != base_graph or normalized(old['findings'], targets) != base_findings:
            raise Failure('BASELINE_MISMATCH', 'Baseline full check and EChecker disagree')
        old['actual'] = base_graph
        old['baseline_source'] = baseline
        current = scan_project(project, old)
        if current['commit'] != data['target_commit']:
            raise Failure('STALE_REPORT', 'Incremental snapshot has the wrong commit')
        target = data['target_observation']
        target_graph, target_findings = full_observation(target, out.parent, data, current['commit'], targets)
        if current['actual'] != target_graph or normalized(current['findings'], targets) != target_findings:
            raise Failure('FINDINGS_MISMATCH', 'Incremental and target full check disagree')
        out.mkdir(parents=True)
        save(out / 'baseline-cache.json', old)
        save(out / 'comparison.json', {'passed': True, 'baseline': baseline, 'target': target,
                                       'reused': current['reused'], 'refreshed': current['refreshed']})
        envelope = {'schema_version': 'e11e12-1', 'kind': 'incremental-check',
                    'status': 'SUCCEEDED', 'commit': data['target_commit'],
                    'job_id': data['job_id'], 'trace_id': data['trace_id'], 'data': current}
        report = out / 'incremental-check.json'
        save(report, envelope)
        reference = artifact(report, out.parent, data['job_id'])
        return {'status': 'SUCCEEDED', 'report': str(report), 'sha256': reference['sha256'],
                'report_artifact': reference, 'findings': current['findings']}
    if ROLE == 'mdfixer':
        reference = data['report_artifact']
        envelope = read_run_artifact(reference, out.parent, data['job_id'])
        current = repair_input(project, envelope, data['target_commit'], 'incremental-check',
                               data['job_id'], data['trace_id'], adapter)
        out.mkdir(parents=True)
        handoff = out / 'repair-input.json'
        save(handoff, {'schema_version': 'e11e12-1', 'kind': 'missing-only', 'status': 'SUCCEEDED',
                       'commit': data['target_commit'], 'job_id': data['job_id'],
                       'trace_id': data['trace_id'], 'data': current, 'source_report': reference})
        diff, edits = patch_project(project, current)
        if not diff:
            raise ValueError('No missing dependency to repair')
        candidate = out / 'candidate.patch'
        candidate.write_text(diff, encoding='utf-8')
        save(out / 'repair-plan.json', edits)
        verdict = validate_project(project, candidate, out / 'validation')
        if not verdict['accepted']:
            raise ValueError('Patch rejected: ' + str(verdict))
        return {'status': 'SUCCEEDED', 'patch': str(candidate), 'sha256': sha(candidate),
                'input_report': reference, 'input_md': artifact(handoff, out.parent, data['job_id']),
                'validation': verdict}
    raise ValueError('Unknown role')


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data):
        body = (json.dumps(data, ensure_ascii=False) + '\n').encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/health':
            self.reply(200, {'status': 'ok', 'role': ROLE})
        else:
            self.reply(404, {'error': 'NOT_FOUND'})

    def do_POST(self):
        if self.path != '/v1/run':
            self.reply(404, {'error': 'NOT_FOUND'})
            return
        start = time.monotonic()
        data = {}
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 1 or length > 100000:
                raise ValueError('Invalid request size')
            data = json.loads(self.rfile.read(length))
            result = run(data)
            print(json.dumps({'role': ROLE, 'job_id': data.get('job_id'),
                              'trace_id': data.get('trace_id'), 'status': 'SUCCEEDED',
                              'elapsed_ms': round((time.monotonic()-start)*1000)}), flush=True)
            self.reply(200, result)
        except Exception as exc:
            traceback.print_exc()
            code = 'TIMEOUT' if 'TIMED_OUT' in str(exc) else getattr(exc, 'code', type(exc).__name__.upper())
            print(json.dumps({'role': ROLE, 'job_id': data.get('job_id'),
                              'trace_id': data.get('trace_id'), 'status': 'FAILED',
                              'error_code': code, 'elapsed_ms': round((time.monotonic()-start)*1000)}), flush=True)
            self.reply(422, {'status': 'FAILED', 'role': ROLE, 'error_code': code, 'error': str(exc)})


if __name__ == '__main__':
    if ROLE not in {'draft', 'buildchecker', 'echecker', 'mdfixer'}:
        raise SystemExit('Invalid E14_ROLE')
    HTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
