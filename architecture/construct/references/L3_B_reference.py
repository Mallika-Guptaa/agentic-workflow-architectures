"""Private reference construction for L3-B (canonical MW inputs)."""
from functions import get_function
import pypsa


def workflow(inputs):
    n = pypsa.Network(inputs['network']['path'])
    get_function('pypsa.set_snapshots')(n, list(inputs['snapshots']))
    get_function('pypsa.determine_network_topology')(n)
    limits, policy = inputs['flow_limits'], inputs['load_update_policy']
    p0, scale = n.loads.p_set.copy(), 1.0
    for _ in range(int(policy['max_iterations']) + 1):
        trial = n.copy()
        trial.loads.p_set = p0 * scale
        get_function('pypsa.lpf')(trial)
        flows = {**trial.lines_t.p0.iloc[0].to_dict(), **trial.transformers_t.p0.iloc[0].to_dict()}
        if all(abs(flows[k]) <= v for k, v in limits.items() if k in flows):
            return {'network': trial}
        scale *= policy['reduction_factor']
        if scale < policy['minimum_scale']:
            break
    return {'network': None, 'status': 'bounded failure'}
