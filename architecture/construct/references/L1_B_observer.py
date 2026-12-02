"""Private observer: extract comparable numbers from a returned PyPSA network."""


def _network(outputs):
    if 'network' in outputs:
        return outputs['network']
    nets = [v for v in outputs.values() if type(v).__name__ == 'Network']
    if len(nets) == 1:
        return nets[0]
    raise KeyError('no output named network')


def observe(outputs, inputs):
    n = _network(outputs)
    if type(n).__name__ != 'Network':
        raise TypeError('output network is ' + type(n).__name__)
    branch = {}
    for comp, table in (('Line', 'lines'), ('Transformer', 'transformers')):
        dyn = getattr(n, table + '_t').p0
        for name in getattr(n, table).index:
            branch['%s:%s' % (comp, name)] = float(dyn[name].iloc[0]) if name in dyn and len(dyn) else None
    ang = n.buses_t.v_ang
    loads = {str(k): dict(bus=str(r.bus), p_set=float(r.p_set), q_set=float(r.q_set)) for k, r in n.loads.iterrows()}
    bus_p = n.buses_t.p
    return dict(snapshots=[str(s) for s in n.snapshots],
                angles={str(b): float(ang[b].iloc[0]) for b in ang.columns} if len(ang) else {},
                branch_p0=branch, loads=loads,
                bus_p_sum=float(bus_p.sum(axis=1).iloc[0]) if len(bus_p) else None,
                load_p_total=float(n.loads_t.p.sum(axis=1).iloc[0]) if len(n.loads_t.p) else None)
