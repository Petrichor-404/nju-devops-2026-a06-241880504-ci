"""241880538: exercise the actual HTTP boundary and task lifecycle."""
from concurrent.futures import ThreadPoolExecutor
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pipeline
import server


class CaiLiyangHTTPContracts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.httpd = server.create_server('127.0.0.1', 0, self.root/'jobs')
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:'+str(self.httpd.server_port)
        self.request = {'mode':'e11-a','repo':str(pipeline.ROOT/'data/project'),
                        'base':'a'*40,'target':'b'*40}

    def tearDown(self):
        self.httpd.shutdown()
        self.thread.join()
        self.httpd.server_close()
        self.httpd.store.pool.shutdown()
        self.temp.cleanup()

    def call(self, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = Request(self.url+path, data=data, headers={'Content-Type':'application/json'})
        try:response = urlopen(request, timeout=10)
        except HTTPError as error:response = error
        with response:return response.status, json.loads(response.read())

    def test_incomplete_e12_is_rejected_before_job_allocation(self):
        request = dict(self.request,mode='e12')
        with patch.object(self.httpd.store.pool,'submit') as submit:
            status,_ = self.call('/v1/jobs',{'idempotency_key':'incomplete','input':request})
        self.assertEqual(status,400)
        submit.assert_not_called()
        self.assertEqual(self.httpd.store.jobs,{})
        self.assertEqual(list((self.root/'jobs').iterdir()),[])

    def test_invalid_commit_timeout_and_subdirectory_return_400(self):
        changes = [{'target':'main'},{'base':123},{'build_timeout':True},
                   {'build_timeout':0},{'build_timeout':1801},
                   {'project_subdir':'../other'},{'expected_output':1}]
        with patch.object(self.httpd.store.pool,'submit') as submit:
            for i,change in enumerate(changes):
                with self.subTest(change=change):
                    status,_ = self.call('/v1/jobs',{'idempotency_key':'invalid-'+str(i),
                                                   'input':dict(self.request,**change)})
                    self.assertEqual(status,400)
        submit.assert_not_called()
        self.assertEqual(self.httpd.store.jobs,{})

    def test_concurrent_retries_allocate_only_one_task_with_one_trace(self):
        body = {'idempotency_key':'concurrent','input':self.request}
        with patch.object(self.httpd.store.pool,'submit') as submit:
            with ThreadPoolExecutor(max_workers=8) as clients:
                replies = list(clients.map(lambda _:self.call('/v1/jobs',body),range(12)))
            self.assertTrue(all(status==202 for status,_ in replies))
            self.assertEqual(len({r['job_id'] for _,r in replies}),1)
            self.assertEqual(len({r['trace_id'] for _,r in replies}),1)
            self.assertTrue(replies[0][1]['trace_id'].startswith('trace-'))
            self.assertEqual(submit.call_count,1)
        jid = replies[0][1]['job_id']
        self.assertEqual(self.call('/v1/jobs/'+jid+'/artifacts')[0],409)
        status,_ = self.call('/v1/jobs',dict(body,input=dict(self.request,target='c'*40)))
        self.assertEqual(status,409)

    def test_running_and_completed_job_keep_the_submission_trace(self):
        started,release = threading.Event(),threading.Event()
        seen = {}
        def execute(request,out,jid,trace):
            seen.update(job_id=jid,trace_id=trace)
            started.set()
            release.wait(10)
            result={'status':'SUCCEEDED','job_id':jid,'trace_id':trace}
            pipeline.save(out/'result.json',result)
            return result
        with patch.object(server,'execute',side_effect=execute):
            _,first = self.call('/v1/jobs',{'idempotency_key':'lifecycle','input':self.request})
            try:
                self.assertTrue(started.wait(5))
                _,running = self.call('/v1/jobs/'+first['job_id'])
                self.assertEqual(running['status'],'RUNNING')
                self.assertEqual(first['trace_id'],running['trace_id'])
                self.assertEqual(first['trace_id'],seen['trace_id'])
            finally:release.set()
            self.httpd.store.pool.shutdown(wait=True)
        _,result = self.call('/v1/jobs/'+first['job_id']+'/artifacts')
        self.assertEqual(result['trace_id'],first['trace_id'])
        recovered = server.Store(self.root/'jobs')
        try:
            repeat = recovered.submit(copy.deepcopy(self.request),'lifecycle')
            self.assertEqual(repeat['status'],'SUCCEEDED')
            self.assertEqual(repeat['trace_id'],first['trace_id'])
        finally:recovered.pool.shutdown()

    def test_mutating_callers_request_does_not_change_queued_work(self):
        with patch.object(self.httpd.store.pool,'submit') as submit:
            submitted = self.httpd.store.submit(self.request,'snapshot')
            self.request['target']='c'*40
            self.assertEqual(submit.call_args.args[2]['target'],'b'*40)
            self.assertEqual(submitted['status'],'QUEUED')


class CaiLiyangTimeoutContracts(unittest.TestCase):
    def test_draft_timeout_remains_a_timeout_in_the_whole_job(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            request={'mode':'e12','repo':str(root),'base':'a'*40,'target':'b'*40,
                     'candidate':str(root/'candidate.Dockerfile')}
            with patch.object(pipeline,'snapshot',side_effect=[('a'*40,root),('b'*40,root)]), \
                    patch('draft.autobuild.auto_build',return_value={'status':'TIMED_OUT','error':'build exceeded 1s'}):
                result=pipeline.execute(request,root/'out','job-timeout','trace-timeout')
            self.assertEqual(result['status'],'TIMED_OUT')
            self.assertEqual(result['error']['code'],'DRAFT_TIMED_OUT')
            self.assertEqual(result['trace_id'],'trace-timeout')
            self.assertEqual(result['stages'],[])


if __name__=='__main__':unittest.main()
