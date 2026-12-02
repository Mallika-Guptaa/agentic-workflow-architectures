"""Decode values in any representation the public schemas allow.

The CWL schemas define complex values as records {"real": x, "imag": y} ("complex-record dense
transport"); candidates may equally return native NumPy / SciPy objects. Both are accepted.
"""
import numpy as np


def _is_record(x):
    return isinstance(x, dict) and 'real' in x and 'imag' in x


def _decode(x):
    if _is_record(x):
        return complex(float(x['real']), float(x['imag']))
    if isinstance(x, (list, tuple)):
        return [_decode(v) for v in x]
    return x


def complex_array(value):
    if hasattr(value, 'toarray'):
        value = value.toarray()
    elif hasattr(value, 'todense'):
        value = value.todense()
    if _is_record(value) and isinstance(value['real'], (list, tuple)):
        return np.asarray(value['real'], dtype=float) + 1j * np.asarray(value['imag'], dtype=float)
    return np.asarray(_decode(value), dtype=complex)
