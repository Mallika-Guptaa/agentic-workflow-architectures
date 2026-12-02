"""B1–B5 ablations. External scoring never feeds back into B1–B3."""
import ast
import copy
import json
import time
import uuid
from pathlib import Path
from . import science
from .contracts import REGISTRY
from .connectors import prepare
from .engine import static, code_identity
from .agent import agent_identity, agent_diagnostics
from .evaluator import execute, regression, reference, equal
from .memory import digest

def raw_execute(candidate,spec,data):
    """Safety-only bounded interpretation: no schema/semantic tests or instrumentation."""
    try:
        source=candidate['source']
        if len(source)>16000: raise ValueError('source limit')
        tree=ast.parse(source); _,functions,_=prepare(candidate.get('connectors',[]))
        if spec.get('backend')=='scientific':
            from .scientific_backend import functions as scientific
            functions={**scientific(),**functions}
        env={'data':copy.deepcopy(data)}; budget=0
        def tick():
            nonlocal budget
            budget+=1
            if budget>2000: raise ValueError('operation budget')
        def expr(n):
            tick()
            if isinstance(n,ast.Name): return env[n.id]
            if isinstance(n,ast.Constant) and type(n.value) in (int,float,str,bool): return n.value
            if isinstance(n,ast.List): return [expr(x) for x in n.elts]
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and not n.args and all(k.arg for k in n.keywords):
                name=n.func.id
                if name not in REGISTRY and name not in functions: raise ValueError('unregistered call')
                f=functions.get(name) or getattr(science,name)
                return f(**{k.arg:expr(k.value) for k in n.keywords})
            raise ValueError('unsafe expression')
        def block(body,loop=False):
            for n in body:
                tick()
                if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name): env[n.targets[0].id]=expr(n.value)
                elif isinstance(n,ast.For) and not loop and not n.orelse:
                    r=n.iter
                    if not (isinstance(r,ast.Call) and isinstance(r.func,ast.Name) and r.func.id=='range' and len(r.args)==1 and not r.keywords and isinstance(r.args[0],ast.Constant) and type(r.args[0].value) is int and 1<=r.args[0].value<=32): raise ValueError('unsafe loop')
                    for _ in range(r.args[0].value):
                        if block(n.body,True): break
                elif isinstance(n,ast.If) and loop and not n.orelse and len(n.body)==1 and isinstance(n.body[0],ast.Break):
                    if expr(n.test): return True
                else: raise ValueError('unsafe statement')
            return False
        block(tree.body)
        return {'ok':True,'output':env['result'],'feedback':[]}
    except Exception as e: return {'ok':False,'feedback':['runtime failure: '+type(e).__name__]}

def run(label,candidate,spec,data,agent,evidence_dir,max_repairs=2):
    if label not in ['B1','B2','B3','B4','B5']: raise ValueError('unknown baseline')
    if type(max_repairs) is not int or not 0<=max_repairs<=10: raise ValueError('retry bound')
    start=time.monotonic(); events=[]; versions=[]; frozen=code_identity()
    context={'specification':spec,'schemas':REGISTRY}
    def event(stage,**kw): events.append(dict(stage=stage,**kw))
    def repair(stage):
        nonlocal candidate
        event(stage)
        candidate=agent.repair(copy.deepcopy(candidate),copy.deepcopy(context))
        versions.append({'hash':digest(candidate),'candidate':copy.deepcopy(candidate)})
    versions.append({'hash':digest(candidate),'candidate':copy.deepcopy(candidate)})
    result={'ok':False,'feedback':['not executed']}
    try:
        if label=='B5':
            check=static(candidate,spec);event('static',**check);context['static']=check
        if label!='B1': repair('agent')
        for attempt in range((max_repairs if label in ['B3','B4','B5'] else 0)+1):
            if attempt:
                context['feedback']=result['feedback'];repair('agent_repair')
                if label in ['B4','B5']:
                    reg=regression(candidate,spec,data);event('regression',**reg)
                    check=static(candidate,spec) if label=='B5' else {'ok':True}
                    if label=='B5': event('static_recheck',**check)
                    if not reg['ok'] or not check['ok']:
                        result={'ok':False,'feedback':['regression or static recheck failed']};continue
            if label=='B5' and not static(candidate,spec)['ok']:
                event('candidate_rejected');break
            result=(execute if label in ['B4','B5'] else raw_execute)(candidate,spec,data)
            event('execution',**result)
            if result['ok']: break
    except Exception as e: event('failure',error_type=type(e).__name__)
    # Scorer is outside every baseline; never supplies repair feedback to B1–B3.
    scored=result.get('ok',False) and equal(result.get('output'),reference(spec,data))
    report=dict(run_id=uuid.uuid4().hex,architecture=label,agent='none' if label=='B1' else agent.kind,
      success=bool(scored and frozen==code_identity()),execution_success=result['ok'],events=events,candidates=versions,
      provenance=dict(agent=None if label=='B1' else agent_identity(agent),code=frozen,spec=spec,fixture_hash=digest(data)),
      metrics=dict(elapsed_seconds=time.monotonic()-start,repairs=sum(e['stage']=='agent_repair' for e in events),api_usage={} if label=='B1' else dict(agent.usage)))
    report['agent_diagnostics']=None if label=='B1' else agent_diagnostics(agent)
    folder=Path(evidence_dir);folder.mkdir(parents=True,exist_ok=True)
    (folder/(report['run_id']+'.json')).write_text(json.dumps(report,indent=2));return report
