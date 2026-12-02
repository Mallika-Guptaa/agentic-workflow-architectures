"""CPU check: every task's private reference passes its own checks on main and regression inputs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'architecture'))
from construct import executor, references  # noqa: E402
from construct.variants import Task, networks_for, BUNDLE_VARIANTS, VARIANTS  # noqa: E402

BUNDLES = ['L1-A', 'L1-B', 'L1-C', 'L2-A', 'L2-B', 'L2-C', 'L3-A', 'L3-B', 'L3-C']


def all_tasks():
    return [(w, n, v) for w in BUNDLES for n in networks_for(w) for v in BUNDLE_VARIANTS.get(w, VARIANTS)]


if __name__ == '__main__':
    bad = 0
    for w, n, v in all_tasks():
        t = Task(w, n, v)
        mod = references.load(w)['module']
        for label, (m, c) in [('main', (t.manifest, t.canonical))] + [('reg%d' % i, x) for i, x in enumerate(t.regression_inputs())]:
            obs = executor.reference_observables(t, c)
            res = mod.checks(obs, obs, c)
            ok = all(res.values())
            bad += not ok
            print('%-22s %-5s %s %s' % (t.id, label, 'OK ' if ok else 'BAD', '' if ok else res), flush=True)
    print('tasks:', len(all_tasks()), 'failures:', bad)
    raise SystemExit(1 if bad else 0)
