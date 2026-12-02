"""Private independent output checks for L1-B (Test 3). Three checks, each pass/fail."""
import math

CHECKS = ('reference_power_flow', 'nodal_power_balance', 'restored_load_magnitude')


def _close(a, b, rtol=1e-6, atol=1e-6):
    return a is not None and b is not None and math.isfinite(a) and abs(a - b) <= atol + rtol * abs(b)


def checks(obs, ref, canonical):
    """obs/ref: observer dicts for candidate and private reference. Returns {check: bool}."""
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs:
        return out
    # 1. Branch flows and bus angles agree with the independently constructed reference.
    out['reference_power_flow'] = (
        set(obs['branch_p0']) == set(ref['branch_p0']) and set(obs['angles']) == set(ref['angles'])
        and all(_close(obs['branch_p0'][k], v) for k, v in ref['branch_p0'].items())
        and all(_close(obs['angles'][k], v, atol=1e-8) for k, v in ref['angles'].items()))
    # 2. Physics: lossless linear flow must balance nodal injections; loads must be dispatched.
    out['nodal_power_balance'] = (obs['bus_p_sum'] is not None and abs(obs['bus_p_sum']) < 1e-6
                                  and _close(obs['load_p_total'], ref['load_p_total']))
    # 3. The restored load exists exactly once, at the specified bus, with the canonical MW value.
    name, attrs = canonical['load_name'], canonical['load_attributes']
    load = obs['loads'].get(name)
    out['restored_load_magnitude'] = (
        load is not None and load['bus'] == str(attrs['bus'])
        and _close(load['p_set'], attrs['p_set'], 1e-9, 1e-9) and _close(load['q_set'], attrs['q_set'], 1e-9, 1e-9)
        and len(obs['loads']) == len(ref['loads']))
    return out
