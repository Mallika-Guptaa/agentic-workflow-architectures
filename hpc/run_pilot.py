"""HPC pilot harness. Final nine PyPSA/PYPOWER inputs are deliberately not substituted."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
ARCH=ROOT/'architecture'
sys.path.insert(0,str(ARCH))
sys.path.insert(0,str(ARCH/'plotting'))
from pilot.agent import ScriptedAgent
from pilot.engine import run as proposed
from pilot.baselines import run as baseline
from pilot.faults import inject
from pilot.memory import Memory

class MeasuredGenerator:
    """Share model weights across trials while keeping each agent's budgets separate."""
    def __init__(self,generator):
        self.generator=generator;self.identity=generator.identity;self.failure=None
    def __call__(self,messages,tools=None):
        try:return self.generator(messages,tools)
        except Exception as exc:
            # Budget failures belong to the model trial. Infrastructure faults stop the cohort.
            if not (isinstance(exc,RuntimeError) and str(exc).startswith(('Qwen input token budget','Qwen output token budget'))):
                self.failure=type(exc).__name__
            raise

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(path)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['smoke','matrix'],default='smoke')
    p.add_argument('--domains',nargs='+',choices=['power','climate'],default=['power'])
    p.add_argument('--repeats',type=int,default=1)
    p.add_argument('--agent-rounds',type=int,default=16)
    p.add_argument('--cache',default=os.environ.get('HPC_MODEL_CACHE',str(ROOT/'runtime/models')))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--offline',action='store_true',help='Explicit scripted test, never live model evidence')
    p.add_argument('--skip-plots',action='store_true',help='Useful for dependency-free harness tests')
    a=p.parse_args(argv)
    if not 1<=a.agent_rounds<=16:p.error('agent rounds must be 1..16')
    if not 1<=a.repeats<=20:p.error('repeats must be 1..20')
    if len(set(a.domains))!=len(a.domains):p.error('duplicate domains')
    if not a.offline and not os.environ.get('SLURM_JOB_ID'):
        p.error('Run live inference through hpc/submit.sh inside a Slurm GPU job')
    if a.output.exists():p.error('output directory already exists; choose a fresh directory')
    a.output.mkdir(parents=True)
    model=None
    if not a.offline:
        from pilot.qwen_model import LocalGenerator
        model=MeasuredGenerator(LocalGenerator(cache=a.cache,device='auto',dtype='bfloat16'))
    kind='offline_scripted' if a.offline else 'live_llm'
    plan=[('power','linear','P')] if a.mode=='smoke' else [
        (d,s,label) for d in a.domains for s in ('linear','dag','cyclic') for label in ('B1','B2','B3','B4','B5','P')]
    manifest=dict(cohort='analytical-pilot-qwen-cold-completion-v3',run_kind=kind,runs=[],
        scope='existing analytical pilot, NOT the nine final PyPSA/PYPOWER workflows',
        settings=dict(agent_rounds=a.agent_rounds,tool_call_limit=100,flaw='units',repairs=2,repeats=a.repeats,memory='cold isolated persistent store per trial',
                      mode=a.mode,domains=['power'] if a.mode=='smoke' else a.domains,
                      model=None if model is None else model.identity,
                      errors='failed independent output inputs per final workflow, three checks, range 0..3'),
        complete=False,expected_runs=len(plan)*a.repeats)
    save(a.output/'manifest.json',manifest)
    started=time.monotonic()
    try:
        for repeat in range(a.repeats):
            for domain,shape,label in plan:
                case=domain+'_'+shape;case_id=case+'__units'
                save(a.output/'progress.json',dict(state='running',architecture=label,case=case,repeat=repeat,completed=len(manifest['runs']),total=manifest['expected_runs']))
                spec=json.loads((ARCH/'examples'/f'{case}.json').read_text())
                data=json.loads((ARCH/'fixtures'/f'{domain}.json').read_text())['values']
                good=dict(source=(ARCH/'examples'/f'{case}.py').read_text(),connectors=[])
                candidate={**good,'source':inject(good['source'],'units',domain,shape)}
                if a.offline or label=='B1':agent=ScriptedAgent([good])
                else:
                    from pilot.qwen_agent import QwenAgent,NoToolsQwenAgent
                    agent=(NoToolsQwenAgent if label in ('B2','B3') else QwenAgent)(model,max_rounds=a.agent_rounds)
                    agent.trace_path=a.output/'agent-traces'/f'{case_id}-{label}-{repeat}.jsonl'
                memory=None
                try:
                    if label=='P':
                        # New store for each trial prevents cross-trial leakage. It remains on disk as evidence.
                        (a.output/'memory').mkdir(exist_ok=True)
                        memory=Memory(a.output/f'memory/{case_id}-{repeat}.sqlite')
                        report=proposed(candidate,spec,data,agent,memory,a.output/'runs',2)
                    else:report=baseline(label,candidate,spec,data,agent,a.output/'runs',2)
                finally:
                    if memory is not None:memory.close()
                if model is not None and model.failure:
                    raise RuntimeError('inference infrastructure failure: '+model.failure)
                manifest['runs'].append(dict(report='runs/'+report['run_id']+'.json',case_id=case_id,repeat=repeat))
                save(a.output/'manifest.json',manifest)
                print(json.dumps(dict(architecture=label,case=case,repeat=repeat,validated=report['success'],agent_failure_reason=(report.get('agent_diagnostics') or {}).get('failure_reason'),report=manifest['runs'][-1]['report'])),flush=True)
        if a.mode=='matrix':
            from export_scores import export
            export(a.output/'manifest.json',a.output/'scores.csv')
            if not a.skip_plots:
                subprocess.run([sys.executable,str(ARCH/'plotting/plot_errors.py'),'--input',str(a.output/'scores.csv'),'--output',str(a.output/'plots')],check=True)
        manifest['complete']=True;manifest['elapsed_seconds']=time.monotonic()-started
        save(a.output/'manifest.json',manifest)
        save(a.output/'progress.json',dict(state='completed',runs=len(manifest['runs']),mode=a.mode,run_kind=kind))
        print('Completed '+a.mode+' '+kind+'; results: '+str(a.output),flush=True)
        if a.mode=='smoke' and not report['success']:return 1
        return 0
    except Exception as exc:
        save(a.output/'progress.json',dict(state='incomplete',error_type=type(exc).__name__,completed=len(manifest['runs']),total=manifest['expected_runs']))
        print('Pilot stopped; incomplete results retained. Error type: '+type(exc).__name__,file=sys.stderr)
        return 2

if __name__=='__main__':raise SystemExit(main())
