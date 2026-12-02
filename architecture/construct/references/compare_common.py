"""PRIVATE: reference comparison of PYPOWER runpf results with a solved PyPSA network."""
import json
import math
import numpy as np

BUS_I, BUS_TYPE, PD, QD, VA = 0, 1, 2, 3, 8
PF = 13


def load(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}


def copy_case(case):
    return {k: (v.copy() if hasattr(v, 'copy') else v) for k, v in case.items()}


def compare(results, n, tolerances):
    bus = results['bus']
    names = [str(int(b)) for b in bus[:, BUS_I]]
    slack = int(np.flatnonzero(bus[:, BUS_TYPE] == 3)[0])
    a_pp = bus[:, VA] * math.pi / 180
    a_ps = n.buses_t.v_ang.iloc[0].reindex(names).to_numpy()
    d_ang = float(np.abs((a_pp - a_pp[slack]) - (a_ps - a_ps[slack])).max())
    f_pp = results['branch'][:, PF]
    diffs = []
    for table in ('lines', 'transformers'):
        comp = getattr(n, table)
        if len(comp):
            p0 = getattr(n, table + '_t').p0.iloc[0]
            for name, idx in comp['original_index'].items():
                diffs.append(abs(f_pp[int(idx)] - p0[name]))
    d_flow = float(max(diffs))
    within = (d_ang <= tolerances['max_bus_angle_difference_rad']
              and d_flow <= tolerances['max_branch_active_flow_difference_MW'])
    return dict(max_bus_angle_difference_rad=d_ang, max_branch_active_flow_difference_MW=d_flow,
                within_tolerance=bool(within))
