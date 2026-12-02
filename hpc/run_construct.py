"""Workflow-construction experiment driver (power domain, real PyPSA/PYPOWER bundles).

Smoke: L1-B x case30 x {clean, unit_kw} x {B1..B5, P}  = 12 runs.
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'architecture'))
from construct import arch, executor  # noqa: E402
from construct.agents import ConstructAgent, NoToolsConstructAgent  # noqa: E402
from construct.variants import Task  # noqa: E402

SMOKE = [('L1-B', 'case30', 'clean'), ('L1-B', 'case30', 'unit_kw')]
FIELDS = ['run_id', 'task', 'workflow', 'structure', 'network', 'variant', 'architecture', 'repeat', 'executed',
          'validated', 'errors', 'checks', 'repairs', 'agent_failure', 'elapsed_seconds', 'requests',
          'input_tokens', 'output_tokens', 'tool_calls', 'cohort', 'run_kind']


def save(path, value):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n')
    tmp.replace(path)


def parse_tasks(values):
    return [tuple(v.split(':')) for v in values]


def continuation_plan(folders, architectures, old_repairs):
    """Runs from earlier result folders whose repair budget ran out, with the state needed to continue them."""
    out = []
    for folder in folders:
        manifest = json.loads((folder / 'manifest.json').read_text())
        for entry in manifest['runs']:
            if entry['architecture'] not in architectures:
                continue
            report = json.loads((folder / entry['report']).read_text())
            state = arch.resume_state(report, old_repairs)
            if state is not None:
                out.append(dict(task=entry['task'], architecture=entry['architecture'], repeat=entry['repeat'],
                                run_id=report['run_id'], source_folder=str(folder), state=state))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tasks', nargs='*', help='WORKFLOW:NETWORK:VARIANT, default = smoke set')
    p.add_argument('--architectures', nargs='*', default=list(arch.LABELS))
    p.add_argument('--repeats', type=int, default=1)
    p.add_argument('--agent-rounds', type=int, default=8)
    p.add_argument('--repairs', type=int, default=2)
    p.add_argument('--max-input-tokens', type=int, default=32768)
    p.add_argument('--cache', default=os.environ.get('HPC_MODEL_CACHE', str(ROOT / 'runtime/models')))
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--cohort', default='construct-power-v1')
    p.add_argument('--continue-from', nargs='*', type=Path, default=None,
                   help='result folders: continue their budget-exhausted runs up to --repairs (old budget = --old-repairs)')
    p.add_argument('--old-repairs', type=int, default=2)
    a = p.parse_args(argv)
    if not os.environ.get('SLURM_JOB_ID'):
        p.error('live inference must run inside a Slurm GPU job (hpc/submit_construct.sh)')
    if a.output.exists():
        p.error('output exists')
    a.output.mkdir(parents=True)
    resumes = {}
    if a.continue_from is not None:
        plan_c = continuation_plan(a.continue_from, a.architectures, a.old_repairs)
        tasks = sorted({tuple(r['task'].split('__')) for r in plan_c})
        resumes = {(r['task'], r['architecture'], r['repeat']): r for r in plan_c}
    else:
        tasks = parse_tasks(a.tasks) if a.tasks else SMOKE
    sys.path.insert(0, str(ROOT / 'architecture'))
    from pilot.qwen_model import LocalGenerator
    generator = LocalGenerator(cache=a.cache, device='auto', dtype='bfloat16', max_new_tokens=4096,
                               max_input_tokens=a.max_input_tokens)
    if a.continue_from is not None:
        plan = [(tuple(r['task'].split('__')), r['architecture'], r['repeat']) for r in plan_c]
    else:
        plan = [(t, label, r) for r in range(a.repeats) for t in tasks for label in a.architectures]
    manifest = dict(cohort=a.cohort, run_kind='live_llm', task_kind='construction', domain='power',
                    settings=dict(agent_rounds=a.agent_rounds, repairs=a.repairs, tool_call_limit=100,
                                  max_new_tokens=4096, max_input_tokens=a.max_input_tokens, decoding='greedy',
                                  memory='cold: new empty store per P trial', repeats=a.repeats),
                    model=generator.identity, tasks=[':'.join(t) for t in tasks], runs=[], complete=False,
                    expected_runs=len(plan),
                    continuation=None if a.continue_from is None else dict(
                        sources=[str(x) for x in a.continue_from], old_repairs=a.old_repairs, new_repairs=a.repairs,
                        resumed=[dict(from_run=r['run_id'], task=r['task'], architecture=r['architecture'],
                                      repeat=r['repeat']) for r in plan_c]))
    save(a.output / 'manifest.json', manifest)
    rows, started = [], time.monotonic()
    # Precompute private references once (CPU) so infrastructure faults surface before inference.
    for t in tasks:
        task = Task(*t)
        executor.reference_observables(task, task.canonical)
        for m, c in task.regression_inputs():
            executor.reference_observables(task, c)
    print('references ready in %.0fs' % (time.monotonic() - started), flush=True)
    for i, (t, label, repeat) in enumerate(plan):
        task = Task(*t)
        save(a.output / 'progress.json', dict(state='running', task=task.id, architecture=label, repeat=repeat,
                                               completed=i, total=len(plan)))
        agent = None
        if label != 'B1':
            cls = NoToolsConstructAgent if label in ('B2', 'B3') else ConstructAgent
            agent = cls(generator, task.bundle.public_files(), max_rounds=a.agent_rounds)
            agent.trace_path = a.output / 'agent-traces' / ('%s-%s-%d.jsonl' % (task.id, label, repeat))
        resume = resumes.get((task.id, label, repeat))
        if resume is not None and agent is not None:
            agent.usage['tool_calls'] = resume['state']['tool_calls']   # the per-run tool-call limit spans all attempts
        memory = None
        if label == 'P':
            (a.output / 'memory').mkdir(exist_ok=True)
            memory = arch.SourceMemory(a.output / 'memory' / ('%s-%d.sqlite' % (task.id, repeat)))
        try:
            report = arch.run(label, task, agent, a.output / 'runs', a.repairs, memory,
                              arch.sha(json.dumps([task.public_context(), generator.identity], sort_keys=True)),
                              resume=resume['state'] if resume else None)
        finally:
            if memory is not None:
                memory.close()
        usage = report['metrics']['usage'] or {}
        row = dict(run_id=report['run_id'], task=task.id, workflow=task.bundle.id, structure=task.bundle.structure,
                   network=task.network, variant=task.variant, architecture=label, repeat=repeat,
                   executed=int(report['execution_success']), validated=int(report['success']),
                   errors=report['evaluation']['errors'], checks=len(report['evaluation']['checks']),
                   repairs=report['metrics']['repairs'], agent_failure=report.get('agent_failure_reason') or '',
                   elapsed_seconds=report['metrics']['elapsed_seconds'], requests=usage.get('requests', 0),
                   input_tokens=usage.get('input_tokens', 0), output_tokens=usage.get('output_tokens', 0),
                   tool_calls=usage.get('tool_calls', 0), cohort=a.cohort, run_kind='live_llm')
        rows.append(row)
        manifest['runs'].append(dict(report='runs/%s.json' % report['run_id'], task=task.id, architecture=label,
                                     repeat=repeat))
        save(a.output / 'manifest.json', manifest)
        with (a.output / 'scores.csv').open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        print(json.dumps({k: row[k] for k in ('task', 'architecture', 'executed', 'validated', 'errors', 'repairs',
                                              'agent_failure', 'elapsed_seconds', 'requests')}), flush=True)
    manifest['complete'] = True
    manifest['elapsed_seconds'] = round(time.monotonic() - started, 1)
    save(a.output / 'manifest.json', manifest)
    save(a.output / 'progress.json', dict(state='completed', runs=len(rows)))
    print('Completed %d runs in %.0fs; results: %s' % (len(rows), time.monotonic() - started, a.output), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
