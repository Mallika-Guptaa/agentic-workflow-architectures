"""Explicit schemas supplement signatures with shape, units, and physical meaning."""
import inspect
from . import science

def schema(kind, shape, unit, semantic):
    return dict(type=kind, shape=shape, unit=unit, semantic=semantic)
C = schema('number', [3], 'degC', 'temperature')
K = schema('number', [3], 'K', 'temperature')
KW = schema('number', [2], 'kW', 'active_load')
MW = schema('number', [2], 'MW', 'active_load')
SC = schema('number', [], 'K', 'temperature')
LO = schema('number', [], 'K', 'temperature_min')
HI = schema('number', [], 'K', 'temperature_max')
BOOL = schema('bool', [], '1', 'predicate')
ANGLE = schema('number', [2], 'rad', 'bus_angle')
TOTAL = schema('number', [], 'MW', 'total_load')
REGISTRY = {
 'temperatures': ({'data': C}, C), 'loads': ({'data': KW}, KW),
 'to_kelvin': ({'values': C}, K), 'kw_to_mw': ({'values': KW}, MW),
 'mean_temperature': ({'values': K}, SC), 'minimum': ({'values': K}, LO),
 'maximum': ({'values': K}, HI), 'spread': ({'low': LO, 'high': HI}, schema('number', [], 'delta_K', 'temperature_range')),
 'cool': ({'values': K}, K), 'below': ({'values': K}, BOOL),
 'total': ({'values': MW}, TOTAL), 'dc_flow': ({'values': MW}, ANGLE),
 'power_summary': ({'demand': TOTAL, 'angles': ANGLE}, schema('number',[3],'mixed','power_summary')),
 'shed': ({'values': MW}, MW), 'adequate': ({'values': MW}, BOOL),
}

def validate_registry():
    for name, (args, output) in REGISTRY.items():
        if list(inspect.signature(getattr(science, name)).parameters) != list(args):
            raise ValueError('schema/signature drift: ' + name)
        for s in [*args.values(), output]:
            if set(s) != {'type','shape','unit','semantic'}: raise ValueError('incomplete schema')

def matches(value, s):
    if s['shape']:
        return (isinstance(value, list) and len(value) == s['shape'][0]
                and all(matches(x, {**s,'shape':[]}) for x in value))
    if s['type'] == 'bool': return type(value) is bool
    import math
    return type(value) in (int,float) and math.isfinite(value) and abs(value) < 1e12
