"""External post-run scoring of final artifacts; never feeds results back to agents."""
import argparse
import csv
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from pilot.baselines import raw_execute
from pilot.evaluator import reference,equal
from pilot.memory import digest
from plot_errors import FIELDS,validate

def export(manifest_path,output):
    manifest=json.loads(manifest_path.read_text());rows=[]
    if manifest['run_kind'] not in ('offline_scripted','live_llm'): raise ValueError('run_kind')
    for entry in manifest['runs']:
        path=(manifest_path.parent/entry['report']).resolve();report=json.loads(path.read_text())
        spec=report['provenance']['spec'];domain=spec['domain'];kind=report['agent']
        if report['architecture']!='B1':
            if manifest['run_kind']=='live_llm' and kind in ('scripted-test-double','none'): raise ValueError('scripted report labeled live')
            if manifest['run_kind']=='offline_scripted' and kind!='scripted-test-double': raise ValueError('live report labeled offline')
        # Fixed three-input output suite for every architecture. Count each failed input once,
        # including execution failure, rather than counting cascading internal error messages.
        inputs=([[10,20,30],[0,10,20],[-5,5,15]] if domain=='climate' else [[1000,2000],[500,1000],[2000,3000]])
        candidate=report['candidates'][-1]['candidate']
        if digest(candidate)!=report['candidates'][-1]['hash']: raise ValueError('candidate hash mismatch')
        errors=0
        for data in inputs:
            result=raw_execute(candidate,spec,data)
            errors+=int(not result['ok'] or not equal(result.get('output'),reference(spec,data)))
        rows.append(dict(run_id=report['run_id'],architecture=report['architecture'],difficulty=spec['structure'],
            case_id=entry['case_id'],repeat=entry['repeat'],cohort=manifest['cohort'],run_kind=manifest['run_kind'],errors=errors,checks=len(inputs)))
    validate(rows)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    print('Scored',len(export(a.manifest,a.output)),'runs')
