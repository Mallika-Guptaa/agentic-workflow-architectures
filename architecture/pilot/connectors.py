"""Small permitted connector language; executable Python is never evaluated."""
import math
from .contracts import REGISTRY, C, K, KW, MW

def prepare(connectors):
    if not isinstance(connectors,list) or len(connectors)>8: raise ValueError('connector limit')
    registry=dict(REGISTRY); functions={}; rendered={}
    units={'degC':C,'K':K,'kW':KW,'MW':MW}
    for c in connectors:
        if set(c)!={'name','from_unit','to_unit','scale','offset'}: raise ValueError('connector fields')
        name=c['name']
        if not isinstance(name,str) or not name.isidentifier() or name.startswith('_') or name in registry or name in ('data','result','range'): raise ValueError('connector name')
        src,dst=units[c['from_unit']],units[c['to_unit']]
        if src['semantic']!=dst['semantic']: raise ValueError('connector changes physical meaning')
        for k in ('scale','offset'):
            if type(c[k]) not in (float,int) or not math.isfinite(c[k]) or abs(c[k])>10000: raise ValueError('connector coefficient')
        registry[name]=({'values':src},dst)
        functions[name]=lambda values,s=c['scale'],o=c['offset']: [x*s+o for x in values]
        rendered[name]=f"def {name}(values):\n    return [x * {c['scale']!r} + {c['offset']!r} for x in values]\n"
    return registry,functions,rendered
