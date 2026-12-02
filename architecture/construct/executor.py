"""Execute candidates in a fresh science-venv process; Tests 2 (white-box), 3 (black-box), 4 (regression)."""
import json
import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from . import references
from .static import safety

ROOT = Path(__file__).resolve().parents[2]
SCIENCE_PYTHON = Path(os.environ.get('SCIENCE_PYTHON', ROOT / 'runtime' / 'science-venv' / 'bin' / 'python'))
CHILD = Path(__file__).resolve().parent / 'child.py'
TIMEOUT = int(os.environ.get('CONSTRUCT_EXEC_TIMEOUT', '600'))
WORK = Path(os.environ.get('CONSTRUCT_WORK', ROOT / 'runtime' / 'tmp' / 'construct'))


def run_source(task, source, manifest, observe=True):
    """Low-level: run `source` on `manifest`; return the child's JSON result."""
    WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    candidate = folder / 'workflow.py'
    candidate.write_text(source)
    inputs = folder / 'inputs.json'
    inputs.write_text(json.dumps(manifest))
    out = folder / 'result.json'
    cmd = [str(SCIENCE_PYTHON), '-I', str(CHILD), str(task.bundle.root), str(candidate), str(inputs), str(out)]
    if observe:
        cmd.append(str(references.load(task.bundle.id)['observer']))
    env = dict(PATH=os.environ.get('PATH', '/usr/bin:/bin'), HOME=str(folder), TMPDIR=str(folder),
               OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4', MKL_NUM_THREADS='4', PYTHONNOUSERSITE='1',
               MPLBACKEND='Agg', MPLCONFIGDIR=str(folder))
    try:
        proc = subprocess.run(cmd, cwd=folder, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        if out.is_file():
            result = json.loads(out.read_text())
        else:
            result = dict(ok=False, trace=[], observables=None,
                          error=dict(type='ProcessFailure', message='process exited %s' % proc.returncode,
                                     traceback=proc.stderr[-1500:]))
    except subprocess.TimeoutExpired:
        result = dict(ok=False, trace=[], observables=None,
                      error=dict(type='Timeout', message='execution exceeded %d s' % TIMEOUT, traceback=''))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return result


_REFERENCE_CACHE = {}


def reference_observables(task, canonical):
    key = (task.bundle.id, json.dumps(canonical, sort_keys=True))
    if key not in _REFERENCE_CACHE:
        ref = references.load(task.bundle.id)
        source = ref['reference'].read_text().replace("os.environ.get('CONSTRUCT_REFERENCES', '')",
                                                      repr(str(ref['reference'].parent)))
        res = run_source(task, source, canonical)
        if not res['ok'] or not res.get('observables') or 'observer_error' in res['observables']:
            raise RuntimeError('private reference failed for %s: %s' % (task.id, res.get('error') or res.get('observables')))
        _REFERENCE_CACHE[key] = res['observables']
    return _REFERENCE_CACHE[key]


def whitebox(task, res):
    """Test 2: calls, order, data flow and public post-conditions from the recorded trace."""
    issues = []
    top = [t for t in res.get('trace', []) if t.get('top_level')]
    called = [t['function'] for t in top]
    for node_id, record in task.bundle.nodes.items():
        if record['id'] not in called:
            issues.append('white-box: required function %s (node "%s") was not called' % (record['id'], node_id))
    first = {c: called.index(c) for c in set(called)}
    for c in task.bundle.workflow['connections']:
        if c.get('when') and 'initial' not in c['when']:
            continue  # feedback edges are checked by the loop itself
        sources = c['from'] if isinstance(c['from'], list) else [c['from']]
        dst = c['to'].split('.')[0]
        for src in sources:
            s_node = src.split('.')[0]
            if s_node in task.bundle.nodes and dst in task.bundle.nodes:
                a, b = task.bundle.nodes[s_node]['id'], task.bundle.nodes[dst]['id']
                if a in first and b in first and first[a] > first[b]:
                    issues.append('white-box: %s was first called before its dependency %s' % (b, a))
    for t in top:
        if not t.get('ok'):
            issues.append('white-box: %s raised %s' % (t['function'], t.get('error')))
        post = t.get('post') or {}
        if (t.get('returned') or {}).get('finite') is False:
            issues.append('white-box: %s returned non-finite values' % t['function'])
        if post.get('finite_results') is False:
            issues.append('white-box: %s produced non-finite results' % t['function'])
        if post.get('nodal_imbalance') is not None and post['nodal_imbalance'] > 1e-6:
            issues.append('white-box: %s nodal balance violated' % t['function'])
    # Same-object data flow along "x.self -> y.self/n" edges (network passed on, not reloaded).
    ids = {}
    for t in top:
        if t['args'] and t['args'][0].get('type') == 'Network':
            ids.setdefault(t['function'], t['args'][0].get('object_id'))
    net_ids = {v for v in ids.values() if v is not None}
    if task.bundle.id == 'L1-B' and len(net_ids) > 1:
        issues.append('white-box: the network object is not passed along the specified connections')
    return issues


def evaluate(task, source, manifest=None, canonical=None):
    """Private Test 3 on one input: returns dict(executed, checks{name: bool}, errors, runtime, trace)."""
    manifest = task.manifest if manifest is None else manifest
    canonical = task.canonical if canonical is None else canonical
    ref_mod = references.load(task.bundle.id)['module']
    issues = safety(source)
    if issues:
        return dict(executed=False, safety=issues, checks={c: False for c in ref_mod.CHECKS},
                    errors=len(ref_mod.CHECKS), runtime=None, whitebox=[], trace=[])
    res = run_source(task, source, manifest)
    ref = reference_observables(task, canonical)
    checks = ref_mod.checks(res.get('observables'), ref, canonical) if res['ok'] else {c: False for c in ref_mod.CHECKS}
    return dict(executed=bool(res['ok']), checks=checks, errors=sum(not v for v in checks.values()),
                runtime=res.get('error'), whitebox=whitebox(task, res) if res['ok'] else [],
                trace=res.get('trace', []), seconds=res.get('seconds'))


def regression(task, source):
    """Test 4 on private alternate inputs. Agent sees only pass/fail and the case count."""
    results = [evaluate(task, source, m, c) for m, c in task.regression_inputs()]
    ok = all(r['executed'] and r['errors'] == 0 for r in results)
    return dict(ok=ok, cases=len(results), passed=sum(r['executed'] and r['errors'] == 0 for r in results))


def raw_execute(task, source):
    """B1-B3: safety-limited execution only; no instrumentation or oracle feedback."""
    issues = safety(source)
    if issues:
        return dict(ok=False, feedback=['rejected by execution safety policy: ' + '; '.join(issues)])
    res = run_source(task, source, task.manifest, observe=False)
    if res['ok']:
        return dict(ok=True, feedback=[])
    err = res['error'] or {}
    return dict(ok=False, feedback=['runtime error %s: %s' % (err.get('type'), err.get('message')),
                                    err.get('traceback', '')])


def checked_execute(task, source):
    """B4/B5/P: execution + Test 2 + Test 3 with permitted (value-free) feedback."""
    issues = safety(source)
    if issues:
        return dict(ok=False, feedback=['rejected by execution safety policy: ' + '; '.join(issues)], evaluation=None)
    ev = evaluate(task, source)
    feedback = []
    if not ev['executed']:
        err = ev['runtime'] or {}
        feedback += ['runtime error %s: %s' % (err.get('type'), err.get('message')), err.get('traceback', '')]
    else:
        feedback += ev['whitebox']
        failed = [k for k, v in ev['checks'].items() if not v]
        if failed:
            feedback.append('black-box: %d of %d independent output checks failed: %s (reference values are private)'
                            % (len(failed), len(ev['checks']), ', '.join(failed)))
    return dict(ok=ev['executed'] and not ev['whitebox'] and ev['errors'] == 0, feedback=feedback, evaluation=ev)
