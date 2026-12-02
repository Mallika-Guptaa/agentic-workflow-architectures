import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ac_independent as A  # noqa: E402
import dc_independent as D  # noqa: E402
from transport import complex_array  # noqa: E402


def _dense(m):
    return np.asarray(complex_array(m), dtype=complex)


def _pack(m):
    return [m.shape, m.real.ravel().tolist(), m.imag.ravel().tolist()]


def observe(outputs, inputs):
    value = outputs['admittance_matrices']
    if isinstance(value, dict):
        value = (value.get('Ybus'), value.get('Yf'), value.get('Yt'))
    Y, Yf, Yt = (_dense(x) for x in value)
    Yi, Yfi, Yti = A.ybus(D.load_case(inputs['case']['path']))
    return dict(Ybus=_pack(Y), Yf=_pack(Yf), Yt=_pack(Yt),
                independent=dict(Ybus=_pack(Yi), Yf=_pack(Yfi), Yt=_pack(Yti)))
