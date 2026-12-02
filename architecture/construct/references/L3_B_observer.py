import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from L1_B_observer import observe as network_observe, _network  # noqa: E402


def _effective(n, attr):
    """Value PyPSA actually uses at the (single) snapshot: a time-varying loads_t entry overrides the static one."""
    static = n.loads[attr]
    dyn = getattr(n.loads_t, attr, None)
    out = {}
    for k in n.loads.index:
        v = static[k]
        if dyn is not None and k in dyn.columns and len(dyn):
            v = dyn[k].iloc[0]
        out[str(k)] = float(v)
    return out


def observe(outputs, inputs):
    obs = network_observe(outputs, inputs)
    n = _network(outputs)
    p, q = _effective(n, 'p_set'), _effective(n, 'q_set')
    for k, rec in obs['loads'].items():
        rec['p_set'], rec['q_set'] = p[k], q[k]
    return obs
