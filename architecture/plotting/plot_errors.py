"""Plot paired, uniformly scored workflow trials. No inference from internal error logs."""
import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path
ARCHITECTURES=('B1','B2','B3','B4','B5','P')
DIFFICULTIES=('linear','dag','cyclic')
FIELDS=('run_id','architecture','difficulty','case_id','repeat','cohort','run_kind','errors','checks')

def validate(rows):
    if not rows: raise ValueError('no rows')
    seen=set(); pairs=defaultdict(set)
    for r in rows:
        if any(k not in r for k in FIELDS): raise ValueError('missing required columns')
        if r['architecture'] not in ARCHITECTURES or r['difficulty'] not in DIFFICULTIES: raise ValueError('unknown architecture or difficulty')
        if r['run_kind'] not in ('offline_scripted','live_llm'): raise ValueError('invalid run_kind')
        for k in ('errors','checks','repeat'):
            r[k]=int(r[k])
        if not 0<=r['errors']<=r['checks'] or r['checks']<1 or r['repeat']<0: raise ValueError('invalid counts')
        if not r['run_id'] or not r['case_id'] or not r['cohort']: raise ValueError('empty identifiers')
        key=(r['architecture'],r['difficulty'],r['case_id'],r['repeat'])
        if key in seen: raise ValueError('duplicate case/repeat')
        seen.add(key);pairs[(r['architecture'],r['difficulty'])].add((r['case_id'],r['repeat']))
    for field in ('cohort','run_kind','checks'):
        if len({r[field] for r in rows})!=1: raise ValueError('mixed '+field+'; plot separately')
    for difficulty in DIFFICULTIES:
        expected=pairs[('B1',difficulty)]
        if not expected or any(pairs[(a,difficulty)]!=expected for a in ARCHITECTURES):
            raise ValueError('missing/unpaired architectures at '+difficulty)
    return rows

def summarize(rows,bootstrap=2000):
    validate(rows);groups=defaultdict(lambda:defaultdict(list))
    for r in rows: groups[(r['architecture'],r['difficulty'])][r['case_id']].append(r['errors'])
    rng=random.Random(1729);result=[]
    for a in ARCHITECTURES:
        for d in DIFFICULTIES:
            cases=groups[(a,d)];means=[sum(v)/len(v) for _,v in sorted(cases.items())]
            mean=sum(means)/len(means);low=high=None
            if len(means)>=2:
                samples=sorted(sum(rng.choices(means,k=len(means)))/len(means) for _ in range(bootstrap))
                low=samples[int(.025*(bootstrap-1))];high=samples[int(.975*(bootstrap-1))]
            result.append(dict(architecture=a,difficulty=d,mean_errors=mean,ci_low=low,ci_high=high,
                workflows=len(means),runs=sum(len(v) for v in cases.values()),checks=rows[0]['checks']))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True,help='Uniform external-score CSV')
    parser.add_argument('--output',type=Path,default=Path('plots'))
    args=parser.parse_args()
    with args.input.open(newline='') as f: rows=list(csv.DictReader(f))
    summary=summarize(rows)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    args.output.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(9,5.8))
    colors=['#0072B2','#E69F00','#009E73','#CC79A7','#D55E00','#222222']
    markers=['o','s','^','D','v','X']
    for a,color,marker in zip(ARCHITECTURES,colors,markers):
        points=[r for r in summary if r['architecture']==a]
        y=[r['mean_errors'] for r in points]
        # No confidence interval is fabricated for a single independent workflow.
        ax.plot(range(3),y,label=a,color=color,marker=marker,linewidth=2,markersize=7,
                linestyle='--' if a in ('B2','B4') else '-')
        if all(r['ci_low'] is not None for r in points):
            ax.fill_between(range(3),[r['ci_low'] for r in points],[r['ci_high'] for r in points],color=color,alpha=.08)
    ax.set_xticks(range(3),['Level 1\nLinear','Level 2\nDAG','Level 3\nCyclic'])
    ax.set_xlabel('Workflow difficulty (structural complexity)')
    ax.set_ylabel('Average errors per workflow\n(failed independent output checks)')
    ax.set_ylim(-.05,rows[0]['checks']+.15);ax.grid(axis='y',alpha=.2);ax.legend(ncol=3,title='Architecture')
    offline=rows[0]['run_kind']=='offline_scripted'
    ax.set_title('OFFLINE SCRIPTED DEMO — not LLM performance' if offline else 'Workflow errors by architecture')
    fig.text(.5,.015,'Equal workflow weighting; shaded bands: 95% workflow-bootstrap intervals. Coincident lines may overlap.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.04,1,1))
    for extension in ('png','svg','pdf'): fig.savefig(args.output/f'errors_by_difficulty.{extension}',dpi=220)
    plt.close(fig)
    with (args.output/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    (args.output/'plot_metadata.json').write_text(json.dumps(dict(cohort=rows[0]['cohort'],run_kind=rows[0]['run_kind'],
        input=str(args.input),rows=len(rows),metric='number of failed independent output checks on the final candidate',
        weighting='average repeats within workflow, then average workflows',bootstrap_seed=1729,bootstrap_replicates=2000,
        note='Structural categories are not empirically calibrated difficulty. Intervals assume independent workflow units.'),indent=2))
    print('Saved PNG, SVG, PDF, summary.csv and plot_metadata.json to',args.output)
if __name__=='__main__': main()
