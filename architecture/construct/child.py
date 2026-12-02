"""Runs ONE candidate in a fresh science-venv process. Invoked by executor.py only.

    python child.py BUNDLE_DIR CANDIDATE.py INPUTS.json OUT.json [OBSERVER.py]

Records top-level calls to every catalog function (white-box trace), then optionally applies
the private observer to the returned outputs. Prints nothing the agent relies on; writes OUT.json.
"""
import importlib
import importlib.util
import json
import math
import sys
import time
import traceback
import warnings

warnings.filterwarnings('ignore')
import logging
logging.disable(logging.CRITICAL)

bundle_dir, candidate_path, inputs_path, out_path = sys.argv[1:5]
observer_path = sys.argv[5] if len(sys.argv) > 5 else None
sys.path.insert(0, bundle_dir)
result = dict(ok=False, error=None, trace=[], observables=None, output_keys=None, seconds=None)
started = time.monotonic()


def summarize(value):
    try:
        import numpy as np
        import pandas as pd
    except ImportError:
        np = pd = None
    kind = type(value).__name__
    s = dict(type=kind)
    if kind == 'Network':
        s['object_id'] = id(value)
        s['buses'] = len(value.buses)
        s['loads'] = len(value.loads)
        s['snapshots'] = len(value.snapshots)
    elif np is not None and isinstance(value, np.ndarray):
        s['shape'] = list(value.shape)
        if value.dtype.kind in 'fc' and value.size:
            s['finite'] = bool(np.isfinite(value).all())
    elif isinstance(value, (list, tuple)):
        s['length'] = len(value)
    elif isinstance(value, dict):
        s['keys'] = sorted(map(str, value))[:20]
    elif isinstance(value, (int, float)):
        s['value'] = value if math.isfinite(value) else str(value)
    elif isinstance(value, str):
        s['value'] = value[:80]
    return s


depth = [0]


def instrument(catalog):
    for record in catalog['functions']:
        module = importlib.import_module(record['module'])
        parts = record['attribute'].split('.')
        owner = module
        for p in parts[:-1]:
            owner = getattr(owner, p)
        original = getattr(owner, parts[-1])

        def wrapper(*args, __original=original, __id=record['id'], **kwargs):
            caller = sys._getframe(1).f_code.co_filename
            entry = dict(function=__id, top_level=depth[0] == 0 and caller == candidate_path,
                         args=[summarize(a) for a in args],
                         kwargs={k: summarize(v) for k, v in kwargs.items()})
            depth[0] += 1
            try:
                value = __original(*args, **kwargs)
                entry['ok'] = True
                entry['returned'] = summarize(value)
                return value
            except Exception as exc:
                entry['ok'] = False
                entry['error'] = type(exc).__name__
                raise
            finally:
                depth[0] -= 1
                if entry['top_level']:
                    entry['post'] = post_state(__id, args, kwargs)
                    result['trace'].append(entry)
        setattr(owner, parts[-1], wrapper)


def post_state(fid, args, kwargs):
    """Public scientific post-conditions from the contracts' "after" clauses."""
    try:
        import numpy as np
        net = args[0] if args else kwargs.get('n') or kwargs.get('self')
        if fid == 'pypsa.lpf' and type(net).__name__ == 'Network':
            ang = net.buses_t.v_ang.to_numpy()
            flows = [getattr(net, c + '_t').p0.to_numpy() for c in ('lines', 'transformers')
                     if len(getattr(net, c))]
            finite = bool(np.isfinite(ang).all() and all(np.isfinite(f).all() for f in flows) and ang.size)
            balance = float(abs(net.buses_t.p.sum(axis=1)).max()) if len(net.buses_t.p) else None
            return dict(finite_results=finite, nodal_imbalance=balance)
        if fid == 'pypsa.add' and type(net).__name__ == 'Network':
            return dict(loads=len(net.loads))
    except Exception as exc:
        return dict(post_error=type(exc).__name__)
    return {}


try:
    import functions  # noqa: inserts the pinned upstream source trees first on sys.path
    instrument(functions.CATALOG)
    with open(inputs_path) as f:
        inputs = json.load(f)
    spec = importlib.util.spec_from_file_location('candidate_workflow', candidate_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    outputs = module.workflow(inputs)
    if not isinstance(outputs, dict):
        raise TypeError('workflow(inputs) must return a dict of named outputs, got ' + type(outputs).__name__)
    result['output_keys'] = sorted(map(str, outputs))
    result['ok'] = True
    if observer_path:
        ospec = importlib.util.spec_from_file_location('private_observer', observer_path)
        observer = importlib.util.module_from_spec(ospec)
        ospec.loader.exec_module(observer)
        try:
            result['observables'] = observer.observe(outputs, inputs)
        except Exception as exc:
            result['observables'] = dict(observer_error=type(exc).__name__ + ': ' + str(exc)[:200])
except BaseException as exc:  # includes SystemExit from candidate code
    tb = traceback.format_exception(type(exc), exc, exc.__traceback__)
    # Public runtime feedback: the normal Python traceback (candidate and public library frames);
    # harness frames are dropped and paths shortened. Library source is public repository code.
    keep = [line for line in tb if 'child.py' not in line]
    text = ''.join(keep).replace(candidate_path, 'workflow.py')
    for marker in ('/upstream/', '/site-packages/'):
        text = '\n'.join(('  File ".../' + l.split(marker, 1)[1]) if marker in l and l.strip().startswith('File') else l
                         for l in text.split('\n'))
    result['error'] = dict(type=type(exc).__name__, message=str(exc)[:600], traceback=text[-2500:])
result['seconds'] = time.monotonic() - started
with open(out_path, 'w') as f:
    json.dump(result, f, default=str)
