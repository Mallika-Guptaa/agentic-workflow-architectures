"""Private reference construction for L3-A (canonical MW inputs)."""
import json
import math
import numpy as np
from functions import get_function

PD, GS, VA = 2, 4, 8


def load(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}


def workflow(inputs):
    ppc = get_function('pypower.ext2int')(load(inputs['case']['path']))
    base, bus, gen, branch = ppc['baseMVA'], ppc['bus'], ppc['gen'], ppc['branch']
    B, Bf, Pbusinj, Pfinj = get_function('pypower.makeBdc')(base, bus, branch)
    ref, pv, pq = get_function('pypower.bustypes')(bus, gen)
    limits = np.array([inputs['flow_limits'][str(i)] for i in range(branch.shape[0])])
    policy = inputs['load_update_policy']
    pd0, scale = bus[:, PD].copy(), 1.0
    for _ in range(int(policy['max_iterations']) + 1):
        bus[:, PD] = pd0 * scale
        Sbus = get_function('pypower.makeSbus')(base, bus, gen)
        Va = get_function('pypower.dcpf')(B, Sbus.real - Pbusinj - bus[:, GS] / base, bus[:, VA] * math.pi / 180, ref, pv, pq)
        if np.all(np.abs((Bf @ Va + Pfinj) * base) <= limits):
            return {'angles': Va}
        scale *= policy['reduction_factor']
        if scale < policy['minimum_scale']:
            break
    return {'angles': None, 'status': 'bounded failure'}
