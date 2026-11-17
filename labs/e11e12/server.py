"""Single-worker asynchronous classroom job API, bound to loopback by default."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import copy
import re
from pathlib import Path
import threading
import uuid
from urllib.parse import unquote
from pipeline import ROOT,execute,save

def validate_request(request):
    """Reject incomplete stage inputs before allocating a job or Docker build."""
    if not isinstance(request,dict):raise ValueError('input must be a JSON object')
    mode=request.get('mode')
    if mode not in ('e11-a','e11-b','e12'):raise ValueError('Unknown mode')
    required=['repo','base','target']
    if mode in ('e11-b','e12'):required.append('candidate')
    if mode=='e11-b':required.append('fixed_report')
    for field in required:
        if not isinstance(request.get(field),str) or not request[field].strip():
            raise ValueError(field+' must be a nonempty string')
    for field in ('base','target'):
        if not re.fullmatch(r'[0-9a-f]{40}',request[field]):
            raise ValueError(field+' must be a full lowercase 40-character commit SHA')
    for field in ('repo','candidate','fixed_report'):
        if field in request:
            if not isinstance(request[field],str) or not request[field]:raise ValueError(field+' must be a nonempty string')
            path=Path(request[field]).resolve()
            if not path.is_relative_to((ROOT/'data').resolve()):raise ValueError(field+' must be under /course/data')
    if 'project_subdir' in request:
        value=request['project_subdir']
        if not isinstance(value,str) or not value or Path(value).is_absolute() or '..' in Path(value).parts:
            raise ValueError('project_subdir must be a relative directory inside the snapshot')
    if 'expected_output' in request and not isinstance(request['expected_output'],str):
        raise ValueError('expected_output must be a string')
    if 'project' in request:
        from real_project import Project
        project=Project(request['project'])
        if request.get('project_subdir',project.subdir)!=project.subdir:
            raise ValueError('Conflicting project subdirectories')
    for field in ('fixed_report_sha256','candidate_sha256'):
        if field in request and (not isinstance(request[field],str) or not re.fullmatch(r'[0-9a-f]{64}',request[field])):
            raise ValueError(field+' must be a lowercase SHA256')
    timeout=request.get('build_timeout',600)
    if isinstance(timeout,bool) or not isinstance(timeout,int) or not 1<=timeout<=1800:
        raise ValueError('build_timeout must be an integer from 1 to 1800')

class Store:
    def __init__(self, root):
        self.root=root;root.mkdir(parents=True,exist_ok=True)
        self.lock=threading.Lock();self.pool=ThreadPoolExecutor(max_workers=1)
        self.jobs={};self.keys={}
        for p in root.glob('job-*/state.json'):
            state=json.loads(p.read_text())
            if state['status'] in ('QUEUED','RUNNING'):
                state.update(status='FAILED',error={'code':'SERVER_RESTARTED','message':'Resubmit with a new key'})
                save(p,state)
            self.jobs[state['job_id']]=state
            self.keys[state['idempotency_key']]=(state['request_hash'],state['job_id'])
    def submit(self, request, key):
        if not isinstance(key,str) or not key or len(key)>128:raise ValueError('idempotency_key required, max 128 characters')
        validate_request(request)
        request=copy.deepcopy(request)
        digest=hashlib.sha256(json.dumps(request,sort_keys=True).encode()).hexdigest()
        with self.lock:
            if key in self.keys:
                old,jid=self.keys[key]
                if old!=digest:raise ValueError('IDEMPOTENCY_CONFLICT')
                return dict(self.jobs[jid])
            jid='job-'+uuid.uuid4().hex
            state={'schema_version':'e11e12-1','job_id':jid,'trace_id':'trace-'+uuid.uuid4().hex,
                   'status':'QUEUED','idempotency_key':key,'request_hash':digest}
            self.jobs[jid]=state;self.keys[key]=(digest,jid);save(self.root/jid/'state.json',state)
            self.pool.submit(self.work,jid,request)
            return dict(state)
    def work(self,jid,request):
        state=self.jobs[jid]
        with self.lock:state['status']='RUNNING';save(self.root/jid/'state.json',state)
        try:r=execute(request,self.root/jid/'evidence',jid,state['trace_id'])
        except Exception as ex:r={'status':'FAILED','error':{'code':'WORKER_FAILED','message':str(ex)}}
        with self.lock:
            state.update({k:r[k] for k in ('status','trace_id','error') if k in r});save(self.root/jid/'state.json',state)

def create_server(host='127.0.0.1',port=8080,root=None):
    store=Store(root if root is not None else ROOT/'work/api-jobs')
    class Handler(BaseHTTPRequestHandler):
        def reply(self,code,obj):
            data=json.dumps(obj,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.end_headers();self.wfile.write(data)
        def do_POST(self):
            if self.path!='/v1/jobs':return self.reply(404,{'error':'NOT_FOUND'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=65536:raise ValueError('Request size must be 1..65536')
                body=json.loads(self.rfile.read(size));state=store.submit(body['input'],body['idempotency_key']);self.reply(202,state)
            except (ValueError,KeyError,TypeError) as ex:self.reply(409 if str(ex)=='IDEMPOTENCY_CONFLICT' else 400,{'error':str(ex)})
        def do_GET(self):
            if self.path=='/health':return self.reply(200,{'status':'ok','schema_version':'e11e12-1'})
            parts=self.path.split('?')[0].strip('/').split('/')
            if len(parts)<3 or parts[:2]!=['v1','jobs'] or parts[2] not in store.jobs:return self.reply(404,{'error':'NOT_FOUND'})
            jid=parts[2];out=store.root/jid/'evidence'
            if len(parts)==3:return self.reply(200,dict(store.jobs[jid]))
            if parts[3:]==['artifacts']:
                if not (out/'result.json').exists():return self.reply(409,{'error':'RESULT_NOT_READY'})
                return self.reply(200,json.loads((out/'result.json').read_text()))
            if len(parts)>=5 and parts[3]=='files':
                name=unquote('/'.join(parts[4:]));path=(out/name).resolve()
                if not path.is_relative_to(out.resolve()) or '.git' in path.parts or not path.is_file():return self.reply(404,{'error':'NOT_FOUND'})
                data=path.read_bytes();self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('X-Content-SHA256',hashlib.sha256(data).hexdigest());self.end_headers();self.wfile.write(data);return
            self.reply(404,{'error':'NOT_FOUND'})
    httpd=ThreadingHTTPServer((host,port),Handler)
    httpd.store=store
    return httpd

def serve(host='127.0.0.1',port=8080):
    httpd=create_server(host,port)
    try:httpd.serve_forever()
    finally:
        httpd.server_close()
        httpd.store.pool.shutdown()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=8080);a=p.parse_args();serve(a.host,a.port)
