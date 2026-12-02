"""Controlled connection mutations; no trusted function edits."""
def inject(source,flaw,domain,structure):
    if flaw=='none': return source
    if flaw=='type': return source.replace('data=data','data="bad"',1)
    if flaw=='shape': return source.replace('data=data','data=[[1, 2, 3]]',1)
    if flaw=='argument': return source.replace('values=', 'wrong=',1)
    if flaw=='units':
        return source.replace('to_kelvin(values=t)','temperatures(data=t)') if domain=='climate' else source.replace('kw_to_mw(values=p)','loads(data=p)')
    if flaw in ('semantic','branch') and structure=='dag':
        return source.replace('low=low, high=high','low=high, high=low') if domain=='climate' else source.replace('demand=demand, angles=angles','demand=angles, angles=demand')
    if flaw=='loop' and structure=='cyclic': return source.replace('range(8)','range(1)')
    raise ValueError('flaw not applicable to this structure')
