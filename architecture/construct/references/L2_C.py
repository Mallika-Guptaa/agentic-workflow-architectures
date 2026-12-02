"""Private Test 3 for the PYPOWER-vs-PyPSA comparison workflows."""
import math

CHECKS = ('angle_difference_value', 'flow_difference_value', 'tolerance_decision')


def _close(a, b, rtol=1e-6, atol=1e-8):
    return a is not None and math.isfinite(a) and abs(a - b) <= atol + rtol * abs(b)


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs:
        return out
    out['angle_difference_value'] = _close(obs['angle'], ref['angle'])
    out['flow_difference_value'] = _close(obs['flow'], ref['flow'], atol=1e-6)
    out['tolerance_decision'] = obs['within'] == ref['within'] and out['angle_difference_value'] and out['flow_difference_value']
    return out
