"""Generate an explicitly scripted example for all six lines. No model calls."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from pilot.baselines import run as baseline
from pilot.engine import run as proposed
from pilot.agent import ScriptedAgent
from pilot.memory import Memory
from pilot.faults import inject
from export_scores import export

def main():
    folder=ROOT/'evidence'/'plot-demo';folder.mkdir(parents=True,exist_ok=True);entries=[]
    for domain in ('climate','power'):
        for shape in ('linear','dag','cyclic'):
            name=domain+'_'+shape;spec=json.loads((ROOT/'examples'/f'{name}.json').read_text())
            data=json.loads((ROOT/'fixtures'/f'{domain}.json').read_text())['values']
            good=dict(source=(ROOT/'examples'/f'{name}.py').read_text(),connectors=[])
            bad={**good,'source':inject(good['source'],'units',domain,shape)}
            for label in ('B1','B2','B3','B4','B5','P'):
                agent=ScriptedAgent([bad,good])
                if label=='P':
                    memory=Memory(':memory:')
                    r=proposed(bad,spec,data,agent,memory,folder/'runs');memory.close()
                else: r=baseline(label,bad,spec,data,agent,folder/'runs')
                entries.append(dict(report='runs/'+r['run_id']+'.json',case_id=name+'__units',repeat=0))
    manifest=folder/'manifest.json'
    manifest.write_text(json.dumps(dict(cohort='offline-plot-demo-v1',run_kind='offline_scripted',runs=entries),indent=2))
    export(manifest,folder/'scores.csv')
    print('Generated 36 scripted runs and',folder/'scores.csv')
if __name__=='__main__': main()
