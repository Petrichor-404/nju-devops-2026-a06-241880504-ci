"""Record C8 and verify downloaded artifact bytes against the live A06 API."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
import uuid


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:18638')
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--executor', default='A06 / 241880538')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    request = json.loads(args.request.read_text())
    key = 'a06-e13-c8-' + uuid.uuid4().hex

    def call(path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(args.url + path, data=body, headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    first_status, _, raw = call('/v1/jobs', {'idempotency_key': key, 'input': request})
    first = json.loads(raw)
    save(args.out / 'first.json', {'http': first_status, 'body': first})
    second_status, _, raw = call('/v1/jobs', {'idempotency_key': key, 'input': request})
    second = json.loads(raw)
    save(args.out / 'repeated.json', {'http': second_status, 'body': second})
    conflict_status, _, raw = call('/v1/jobs', {'idempotency_key': key, 'input': dict(request, target=request['base'])})
    conflict = json.loads(raw)
    save(args.out / 'conflict.json', {'http': conflict_status, 'body': conflict})
    assert first_status == second_status == 202 and first['job_id'] == second['job_id']
    assert conflict_status == 409 and conflict['error'] == 'IDEMPOTENCY_CONFLICT'
    deadline = time.monotonic() + 180
    states = []
    while time.monotonic() < deadline:
        status, _, raw = call('/v1/jobs/' + first['job_id'])
        state = json.loads(raw)
        states.append(state)
        if state['status'] in ('SUCCEEDED', 'FAILED', 'TIMED_OUT'):
            break
        time.sleep(0.5)
    save(args.out / 'states.json', states)
    assert status == 200 and state['status'] == 'SUCCEEDED', state
    assert state['trace_id'] == first['trace_id'] == second['trace_id']
    status, _, raw = call('/v1/jobs/' + first['job_id'] + '/artifacts')
    result = json.loads(raw)
    save(args.out / 'artifacts.json', result)
    assert status == 200 and result['status'] == 'SUCCEEDED'
    prefix = 'artifact://' + first['job_id'] + '/'
    verified = []

    def download(item):
        relative = item['uri'][len(prefix):]
        assert item['uri'].startswith(prefix) and '..' not in Path(relative).parts
        code, headers, data = call('/v1/jobs/' + first['job_id'] + '/files/' + relative)
        sha = hashlib.sha256(data).hexdigest()
        assert code == 200 and headers.get('X-Content-SHA256') == sha == item['sha256']
        assert len(data) == item['bytes']
        target = args.out / 'downloads' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        verified.append({'path': relative, 'sha256': sha, 'bytes': len(data), 'http_header_matches': True})
        return data

    for stage in result['stages']:
        report = json.loads(download(stage['artifact']))
        assert report['job_id'] == first['job_id'] and report['trace_id'] == first['trace_id']
        for item in report['artifacts']:
            download(item)
    summary = {'case': 'C8-live-api', 'local_result': 'PASS', 'executor': args.executor,
               'job_id': first['job_id'], 'trace_id': first['trace_id'], 'idempotency_key': key,
               'same_key_statuses': [first_status, second_status], 'conflict_http': conflict_status,
               'final_status': state['status'], 'downloaded_artifacts': verified}
    save(args.out / 'case.json', summary)
    print(json.dumps({'case': 'C8', 'result': 'PASS', 'job_id': first['job_id'],
                      'trace_id': first['trace_id'], 'artifact_transfers_verified': len(verified)}))


if __name__ == '__main__':
    main()
