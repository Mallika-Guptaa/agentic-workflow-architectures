"""Private reference construction for L2-B (canonical MW inputs)."""
import json
import numpy as np
from functions import get_function
from pypower.ppoption import ppoption

VM, VA = 7, 8
GEN_BUS, VG, GEN_STATUS = 0, 5, 7


def load(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}


def workflow(inputs):
    with open(inputs['solver_options']['path']) as f:
        ppopt = ppoption(**json.load(f))
    ppc = get_function('pypower.ext2int')(load(inputs['case']['path']))
    base, bus, gen, branch = ppc['baseMVA'], ppc['bus'], ppc['gen'], ppc['branch']
    Ybus, Yf, Yt = get_function('pypower.makeYbus')(base, bus, branch)
    Sbus = get_function('pypower.makeSbus')(base, bus, gen)
    ref, pv, pq = get_function('pypower.bustypes')(bus, gen)
    V0 = bus[:, VM] * np.exp(1j * np.pi / 180 * bus[:, VA])
    on = gen[:, GEN_STATUS] > 0
    gbus = gen[on, GEN_BUS].astype(int)
    V0[gbus] = gen[on, VG] / abs(V0[gbus]) * V0[gbus]
    return {'voltage_convergence_iterations': get_function('pypower.newtonpf')(Ybus, Sbus, V0, ref, pv, pq, ppopt)}
