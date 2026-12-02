"""Private Test 3 for L1-C."""
import math

CHECKS = ('reference_power_flow', 'independent_dc_angles', 'imported_demand_magnitude')


def _close(a, b, rtol=1e-6, atol=1e-6):
    return a is not None and b is not None and math.isfinite(a) and abs(a - b) <= atol + rtol * abs(b)


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs:
        return out
    out['reference_power_flow'] = (
        set(obs['branch_p0']) == set(ref['branch_p0'])
        and all(_close(obs['branch_p0'][k], v) for k, v in ref['branch_p0'].items())
        and all(_close(obs['angles'].get(k), v, atol=1e-8) for k, v in ref['angles'].items()))
    ind = ref['independent']['angles']
    out['independent_dc_angles'] = all(_close(obs['angles'].get(k), v, atol=1e-6) for k, v in ind.items())
    total = sum(l['p_set'] for l in obs['loads'].values())
    out['imported_demand_magnitude'] = _close(total, ref['independent']['total_pd'], 1e-9, 1e-6)
    return out
