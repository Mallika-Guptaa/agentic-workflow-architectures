"""Private Test 3 for L2-A: three independent output checks."""
from .dc_checks import close_list

CHECKS = ('reference_dc_angles', 'independent_dc_solution', 'angle_vector_identity')


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs or obs.get('angles') is None:
        return out
    a = obs['angles']
    out['reference_dc_angles'] = close_list(a, ref['angles'], 1e-8)
    # Oracle written without PYPOWER, from the canonical case data model.
    out['independent_dc_solution'] = close_list(a, ref['independent']['angles'], 1e-6)
    # Internal bus order, radians, slack angle preserved.
    s = ref['slack']
    out['angle_vector_identity'] = (len(a) == ref['nb'] and abs(a[s] - ref['independent']['angles'][s]) <= 1e-9)
    return out
