import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ac_independent as A  # noqa: E402
import dc_independent as D  # noqa: E402
from transport import complex_array  # noqa: E402

BUS_TYPE, PD, QD, VA = 1, 2, 3, 8
GEN_BUS, PG, QG, VG, GEN_STATUS = 0, 1, 2, 5, 7


def _voltage(outputs):
    value = outputs['voltage_convergence_iterations']
    if isinstance(value, dict):
        value = value.get('V')
    elif isinstance(value, (tuple, list)) and len(value) == 3 and np.ndim(value[0]) == 1:
        value = value[0]
    return complex_array(value).ravel()


def observe(outputs, inputs):
    V = _voltage(outputs)
    case = D.load_case(inputs['case']['path'])
    bus, gen, base = case['bus'], case['gen'], float(case['baseMVA'])
    Y, _, _ = A.ybus(case)
    index = {int(b): i for i, b in enumerate(bus[:, 0])}
    g = gen[gen[:, GEN_STATUS] > 0]
    gi = np.array([index[int(b)] for b in g[:, GEN_BUS]])
    nb = len(bus)
    Sspec = -(bus[:, PD] + 1j * bus[:, QD]) / base
    np.add.at(Sspec, gi, (g[:, PG] + 1j * g[:, QG]) / base)
    ref = np.flatnonzero(bus[:, BUS_TYPE] == 3)
    pv = np.array(sorted(set(gi) & set(np.flatnonzero(bus[:, BUS_TYPE] == 2))), dtype=int)
    pq = np.array([i for i in range(nb) if i not in set(ref) | set(pv)], dtype=int)
    setpoint = {int(i): float(v) for i, v in zip(gi, g[:, VG])}
    obs = dict(V=[V.real.tolist(), V.imag.tolist()], nb=nb)
    if V.shape == (nb,) and np.isfinite(V).all():
        mis = V * np.conj(Y @ V) - Sspec
        obs['max_p_mismatch'] = float(np.abs(mis.real[np.r_[pv, pq]]).max())
        obs['max_q_mismatch'] = float(np.abs(mis.imag[pq]).max())
        obs['setpoint_error'] = float(max(abs(abs(V[i]) - setpoint[i]) for i in np.r_[ref, pv]))
        obs['slack_angle_error'] = float(abs(np.angle(V[ref[0]]) - bus[ref[0], VA] * np.pi / 180))
    return obs
