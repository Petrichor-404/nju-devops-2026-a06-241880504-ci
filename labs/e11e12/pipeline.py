"""Compose the existing E5-E10 teaching components using versioned artifacts."""
import argparse
import hashlib
import json
import re
import shlex
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'labs/e8e10'), str(ROOT / 'labs/e11e12/vendor'), '/app']
from lab import scan, patch, validate, missing_handoff

class Failure(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)

def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def artifact(path, out, job_id):
    return {'uri': f'artifact://{job_id}/{path.relative_to(out).as_posix()}',
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes':path.stat().st_size}

def check_envelope(report, commit, kind=None, job_id=None, trace_id=None):
    if not isinstance(report, dict):
        raise Failure('SCHEMA_MISMATCH', 'Report must be an object')
    if report.get('schema_version') != 'e11e12-1':
        raise Failure('SCHEMA_MISMATCH', 'Expected e11e12-1')
    if report.get('commit') != commit:
        raise Failure('STALE_REPORT', 'Report belongs to another commit')
    if report.get('status') != 'SUCCEEDED':
        raise Failure('UPSTREAM_FAILED', 'Upstream stage did not succeed')
    if kind and report.get('kind') != kind:
        raise Failure('ARTIFACT_TYPE_MISMATCH', kind)
    if ((job_id is not None and report.get('job_id') != job_id) or
            (trace_id is not None and report.get('trace_id') != trace_id)):
        raise Failure('TASK_MISMATCH', 'Report belongs to another job or trace')

def repair_input(project, envelope, commit, kind, job_id, trace_id, adapter=None):
    """Verify the complete current report before exporting only MISSING edges."""
    check_envelope(envelope, commit, kind, job_id, trace_id)
    payload = envelope.get('data')
    if not isinstance(payload, dict) or payload.get('commit') != commit:
        raise Failure('STALE_REPORT', 'Report data commit mismatch')
    try:
        return adapter.missing_handoff(project, payload) if adapter else missing_handoff(project, payload)
    except ValueError as exc:
        raise Failure(str(exc), 'MDFixer input failed independent current-project verification') from exc

def load_artifact(path, expected_sha256):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected_sha256:
        raise Failure('ARTIFACT_HASH_MISMATCH','Artifact content changed during transfer')
    return json.loads(data)

def command(argv, cwd, log):
    log.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=120)
    log.write_text(p.stdout+p.stderr, encoding='utf-8')
    if p.returncode:
        raise Failure('COMMAND_FAILED', f'{argv[0]} failed; see {log.name}')
    return p.stdout.strip()

def snapshot(repo, revision, dest, logs, subdir='.', adapter=None):
    sha = command(['git','rev-parse','--verify',revision+'^{commit}'], repo, logs/(dest.name+'-resolve.log'))
    command(['git','clone','--no-hardlinks','--no-checkout',str(repo),str(dest)], repo, logs/(dest.name+'-clone.log'))
    command(['git','checkout','--detach',sha], dest, logs/(dest.name+'-checkout.log'))
    project = (dest / subdir).resolve()
    if not project.is_relative_to(dest.resolve()) or not project.is_dir():
        raise Failure('UNSUPPORTED_PROJECT', 'project_subdir must stay inside the Git snapshot')
    # E8-E10 profile; fail early instead of silently ignoring other targets.
    names = {p.name for p in project.glob('*.c')}
    if adapter:
        adapter.directory(project)
    elif names != {'main.c','helper.c'} or not (project/'config.h').is_file():
        raise Failure('UNSUPPORTED_PROJECT', 'Expected main.c/helper.c/config.h and explicit Make rules')
    return sha, project

def full(project, folder, adapter=None):
    from buildchecker.fullcheck import full_check
    options = {} if adapter is None else {'clean_command': shlex.join(adapter.config['clean']),
                                         'build_command': shlex.join(adapter.config['build'])}
    report = full_check(project, folder, **options)
    if report.get('status') != 'SUCCEEDED':
        raise Failure('FULL_CHECK_FAILED', str(report.get('error', report.get('error_code'))))
    return report

def normalized(findings, targets=('main.o','helper.o')):
    return sorted((f['type'],f['target'],f['dependency']) for f in findings if f['target'] in targets)

def execute(request, out, job_id=None, trace_id=None):
    job_id = job_id or 'job-'+uuid.uuid4().hex
    trace_id = trace_id or 'trace-'+uuid.uuid4().hex
    if out.exists() and any(out.iterdir()):
        raise Failure('OUTPUT_EXISTS', 'Use a fresh output directory')
    out.mkdir(parents=True, exist_ok=True)
    result = {'schema_version':'e11e12-1','job_id':job_id,'trace_id':trace_id,'status':'RUNNING','stages':[]}
    save(out/'request.json',request)
    def stage(name, commit, payload, files=()):
        envelope = {'schema_version':'e11e12-1','job_id':job_id,'trace_id':trace_id,'kind':name,
                    'commit':commit,'status':'SUCCEEDED','data':payload,
                    'artifacts':[artifact(p,out,job_id) for p in files]}
        save(out/(name+'.json'),envelope)
        result['stages'].append({'name':name,'artifact':artifact(out/(name+'.json'),out,job_id)})
        return envelope
    try:
        mode=request['mode']
        adapter = None
        if 'project' in request:
            from real_project import Project
            adapter = Project(request['project'])
        scan_project = adapter.scan if adapter else scan
        patch_project = adapter.patch if adapter else patch
        validate_project = adapter.validate if adapter else validate
        targets = tuple(adapter.sources) if adapter else ('main.o','helper.o')
        subdir = adapter.subdir if adapter else request.get('project_subdir','.')
        if adapter and request.get('project_subdir',subdir) != subdir:
            raise Failure('INVALID_REQUEST','Conflicting project subdirectories')
        if mode not in ('e11-a','e11-b','e12'):
            raise Failure('INVALID_REQUEST','Unknown mode')
        repo=Path(request['repo']).resolve()
        if not repo.is_dir():
            raise Failure('INVALID_REQUEST','Repository missing')
        base=out/'base-project'; target=out/'target-project'
        base_sha,base=snapshot(repo,request['base'],base,out/'logs',subdir,adapter)
        target_sha,target=snapshot(repo,request['target'],target,out/'logs',subdir,adapter)
        result.update(base_commit=base_sha,target_commit=target_sha)
        if mode in ('e11-b','e12'):
            from draft.autobuild import auto_build
            candidate=Path(request['candidate']).resolve()
            if request.get('candidate_sha256') and hashlib.sha256(candidate.read_bytes()).hexdigest()!=request['candidate_sha256']:
                raise Failure('CANDIDATE_HASH_MISMATCH','Candidate Dockerfile changed')
            draft=auto_build(target,candidate,out/'draft-build',request.get('expected_output','1'),timeout=request.get('build_timeout',600))
            if draft['status']!='SUCCEEDED':
                code = 'DRAFT_TIMED_OUT' if draft['status']=='TIMED_OUT' else 'DRAFT_FAILED'
                raise Failure(code,draft.get('error','Inspect draft-build logs'))
            stage('draft',target_sha,draft,[out/'draft-build/result.json'])
        if mode in ('e11-a','e12'):
            base_full=full(base,out/'baseline-full',adapter)
            old=scan_project(base)
            edges=json.loads((out/'baseline-full/actual-graph.json').read_text())
            projected={t:sorted({e['dependency'] for e in edges if e['target']==t}) for t in targets}
            if projected != old['actual']:
                raise Failure('GRAPH_MISMATCH','BuildChecker baseline differs from GCC observations')
            old['actual']=projected
            old['baseline_source']={'commit':base_sha,'graph':artifact(out/'baseline-full/actual-graph.json',out,job_id),
                                    'verification':'BuildChecker strace graph equals GCC object projection'}
            save(out/'baseline-cache.json',old)
            baseline=stage('full-check',base_sha,base_full,[out/'baseline-full/actual-graph.json',out/'baseline-full/findings.json',out/'baseline-cache.json'])
            check_envelope(baseline,base_sha,'full-check')
            current=scan_project(target,old)
            save(out/'incremental-report.json',current)
            reference=full(target,out/'target-full',adapter)
            if normalized(reference['findings'],targets) != normalized(current['findings'],targets):
                raise Failure('FINDINGS_MISMATCH','Incremental/full object-target findings differ')
            target_edges=json.loads((out/'target-full/actual-graph.json').read_text())
            target_projection={t:sorted({e['dependency'] for e in target_edges if e['target']==t}) for t in targets}
            if target_projection != current['actual']:
                raise Failure('GRAPH_MISMATCH','Incremental graph differs from target BuildChecker observations')
            save(out/'comparison.json',{'passed':True,'base_commit':base_sha,'target_commit':target_sha,
                                      'actual':target_projection,'findings':normalized(current['findings'],targets),
                                      'reused':current['reused'],'refreshed':current['refreshed'],
                                      'added':current['added'],'resolved':current['resolved'],'unchanged':current['unchanged']})
            md_envelope=stage('incremental-check',target_sha,current,[out/'incremental-report.json',out/'target-full/findings.json'])
        else:
            # E11-B still consumes a fixed MD input, separately from A's live output.
            fixed=Path(request['fixed_report'])
            envelope=(load_artifact(fixed,request['fixed_report_sha256']) if 'fixed_report_sha256' in request
                      else json.loads(fixed.read_text(encoding='utf-8')))
            check_envelope(envelope,target_sha,'fixed-md')
            current=envelope['data']
            if current.get('commit') != target_sha:
                raise Failure('STALE_REPORT','Fixed report data commit mismatch')
            save(out/'fixed-md-input.json',envelope)
            md_envelope=stage('fixed-md',target_sha,current,[out/'fixed-md-input.json'])
        if mode in ('e11-b','e12'):
            reference=result['stages'][-1]['artifact']
            md_envelope=load_artifact(out/(md_envelope['kind']+'.json'),reference['sha256'])
            expected_kind='incremental-check' if mode=='e12' else 'fixed-md'
            current=repair_input(target,md_envelope,target_sha,expected_kind,job_id,trace_id,adapter)
            input_path=out/'repair-input.json'
            save(input_path,{'schema_version':'e11e12-1','job_id':job_id,'trace_id':trace_id,
                             'kind':'missing-only','commit':target_sha,'status':'SUCCEEDED',
                             'data':current,'source_report':reference})
            before=(target/'Makefile').read_bytes()
            diff,edits=patch_project(target,current)
            if not diff:
                raise Failure('NO_MISSING_DEPENDENCY','No MD to repair')
            patchfile=out/'candidate.patch';patchfile.write_text(diff,encoding='utf-8')
            save(out/'repair-plan.json',edits)
            stage('repair',target_sha,{'edits':edits,'input_report':reference,'input_md':artifact(input_path,out,job_id)},[patchfile,out/'repair-plan.json',input_path])
            verdict=validate_project(target,patchfile,out/'validation')
            if not verdict['accepted']:
                raise Failure('REPAIR_REJECTED',str(verdict))
            try:
                final=full(target,out/'final-full',adapter)
                if any(f['type']=='MISSING' for f in final['findings']):
                    raise Failure('RECHECK_FAILED','MD remains; working-copy declaration restored')
            except Exception:
                (target/'Makefile').write_bytes(before)
                save(out/'rollback.json',{'makefile_restored':(target/'Makefile').read_bytes()==before,
                                         'target_commit':target_sha})
                raise
            stage('recheck',target_sha,{'validation':verdict,'findings':final['findings'],'patched_makefile_sha256':hashlib.sha256((target/'Makefile').read_bytes()).hexdigest()},[out/'validation/validation.json',out/'final-full/findings.json'])
        result['status']='SUCCEEDED'
    except (Failure,ValueError,OSError,KeyError,subprocess.TimeoutExpired) as exc:
        timed_out = isinstance(exc,subprocess.TimeoutExpired) or getattr(exc,'code',None)=='DRAFT_TIMED_OUT'
        result.update(status='TIMED_OUT' if timed_out else 'FAILED',error={'code':getattr(exc,'code','EXECUTION_FAILED'),'message':str(exc)})
    result['artifacts']=[artifact(p,out,job_id) for p in sorted(out.rglob('*')) if p.is_file() and '.git' not in p.parts and not p.is_symlink()]
    save(out/'result.json',result)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--request',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();r=execute(json.loads(a.request.read_text(encoding='utf-8')),a.out.resolve());print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['status']=='SUCCEEDED' else 1

if __name__=='__main__':raise SystemExit(main())
