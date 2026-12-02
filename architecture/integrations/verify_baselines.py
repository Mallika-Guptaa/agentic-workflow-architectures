"""Offline conformance matrix, NOT a model-performance comparison."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from pilot.baselines import run
from pilot.agent import ScriptedAgent
from pilot.faults import inject
folder=ROOT/'evidence'/'baselines';results=[]
for domain in ['power','climate']:
 for shape in ['linear','dag','cyclic']:
  name=domain+'_'+shape
  spec=json.loads((ROOT/'examples'/f'{name}.json').read_text())
  data=json.loads((ROOT/'fixtures'/f'{domain}.json').read_text())['values']
  good={'source':(ROOT/'examples'/f'{name}.py').read_text(),'connectors':[]}
  faults=['none','type','shape','units','argument']+(['semantic','branch'] if shape=='dag' else [])+(['loop'] if shape=='cyclic' else [])
  for flaw in faults:
   bad={**good,'source':inject(good['source'],flaw,domain,shape)}
   for label in ['B1','B2','B3','B4','B5']:
    # Identity-first test double exercises feedback; then a prewritten correct edit.
    r=run(label,bad,spec,data,ScriptedAgent([bad,good]),folder/'runs')
    results.append(dict(architecture=label,case=name,flaw=flaw,success=r['success'],run_id=r['run_id']))
(folder/'summary.json').write_text(json.dumps({'kind':'offline_conformance_not_llm_performance','runs':results},indent=2))
print('Completed',len(results),'bounded baseline runs')
