"""A06/241880538: consume an actual A report with B06's pinned public MDFixer code.

This independently replays repository artifacts; it does not assert B06 live attendance.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import pipeline

B06_COMMIT='c557a702f5fd1b105f7192715fb173eb7c491629'
B06_LAB_BLOB='9f558792709b1a68cd609429a392a9e8389bf8a9'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    original=args.source.resolve()
    report=json.loads((original/'incremental-check.json').read_text())
    request=json.loads((original/'request.json').read_text())
    sha,project=pipeline.snapshot(Path(request['repo']),request['target'],out/'target-project',
                                  out/'logs',request.get('project_subdir','.'))
    md=pipeline.repair_input(project,report,sha,'incremental-check',report['job_id'],report['trace_id'])
    path=pipeline.ROOT/'data/b06-public/labs/e8e10/lab.py'
    raw=path.read_bytes()
    blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert blob==B06_LAB_BLOB,'B06 code does not match the pinned repository blob'
    spec=importlib.util.spec_from_file_location('b06_pinned_mdfixer',path)
    b06=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b06)
    before=(project/'Makefile').read_bytes()
    diff,edits=b06.patch(project,md)
    assert before==(project/'Makefile').read_bytes()
    patch=out/'candidate.patch'
    patch.write_text(diff,encoding='utf-8')
    pipeline.save(out/'repair-input.json',md)
    pipeline.save(out/'repair-plan.json',edits)
    verdict=b06.validate(project,patch,out/'validation')
    assert verdict['accepted'] and all(verdict['checks'].values()),verdict
    final=pipeline.full(project,out/'final-full')
    assert not any(f['type']=='MISSING' for f in final['findings'])
    assert edits==[{'target':'main.o','dependency':'config.h','style':'direct'}],edits
    pipeline.save(out/'gate.json',{
        'passed':True,'classification':'independent offline cross-repository artifact replay',
        'a06_job_id':report['job_id'],'a06_trace_id':report['trace_id'],'target_commit':sha,
        'input_report_sha256':hashlib.sha256((original/'incremental-check.json').read_bytes()).hexdigest(),
        'b06_repository':'https://github.com/smwy-cj/DevOps-Pro',
        'b06_commit':B06_COMMIT,'b06_lab_git_blob':blob,'b06_lab_sha256':hashlib.sha256(raw).hexdigest(),
        'b06_live_participant':'NOT_RUN','validation':verdict,'final_findings':final['findings']})
    print('B06_OFFLINE_ACTUAL_REPORT_REPLAY_PASS',report['job_id'],flush=True)

if __name__=='__main__':main()
