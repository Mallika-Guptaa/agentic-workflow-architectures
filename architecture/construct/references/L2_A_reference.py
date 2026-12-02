"""Private reference construction for L2-A (canonical MW inputs)."""
import json
import math
import numpy as np
from functions import get_function

GS, VA = 4, 8


def load(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}


def workflow(inputs):
    ppc = get_function('pypower.ext2int')(load(inputs['case']['path']))
    base, bus, gen, branch = ppc['baseMVA'], ppc['bus'], ppc['gen'], ppc['branch']
    B, Bf, Pbusinj, Pfinj = get_function('pypower.makeBdc')(base, bus, branch)
    Sbus = get_function('pypower.makeSbus')(base, bus, gen)
    ref, pv, pq = get_function('pypower.bustypes')(bus, gen)
    Pbus = Sbus.real - Pbusinj - bus[:, GS] / base
    Va = get_function('pypower.dcpf')(B, Pbus, bus[:, VA] * math.pi / 180, ref, pv, pq)
    return {'angles': Va}
