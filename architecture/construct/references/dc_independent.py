"""PRIVATE independent DC power-flow oracle written directly from the PYPOWER case data model,
WITHOUT calling any PYPOWER function. Used by the L2-A / L3-A observers on canonical inputs."""
import json
import math

import numpy as np

# PYPOWER column indices (MATPOWER format, documented in schemas/pypower-columns.json)
BUS_I, BUS_TYPE, PD, GS, VA = 0, 1, 2, 4, 8
F_BUS, T_BUS, BR_X, TAP, SHIFT, BR_STATUS = 0, 1, 3, 8, 9, 10
GEN_BUS, PG, GEN_STATUS = 0, 1, 7
REF = 3


def load_case(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}


def model(case):
    bus, branch, gen = case['bus'], case['branch'], case['gen']
    base = float(case['baseMVA'])
    index = {int(b): i for i, b in enumerate(bus[:, BUS_I])}
    on = branch[:, BR_STATUS] > 0
    br = branch[on]
    nb, nl = len(bus), len(br)
    tap = np.where(br[:, TAP] == 0, 1.0, br[:, TAP])
    b = 1.0 / (br[:, BR_X] * tap)
    f = np.array([index[int(x)] for x in br[:, F_BUS]])
    t = np.array([index[int(x)] for x in br[:, T_BUS]])
    Bf = np.zeros((nl, nb))
    Bf[np.arange(nl), f] = b
    Bf[np.arange(nl), t] = -b
    Cft = np.zeros((nl, nb))
    Cft[np.arange(nl), f] = 1
    Cft[np.arange(nl), t] = -1
    Bbus = Cft.T @ Bf
    Pfinj = b * (-br[:, SHIFT] * math.pi / 180)
    Pbusinj = Cft.T @ Pfinj
    g = gen[gen[:, GEN_STATUS] > 0]
    Pg = np.zeros(nb)
    for row in g:
        Pg[index[int(row[GEN_BUS])]] += row[PG]
    ref = int(np.flatnonzero(bus[:, BUS_TYPE] == REF)[0])
    return dict(bus=bus, base=base, Bf=Bf, Bbus=Bbus, Pfinj=Pfinj, Pbusinj=Pbusinj, Pg=Pg, ref=ref)


def solve(m, pd_scale=1.0):
    bus, base = m['bus'], m['base']
    Pbus = (m['Pg'] - bus[:, PD] * pd_scale - bus[:, GS]) / base - m['Pbusinj']
    nb = len(bus)
    Va = np.zeros(nb)
    Va[m['ref']] = bus[m['ref'], VA] * math.pi / 180
    keep = [i for i in range(nb) if i != m['ref']]
    rhs = Pbus[keep] - m['Bbus'][np.ix_(keep, [m['ref']])][:, 0] * Va[m['ref']]
    Va[keep] = np.linalg.solve(m['Bbus'][np.ix_(keep, keep)], rhs)
    return Va


def flows(m, Va):
    return (m['Bf'] @ Va + m['Pfinj']) * m['base']


def shed_loop(m, limits, policy):
    """Uniform geometric PD reduction until |flow| <= limit; returns final state."""
    scale = 1.0
    for k in range(int(policy['max_iterations']) + 1):
        Va = solve(m, scale)
        if np.all(np.abs(flows(m, Va)) <= limits):
            return dict(angles=Va.tolist(), iterations=k, scale=scale, satisfied=True)
        scale *= policy['reduction_factor']
        if scale < policy['minimum_scale']:
            break
    return dict(angles=None, iterations=k, scale=scale, satisfied=False)
