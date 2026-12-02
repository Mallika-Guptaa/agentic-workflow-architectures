"""Private Test 3 for L1-A."""
CHECKS = ('reference_admittance', 'independent_bus_admittance', 'independent_branch_admittance')


def _same(a, b, atol=1e-8):
    if a is None or b is None or list(a[0]) != list(b[0]):
        return False
    return all(abs(x - y) <= atol for x, y in zip(a[1] + a[2], b[1] + b[2]))


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs:
        return out
    out['reference_admittance'] = all(_same(obs[k], ref[k], 1e-10) for k in ('Ybus', 'Yf', 'Yt'))
    out['independent_bus_admittance'] = _same(obs['Ybus'], ref['independent']['Ybus'])
    out['independent_branch_admittance'] = _same(obs['Yf'], ref['independent']['Yf']) and _same(obs['Yt'], ref['independent']['Yt'])
    return out
