"""Private Test 3 for L3-A: three independent output checks."""
from .dc_checks import close_list

CHECKS = ('reference_final_angles', 'flow_limits_satisfied', 'minimal_uniform_shedding')


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs or obs.get('angles') is None:
        return out
    a = obs['angles']
    out['reference_final_angles'] = close_list(a, ref['angles'], 1e-8)
    # Branch MW flows recomputed independently from the returned angles respect every limit.
    flows = obs.get('flows')
    out['flow_limits_satisfied'] = (flows is not None and len(flows) == len(ref['limits'])
                                    and all(abs(f) <= l + 1e-6 for f, l in zip(flows, ref['limits'])))
    # Same state as the independent geometric-reduction loop: no over- or under-shedding.
    ind = ref['independent']
    out['minimal_uniform_shedding'] = bool(ind['satisfied']) and close_list(a, ind['angles'], 1e-6)
    return out
