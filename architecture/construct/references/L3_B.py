"""Private Test 3 for L3-B."""
import math

CHECKS = ('reference_final_flows', 'flow_limits_satisfied', 'minimal_uniform_shedding')


def _close(a, b, rtol=1e-6, atol=1e-6):
    return a is not None and b is not None and math.isfinite(a) and abs(a - b) <= atol + rtol * abs(b)


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs:
        return out
    out['reference_final_flows'] = (set(obs['branch_p0']) == set(ref['branch_p0'])
                                    and all(_close(obs['branch_p0'][k], v) for k, v in ref['branch_p0'].items()))
    limits = canonical['flow_limits']
    flows = {k.split(':', 1)[1]: v for k, v in obs['branch_p0'].items()}
    out['flow_limits_satisfied'] = all(k in flows and flows[k] is not None and abs(flows[k]) <= v + 1e-6
                                       for k, v in limits.items())
    out['minimal_uniform_shedding'] = (set(obs['loads']) == set(ref['loads']) and all(
        _close(obs['loads'][k]['p_set'], r['p_set'], 1e-9, 1e-9) and _close(obs['loads'][k]['q_set'], r['q_set'], 1e-9, 1e-9)
        for k, r in ref['loads'].items()))
    return out
