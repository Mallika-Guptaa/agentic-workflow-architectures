import argparse
import json
from pathlib import Path
from .agent import OpenAIAgent, ScriptedAgent
from .engine import run
from .faults import inject
from .memory import Memory

def main():
    p=argparse.ArgumentParser(description='Architecture P scientific workflow pilot')
    p.add_argument('--architecture',choices=['P','B1','B2','B3','B4','B5'],default='P')
    p.add_argument('--case',default='climate_cyclic',choices=[d+'_'+s for d in ['climate','power'] for s in ['linear','dag','cyclic']])
    p.add_argument('--backend',choices=['analytical','scientific'],default='analytical')
    p.add_argument('--agent',choices=['offline','openai','qwen'],default='qwen')
    p.add_argument('--model',help='Required for live API use; choose a model available to your account')
    p.add_argument('--agent-rounds',type=int,default=16,help='Qwen interaction rounds per invocation, 1..16')
    p.add_argument('--model-cache',default='.models',help='Cache directory for pinned Qwen weights')
    p.add_argument('--device',choices=['auto','cpu','cuda','mps'],default='auto')
    p.add_argument('--dtype',choices=['bfloat16','float16','float32'],default='bfloat16')
    p.add_argument('--max-new-tokens',type=int,default=4096)
    p.add_argument('--flaw',default='loop',choices=['none','type','shape','units','semantic','argument','branch','loop'])
    p.add_argument('--workflow',type=Path,help='Existing Python subset workflow; overrides built-in flaw')
    p.add_argument('--schemas',type=Path,help='Explicit function schemas JSON; must match the installed tested registry')
    p.add_argument('--spec',type=Path,help='Workflow spec JSON; must match the trusted schemas')
    p.add_argument('--repairs',type=int,default=2)
    p.add_argument('--state',type=Path,default=Path('.state'))
    a=p.parse_args()
    if a.schemas:
        from .contracts import REGISTRY
        if json.loads(a.schemas.read_text())!=json.loads(json.dumps(REGISTRY)):
            p.error('schema file differs from installed tested registry; register and test new functions first')
    root=Path(__file__).resolve().parent.parent
    spec=json.loads((a.spec or root/'examples'/f'{a.case}.json').read_text())
    spec['backend']=a.backend
    fixture=json.loads((root/'fixtures'/f"{spec['domain']}.json").read_text())
    good={'source':(root/'examples'/f'{a.case}.py').read_text(),'connectors':[]}
    initial={'source':a.workflow.read_text() if a.workflow else inject(good['source'],a.flaw,spec['domain'],spec['structure']),'connectors':[]}
    if a.architecture=='B1':
        agent=ScriptedAgent([])
    elif a.agent=='qwen':
        from .qwen_agent import QwenAgent, NoToolsQwenAgent
        if a.model and a.model!='Qwen/Qwen3.8-27B': p.error('Qwen backend uses the pinned Qwen/Qwen3.8-27B model only')
        agent=(NoToolsQwenAgent if a.architecture in ['B2','B3'] else QwenAgent)(
            max_rounds=a.agent_rounds,cache=a.model_cache,device=a.device,dtype=a.dtype,max_new_tokens=a.max_new_tokens)
        capacity=agent.generator.store.check()
        if not capacity['sufficient_disk']:
            p.error('Qwen requires %.1f GB free in the model cache; %.1f GB is available. Choose --model-cache on a larger disk.' % (capacity['required_free_bytes']/1e9,capacity['available_bytes']/1e9))
    elif a.agent=='openai':
        if not a.model: p.error('--model required for live API')
        from .agent import NoToolsOpenAIAgent
        agent=(NoToolsOpenAIAgent if a.architecture in ['B2','B3'] else OpenAIAgent)(a.model)
    else:
        # Let loop defect execute first, so the demo exercises execution-triggered regression.
        agent=ScriptedAgent([initial,good] if a.flaw=='loop' else [good])
    a.state.mkdir(parents=True,exist_ok=True); mem=Memory(a.state/'memory.sqlite') if a.architecture=='P' else None
    if a.architecture=='P':
        report=run(initial,spec,fixture['values'],agent,mem,a.state/'runs',a.repairs)
    else:
        from .baselines import run as baseline_run
        report=baseline_run(a.architecture,initial,spec,fixture['values'],agent,a.state/'runs',a.repairs)
        report['status']='validated' if report['success'] else 'failed_or_exhausted'
    if mem is not None: mem.close()
    print(json.dumps({k:report[k] for k in ['run_id','agent','status','metrics']},indent=2))
    raise SystemExit(0 if report['success'] else 1)
if __name__=='__main__': main()
