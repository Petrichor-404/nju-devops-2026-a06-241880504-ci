"""241880504: verify the EChecker/MDFixer boundary against real Git projects.

The distinct module name preserves unittest discovery alongside E8-E10 tests.
"""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lab import fixture, scan
import pipeline
import server


class WangZikuanContracts(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / 'project'
        fixture(self.project)
        self.report = scan(self.project)
        self.commit = self.report['commit']
        self.envelope = {
            'schema_version': 'e11e12-1', 'kind': 'incremental-check',
            'commit': self.report['commit'], 'status': 'SUCCEEDED',
            'job_id': 'job-current', 'trace_id': 'trace-current', 'data': self.report,
        }

    def consume(self, envelope=None):
        return pipeline.repair_input(
            self.project, envelope or self.envelope, self.commit,
            'incremental-check', 'job-current', 'trace-current')

    def assert_rejected(self, code, envelope=None):
        before = (self.project / 'Makefile').read_bytes()
        with self.assertRaises(pipeline.Failure) as caught:
            self.consume(envelope)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual((self.project / 'Makefile').read_bytes(), before)

    def test_handoff_contains_current_missing_only(self):
        handoff = self.consume()
        self.assertEqual(handoff['commit'], self.report['commit'])
        self.assertEqual(handoff['findings'], [
            {'type': 'MISSING', 'target': 'main.o', 'dependency': 'config.h'}])
        self.assertIn('REDUNDANT', [item['type'] for item in self.report['findings']])

    def test_current_envelope_cannot_hide_stale_payload(self):
        self.envelope['data']['commit'] = '0' * 40
        self.assert_rejected('STALE_REPORT')

    def test_stale_outer_commit_is_rejected(self):
        self.envelope['commit'] = '0' * 40
        self.assert_rejected('STALE_REPORT')

    def test_cross_job_artifact_is_rejected(self):
        self.envelope['job_id'] = 'job-other'
        self.assert_rejected('TASK_MISMATCH')

    def test_cross_trace_artifact_is_rejected(self):
        self.envelope['trace_id'] = 'trace-other'
        self.assert_rejected('TASK_MISMATCH')

    def test_wrong_kind_is_rejected_before_patch(self):
        self.envelope['kind'] = 'fixed-md'
        self.assert_rejected('ARTIFACT_TYPE_MISMATCH')

    def test_modified_findings_are_independently_rejected(self):
        self.envelope['data']['findings'][0]['dependency'] = 'extra.h'
        self.assert_rejected('REPORT_MISMATCH')

    def test_dirty_project_is_rejected(self):
        (self.project / 'config.h').write_text('#define VALUE 9\n')
        self.assert_rejected('DIRTY_WORKTREE')

    def test_changed_configuration_is_rejected(self):
        self.envelope['data']['key']['flags'] = '-O1'
        self.assert_rejected('REPORT_MISMATCH')

    def test_nested_snapshot_retains_actual_repository_commit(self):
        # Place the teaching project beneath a tracked repository subdirectory.
        from lab import run
        parent = self.root / 'team'
        parent.mkdir()
        run(['git', 'init', '-b', 'main'], parent)
        run(['git', 'config', 'user.name', '241880504'], parent)
        run(['git', 'config', 'user.email', '241880504@localhost'], parent)
        nested = parent / 'component'
        import shutil
        shutil.copytree(self.project, nested, ignore=shutil.ignore_patterns('.git'))
        from lab import commit
        sha = commit(parent, 'track actual nested C component')
        actual_sha, project = pipeline.snapshot(parent, sha, self.root / 'snapshot',
                                                 self.root / 'logs', 'component')
        self.assertEqual(actual_sha, sha)
        self.assertEqual(scan(project)['commit'], sha)
        self.assertEqual(scan(project)['findings'], self.report['findings'])

    def test_snapshot_subdirectory_cannot_escape_checkout(self):
        with self.assertRaises(pipeline.Failure) as caught:
            pipeline.snapshot(self.project, self.report['commit'], self.root / 'snapshot',
                              self.root / 'logs', '../project')
        self.assertEqual(caught.exception.code, 'UNSUPPORTED_PROJECT')

    def test_restart_keeps_finished_job_and_rejects_interrupted_job(self):
        jobs = self.root / 'jobs'
        for jid, status in [('job-finished', 'SUCCEEDED'), ('job-interrupted', 'RUNNING')]:
            pipeline.save(jobs / jid / 'state.json', {
                'job_id': jid, 'status': status, 'idempotency_key': jid,
                'request_hash': 'a' * 64, 'trace_id': 'trace-saved'})
        store = server.Store(jobs)
        self.addCleanup(store.pool.shutdown)
        self.assertEqual(store.jobs['job-finished']['status'], 'SUCCEEDED')
        self.assertEqual(store.jobs['job-finished']['trace_id'], 'trace-saved')
        self.assertEqual(store.jobs['job-interrupted']['error']['code'], 'SERVER_RESTARTED')
        persisted = json.loads((jobs / 'job-interrupted/state.json').read_text())
        self.assertEqual(persisted['status'], 'FAILED')

    def test_idempotency_survives_store_restart(self):
        jobs = self.root / 'jobs'
        request = {'mode': 'e11-a', 'repo': str(pipeline.ROOT / 'data/project'),
                   'base': 'a' * 40, 'target': 'b' * 40}
        first = server.Store(jobs)
        with patch.object(first.pool, 'submit'):
            submitted = first.submit(request, 'persisted-key')
        first.pool.shutdown()
        second = server.Store(jobs)
        self.addCleanup(second.pool.shutdown)
        with patch.object(second.pool, 'submit') as submit:
            repeated = second.submit(copy.deepcopy(request), 'persisted-key')
            self.assertEqual(submitted['job_id'], repeated['job_id'])
            self.assertEqual(repeated['error']['code'], 'SERVER_RESTARTED')
            submit.assert_not_called()
            with self.assertRaisesRegex(ValueError, 'IDEMPOTENCY_CONFLICT'):
                second.submit(dict(request, target='c' * 40), 'persisted-key')


if __name__ == '__main__':
    unittest.main()
