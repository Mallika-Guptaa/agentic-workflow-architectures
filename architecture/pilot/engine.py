"""Minimal orchestration for architecture P; evaluator and tools remain separate."""
import copy
import json
import platform
import importlib.metadata
import time
import uuid
from pathlib import Path
from . import __version__
from .agent import agent_identity, agent_diagnostics
from .contracts import REGISTRY, validate_registry
from .connectors import prepare
from .language import analyze
from .evaluator import execute, regression
from .memory import digest

def static(candidate,spec):
    try:
        registry,_,_=prepare(candidate.get('connectors',[]))
        return analyze(candidate['source'],spec,registry)
    except Exception: return dict(ok=False,issues=['invalid connector declaration'],graph=[])

def code_identity():
    return {p.name:digest(p.read_text()) for p in sorted(Path(__file__).parent.glob('*.py'))}

def run(candidate,spec,data,agent,memory,evidence_dir,max_repairs=2):
    if type(max_repairs) is not int or not 0<=max_repairs<=10: raise ValueError('repair bound 0..10')
    validate_registry(); start=time.monotonic(); frozen=code_identity()
    dependencies={d.metadata['Name']:d.version for d in importlib.metadata.distributions()} if spec.get('backend')=='scientific' else {}
    model_identity=agent_identity(agent)
    identity=digest(dict(agent=model_identity,code=frozen,dependencies=dependencies,schemas=REGISTRY,spec=spec,data=data,python=platform.python_version()))
    report=dict(run_id=uuid.uuid4().hex,architecture='P',agent=agent.kind,version=__version__,
                identity=identity,provenance=dict(agent=model_identity,code=frozen,dependencies=dependencies,spec=spec,fixture_hash=digest(data),
                python=platform.python_version()),events=[],candidates=[],success=False,
                metrics=dict(repairs=0,executions=0,memory_hits=0,memory_revalidated=0))
    def event(kind,**detail): report['events'].append(dict(stage=kind,**detail))
    def snapshot(c):
        report['candidates'].append(dict(hash=digest(c),candidate=copy.deepcopy(c)))
    def call_agent(c,context):
        # Boundary copy: even a buggy local test double cannot mutate trusted spec.
        return agent.repair(copy.deepcopy(c),copy.deepcopy(context))
    def finish():
        report['metrics']['elapsed_seconds']=time.monotonic()-start
        report['metrics']['api_usage']=dict(agent.usage)
        report['agent_diagnostics']=agent_diagnostics(agent)
        report['status']='validated' if report['success'] else 'failed_or_exhausted'
        folder=Path(evidence_dir); folder.mkdir(parents=True,exist_ok=True)
        (folder/(report['run_id']+'.json')).write_text(json.dumps(report,indent=2))
        return report
    first=static(candidate,spec); event('static',**first); snapshot(candidate)
    hints=[]
    for cached in memory.get(identity):
        report['metrics']['memory_hits']+=1
        valid=static(cached,spec)['ok'] and execute(cached,spec,data)['ok']
        event('memory_revalidation',ok=valid,candidate_hash=digest(cached))
        if valid:
            report['metrics']['memory_revalidated']+=1; hints.append(cached)
    context=dict(specification=spec,schemas=REGISTRY,static=first,validated_memory=hints)
    try:
        event('agent'); candidate=call_agent(candidate,context); snapshot(candidate)
        if not static(candidate,spec)['ok']:
            event('candidate_rejected',reason='static or safety contract'); return finish()
        result=execute(candidate,spec,data); event('execution',**result); report['metrics']['executions']+=1
        for attempt in range(max_repairs):
            if result['ok']: break
            report['metrics']['repairs']+=1
            event('agent_repair',attempt=attempt+1)
            candidate=call_agent(candidate,{**context,'feedback':result['feedback'],'public_trace':result.get('trace',[]),'attempt':attempt+1})
            snapshot(candidate)
            reg=regression(candidate,spec,data); event('regression',**reg)
            check=static(candidate,spec); event('static_recheck',**check)
            if not reg['ok'] or not check['ok']:
                result={'ok':False,'feedback':['regression or static recheck failed']}; continue
            result=execute(candidate,spec,data); event('execution',**result); report['metrics']['executions']+=1
        report['success']=result['ok']
        if code_identity()!=frozen:
            report['success']=False; event('integrity_failure')
        if report['success']:
            memory.put(identity,candidate,{'validated':True,'run_id':report['run_id'],
                       'candidate_hash':digest(candidate),'identity':identity})
        return finish()
    except Exception as e:
        event('failure',error_type=type(e).__name__)
        return finish()

