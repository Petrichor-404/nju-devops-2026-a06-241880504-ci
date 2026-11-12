"""241880538: integrate a maintained header-removal commit and reject stale MD."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import pipeline
# pipeline imports the E8 lab first; select the E11 acceptance module explicitly.
sys.path.insert(0,str(pipeline.ROOT/'labs/e11e12'))
from run_wangzikuan import verify_result

BASE='539407b9966eecb62e8898e03e6356b3b0c35f07'
TARGET='57bb30fc89456051d1eeca1eeeebc89c03845e8d'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    request={'mode':'e11-a','repo':str(pipeline.ROOT/'data/real-project'),
             'base':BASE,'target':TARGET,'project_subdir':'experiments/e11e12/dependency-counter',
             'candidate':str(pipeline.ROOT/'data/real-candidate.Dockerfile'),
             'expected_output':'1','build_timeout':600}
    rows=[]
    for mode in ('e11-a','e12'):
        request=dict(request,mode=mode)
        result=pipeline.execute(request,out/mode)
        stages=['full-check','incremental-check'] if mode=='e11-a' else ['draft','full-check','incremental-check','repair','recheck']
        verify_result(out/mode,stages)
        current=json.loads((out/mode/'incremental-report.json').read_text())
        assert current['resolved']==[['MISSING','helper.o','extra.h']],current
        assert current['added']==[],current
        assert current['findings']==[
            {'type':'MISSING','target':'main.o','dependency':'config.h'},
            {'type':'REDUNDANT','target':'main.o','dependency':'unused.h'}],current
        if mode=='e12':
            md=json.loads((out/mode/'repair-input.json').read_text())['data']['findings']
            assert md==[{'type':'MISSING','target':'main.o','dependency':'config.h'}],md
            edits=json.loads((out/mode/'repair-plan.json').read_text())
            assert edits==[{'target':'main.o','dependency':'config.h','style':'direct'}],edits
        rows.append({'mode':mode,'status':result['status'],'job_id':result['job_id'],
                     'trace_id':result['trace_id'],'resolved':current['resolved'],
                     'request_sha256':hashlib.sha256((out/mode/'request.json').read_bytes()).hexdigest()})
        print(mode,'HEADER_REMOVAL_PASS',result['job_id'],flush=True)
    pipeline.save(out/'real-dataset.json',{
        'repository':'https://gitee.com/yuisawe/nju-devops-2026-a06',
        'classification':'team-maintained small teaching C/Make project; not an external production project',
        'project_subdir':request['project_subdir'],'base_commit':BASE,'target_commit':TARGET,
        'base_author':'241880504','target_author':'241880538','generated_by_prepare':False,
        'change':'Remove helper.c extra.h include and preserve program output; resolved MD must not reach MDFixer'})
    pipeline.save(out/'gate.json',{'passed':True,'student':'241880538','cases':rows,
                                  'resolved_md_excluded_from_repair':True,'b06_live_participant':'NOT_RUN'})
    pipeline.save(pipeline.ROOT/'data/cailiyang-request.json',request)

if __name__=='__main__':main()
