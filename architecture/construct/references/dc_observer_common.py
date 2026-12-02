"""Shared private observer for PYPOWER DC workflows (L2-A, L3-A)."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dc_independent as D  # noqa: E402


def angles_of(outputs):
    value = outputs.get('angles') if isinstance(outputs, dict) else None
    if value is None:
        return None
    if isinstance(value, (tuple, list)) and len(value) and np.ndim(value[0]) == 1:
        value = value[0]
    arr = np.asarray(value, dtype=float).ravel()
    return arr


def observe(outputs, inputs, cyclic=False):
    m = D.model(D.load_case(inputs['case']['path']))
    va = angles_of(outputs)
    obs = dict(angles=None if va is None else va.tolist(), nb=len(m['bus']))
    if va is not None and va.shape == (len(m['bus']),) and np.isfinite(va).all():
        obs['flows'] = D.flows(m, va).tolist()
    if cyclic:
        limits = np.array([inputs['flow_limits'][str(i)] for i in range(len(m['Bf']))])
        obs['limits'] = limits.tolist()
        obs['independent'] = D.shed_loop(m, limits, inputs['load_update_policy'])
    else:
        obs['independent'] = dict(angles=D.solve(m).tolist())
    obs['slack'] = m['ref']
    return obs
