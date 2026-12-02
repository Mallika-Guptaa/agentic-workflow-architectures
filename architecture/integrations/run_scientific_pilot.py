"""Real-library verification and small observed-data trials; offline repair test double."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from pilot.agent import ScriptedAgent
from pilot.engine import run
from pilot.memory import Memory

def main():
    folder=ROOT/'evidence'/'scientific';folder.mkdir(parents=True,exist_ok=True)
    mem=Memory(folder/'memory.sqlite'); results=[]
    for domain in ['climate','power']:
        for structure in ['linear','dag','cyclic']:
            name=f'{domain}_{structure}'
            spec=json.loads((ROOT/'examples'/f'{name}.json').read_text());spec['backend']='scientific'
            c={'source':(ROOT/'examples'/f'{name}.py').read_text(),'connectors':[]}
            data=json.loads((ROOT/'fixtures'/f'{domain}.json').read_text())['values']
            r=run(c,spec,data,ScriptedAgent([]),mem,folder/'runs')
            results.append(dict(case=name,fixture='synthetic',success=r['success'],run_id=r['run_id']))
    for domain in ['climate','power']:
        name=domain+'_cyclic'
        spec=json.loads((ROOT/'examples'/f'{name}.json').read_text());spec['backend']='scientific'
        good={'source':(ROOT/'examples'/f'{name}.py').read_text(),'connectors':[]}
        bad={**good,'source':good['source'].replace('range(8)','range(1)')}
        data=json.loads((ROOT/'fixtures'/f'{domain}.json').read_text())['values']
        r=run(bad,spec,data,ScriptedAgent([bad,good]),mem,folder/'runs')
        results.append(dict(case=name,fixture='synthetic_loop_repair',success=r['success'],run_id=r['run_id']))
    for source in ['ghcn','nasa']:
        fixture=json.loads((ROOT/'fixtures'/f'{source}_2019.json').read_text())
        rows=[r for r in fixture['rows'] if r.get('element','TMAX')=='TMAX'][:3]
        values=[r['value'] for r in rows]
        spec=json.loads((ROOT/'examples'/'climate_linear.json').read_text());spec.update(backend='scientific',data_provenance=fixture['provenance'],selected_rows=rows)
        c={'source':(ROOT/'examples'/'climate_linear.py').read_text(),'connectors':[]}
        r=run(c,spec,values,ScriptedAgent([]),mem,folder/'runs')
        results.append(dict(case='climate_linear',fixture=source+'_2019_first3',success=r['success'],run_id=r['run_id']))
    # OPSD demand is an aggregate national series; using it as two abstract loads is a stress benchmark,
    # NOT an electrical model of Germany. Preserve absolute MW and convert to input kW.
    fixture=json.loads((ROOT/'fixtures'/'opsd_2019.json').read_text())
    # Large national loads violate the small-angle DC pilot assumptions. Normalize explicitly.
    rows=fixture['rows'][:2]; values=[r['value']/100 for r in rows]
    spec=json.loads((ROOT/'examples'/'power_linear.json').read_text());spec.update(backend='scientific',
        data_provenance=fixture['provenance'],selected_rows=rows,
        transform='source MW divided by 100000 then multiplied by 1000 to kW; abstract 3-bus benchmark only')
    c={'source':(ROOT/'examples'/'power_linear.py').read_text(),'connectors':[]}
    r=run(c,spec,values,ScriptedAgent([]),mem,folder/'runs')
    results.append(dict(case='power_linear',fixture='opsd_2019_first2_scaled_benchmark',success=r['success'],run_id=r['run_id']))
    mem.close();(folder/'summary.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
    if not all(x['success'] for x in results): raise SystemExit(1)
if __name__=='__main__': main()
