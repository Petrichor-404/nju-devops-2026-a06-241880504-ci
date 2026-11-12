"""Exercise the shared API through an SSH-forwarded localhost URL."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--key', required=True)
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--participant', default='A06 client over SSH forwarding')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    records = []

    def save(name, value):
        path = args.out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def call(path, body=None):
        data = None if body is None else json.dumps(body, sort_keys=True).encode()
        request = Request(args.url.rstrip('/') + path, data=data,
                          headers={'Content-Type': 'application/json'} if data else {})
        try:
            response = urlopen(request, timeout=30)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read()
            headers = dict(response.headers.items())
            record = {'time': datetime.now(timezone.utc).isoformat(),
                      'method': 'POST' if body is not None else 'GET',
                      'path': path, 'status': response.status,
                      'response_sha256': hashlib.sha256(raw).hexdigest()}
            if data is not None:
                record.update(request=body, request_sha256=hashlib.sha256(data).hexdigest())
            if headers.get('Content-Type', '').startswith('application/json'):
                value = json.loads(raw)
                record['response'] = value
            else:
                value = raw
            records.append(record)
            save('http-log.json', records)
            return response.status, value, headers, raw

    status, health, _, _ = call('/health')
    assert status == 200 and health['schema_version'] == 'e11e12-1'
    original_bytes = args.request.read_bytes()
    request = json.loads(original_bytes)
    save('request.json', request)
    body = {'idempotency_key': args.key, 'input': request}
    status, first, _, _ = call('/v1/jobs', body)
    assert status == 202, first
    jid = first['job_id']
    assert first['trace_id'].startswith('trace-')
    save('first-submit.json', first)
    status, repeated, _, _ = call('/v1/jobs', body)
    assert status == 202 and repeated['job_id'] == jid
    changed = dict(body, input=dict(request, target=request['base']))
    status, conflict, _, _ = call('/v1/jobs', changed)
    assert status == 409 and conflict['error'] == 'IDEMPOTENCY_CONFLICT'
    status, invalid, _, _ = call('/v1/jobs', {'idempotency_key': args.key+'-invalid', 'input': {}})
    assert status == 400
    ready_status, _, _, _ = call('/v1/jobs/'+jid+'/artifacts')
    assert ready_status in (200, 409)
    deadline = time.monotonic() + args.timeout
    while True:
        status, state, _, _ = call('/v1/jobs/'+jid)
        assert status == 200
        if state['status'] in ('SUCCEEDED', 'FAILED', 'TIMED_OUT'):
            break
        assert time.monotonic() < deadline, 'API job timed out at client'
        time.sleep(1)
    save('final-state.json', state)
    assert state['status'] == 'SUCCEEDED', state
    status, result, _, _ = call('/v1/jobs/'+jid+'/artifacts')
    assert status == 200 and result['status'] == 'SUCCEEDED'
    assert result['trace_id'] == state['trace_id'] == first['trace_id']
    save('result.json', result)
    downloaded = {}

    def download(reference):
        prefix = 'artifact://' + jid + '/'
        assert reference['uri'].startswith(prefix)
        name = reference['uri'][len(prefix):]
        target = (args.out / 'files' / name).resolve()
        assert target.is_relative_to((args.out / 'files').resolve())
        status, _, headers, data = call('/v1/jobs/'+jid+'/files/'+quote(name, safe='/'))
        digest = hashlib.sha256(data).hexdigest()
        assert status == 200 and digest == reference['sha256']
        assert headers['X-Content-SHA256'] == digest and len(data) == reference['bytes']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        downloaded[name] = {'sha256': digest, 'bytes': len(data), 'header_matches': True}
        return data

    for stage in result['stages']:
        envelope = json.loads(download(stage['artifact']))
        assert envelope['job_id'] == jid and envelope['trace_id'] == state['trace_id']
        expected = result['base_commit'] if stage['name'] == 'full-check' else result['target_commit']
        assert envelope['commit'] == expected and envelope['status'] == 'SUCCEEDED'
        for reference in envelope['artifacts']:
            download(reference)
    for path in ('%2e%2e/state.json', '.git/config'):
        status, _, _, _ = call('/v1/jobs/'+jid+'/files/'+path)
        assert status == 404
    handoff = json.loads((args.out/'files/repair-input.json').read_text())
    assert handoff['data']['findings'] and all(f['type']=='MISSING' for f in handoff['data']['findings'])
    save('download-verification.json', downloaded)
    save('gate.json', {'passed': True, 'job_id': jid, 'trace_id': state['trace_id'],
                      'request_sha256': hashlib.sha256(original_bytes).hexdigest(),
                      'same_key_same_job': True, 'conflict_status': 409,
                      'invalid_request_status': 400, 'traversal_status': 404,
                      'downloaded_files': len(downloaded), 'artifact_hashes_verified': True,
                      'initial_result_status': ready_status,
                      'participant': args.participant,
                      'b06_remote_participant': 'NOT_RUN'})
    print('API_ACCEPTANCE_PASS', jid, state['trace_id'], len(downloaded), flush=True)


if __name__ == '__main__':
    main()
