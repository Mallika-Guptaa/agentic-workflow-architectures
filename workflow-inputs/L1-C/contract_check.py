"""Supplement CWL transport typing with selected scientific checks. No model or solver calls.
These checks do not prove every documented scientific pre/postcondition.
"""
import copy
import json
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
NS='https://example.org/power-function-catalog/v1#'
class ContractError(ValueError): pass

def document(identifier):
    return json.loads((ROOT/catalog_entry(identifier)['cwl_document']).read_text())

def catalog_entry(identifier):
    return next(r for r in json.loads((ROOT/'catalog.json').read_text())['functions'] if r['id']==identifier)

def scientific_contract(identifier):
    return json.loads((ROOT/catalog_entry(identifier)['scientific_contract']).read_text())

def _meta(science,pointer):
    values=dict(science['scientific_conditions']['ports'].get(pointer,{}))
    if pointer in science['dimensions']:values['shape']=science['dimensions'][pointer]
    return values

def dimensions(value):
    if not isinstance(value,list):return []
    sub=[dimensions(x) for x in value]
    if sub and any(x!=sub[0] for x in sub):raise ContractError('ragged array')
    return [len(value)]+(sub[0] if sub else [])

def _type(value,t,definitions,science,pointer):
    if isinstance(t,list):
        for index,option in enumerate(t):
            try:_type(value,option,definitions,science,pointer+'/'+str(index));return
            except ContractError:pass
        raise ContractError('no union member matches')
    if isinstance(t,dict):
        kind=t['type']
        if kind=='array':
            if not isinstance(value,list):raise ContractError('expected array')
            for item in value:_type(item,t['items'],definitions,science,pointer+'/items')
            return
        if kind=='enum':
            if value not in t['symbols']:raise ContractError('invalid enum')
            return
        if kind=='record':
            if not isinstance(value,dict):raise ContractError('expected record')
            fields={f['name']:f for f in t['fields']}
            if set(value)!=set(fields):raise ContractError('record fields differ')
            for index,field in enumerate(t['fields']):
                name=field['name'];field_pointer=pointer+'/fields/'+str(index)
                _type(value[name],field['type'],definitions,science,field_pointer+'/type')
                _numeric(value[name],_meta(science,field_pointer))
            return
        raise ContractError('unsupported schema type')
    if t in definitions:return _type(value,definitions[t],definitions,science,'/definitions/'+t)
    ok=(value is None if t=='null' else type(value) is bool if t=='boolean' else
        type(value) is int and -(2**31)<=value<2**31 if t=='int' else
        type(value) in (int,float) and math.isfinite(value) if t=='double' else
        isinstance(value,str) if t=='string' else
        isinstance(value,dict) and value.get('class')=='File' and isinstance(value.get('location',value.get('path')),str) if t=='File' else False)
    if not ok:raise ContractError('expected '+str(t))

def _numeric(value,meta):
    if value is None:return
    if 'fixed' in meta and value!=meta['fixed']:raise ContractError('fixed profile parameter changed')
    values=value if isinstance(value,list) and all(type(x) in (int,float) for x in value) else [value]
    for v in values:
        if type(v) not in (int,float):continue
        if 'minimum' in meta and v<meta['minimum']:raise ContractError('below minimum')
        if 'maximum' in meta and v>meta['maximum']:raise ContractError('above maximum')
        if 'minimum_exclusive' in meta and v<=meta['minimum_exclusive']:raise ContractError('not above exclusive minimum')
    if meta.get('unique') and len(value)!=len(set(value)):raise ContractError('duplicate indices')

def _shape(value,axes,bound):
    shape=dimensions(value)
    # Empty index sets (e.g. no PV buses) are valid vectors.
    if len(shape)!=len(axes):raise ContractError('rank mismatch')
    for actual,expected in zip(shape,axes):
        if isinstance(expected,int):
            if actual!=expected:raise ContractError('dimension mismatch')
        elif expected=='one':
            if actual!=1:raise ContractError('expected one item')
        elif expected.startswith('>='):
            if actual<int(expected[2:]):raise ContractError('too few columns')
        else:
            if expected in bound and bound[expected]!=actual:raise ContractError('inconsistent '+expected)
            bound[expected]=actual

def _payload(file_value,format_id,check_files):
    if file_value.get('format')!=format_id:raise ContractError('file format metadata missing or mismatched')
    if not check_files:return
    path=Path(file_value.get('path',file_value.get('location')))
    if not path.is_file():raise ContractError('artifact file unavailable')
    suffix=format_id.split('#')[-1]
    schema_name=('pypower-case' if suffix.startswith('PPC_') else 'pypower-options' if suffix=='PYPOWEROptionsJSON' else None)
    if schema_name:
        from jsonschema import Draft202012Validator
        schema=json.loads((ROOT/'schemas/payloads'/f'{schema_name}.schema.json').read_text())
        try:
            payload=json.loads(path.read_text(),parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
            Draft202012Validator(schema).validate(payload)
            if schema_name=='pypower-case':
                for key in ('bus','gen','branch'):dimensions(payload[key])
                ids=[row[0] for row in payload['bus']]
                if len(ids)!=len(set(ids)) or any(int(x)!=x for x in ids):raise ContractError('bus IDs must be unique integers')
                if suffix=='PPC_internal':
                    if ids!=list(range(len(ids))) or payload.get('order',{}).get('state')!='i':raise ContractError('internal case ordering')
                elif payload.get('order',{}).get('state')=='i':raise ContractError('external case marked internal')
                for row in payload['gen']:
                    if row[0] not in ids:raise ContractError('generator endpoint')
                for row in payload['branch']:
                    if row[0] not in ids or row[1] not in ids:raise ContractError('branch endpoint')
        except ContractError:raise
        except Exception as exc:raise ContractError('invalid artifact payload: '+type(exc).__name__) from None
    # NetCDF and diagnostics require future execution adapters to inspect state/content.

def validate_values(identifier,values,direction='inputs',bindings=None,check_files=False):
    if direction not in ('inputs','outputs'):raise ContractError('direction')
    doc=document(identifier);science=scientific_contract(identifier);ports=doc[direction];values=copy.deepcopy(values);bound=dict(bindings or {})
    if not isinstance(values,dict) or set(values)-set(ports):raise ContractError('unknown ports')
    definitions={t['name']:t for requirement in doc.get('requirements',[]) if requirement['class']=='SchemaDefRequirement' for t in requirement['types']}
    for name,p in ports.items():
        if name not in values:
            if direction=='inputs' and 'default' in p:values[name]=copy.deepcopy(p['default'])
            else:raise ContractError('missing port: '+name)
        value=values[name]
        try:
            pointer='/'+direction+'/'+name
            _type(value,p['type'],definitions,science,pointer+'/type');meta=_meta(science,pointer)
            _numeric(value,meta)
            if value is None:continue
            if 'shape' in meta:_shape(value,meta['shape'],bound)
            if 'format' in p:_payload(value,p['format'],check_files)
        except ContractError as exc:raise ContractError(name+': '+str(exc)) from None
    if direction=='inputs':_crosschecks(identifier,values,bound)
    return values,bound

def _crosschecks(identifier,v,bound):
    if identifier=='pypsa.add':
        if v['attributes']['component']!=v['class_name']:raise ContractError('component attribute profile mismatch')
        if not v['name']:raise ContractError('empty component name')
        if v['class_name']=='Line' and v['attributes']['x']==0:raise ContractError('zero line reactance excluded in initial profile')
    if identifier=='pypsa.set_snapshots':
        labels=v['snapshots']
        if not labels or len(labels)!=len(set(labels)):raise ContractError('snapshot labels must be unique and nonempty')
        if v['snapshot_kind']=='datetime':
            import datetime
            try:times=[datetime.datetime.fromisoformat(x) for x in labels]
            except ValueError:raise ContractError('invalid datetime') from None
            if v['weightings_from_timedelta']:
                try: increasing=all(a<b for a,b in zip(times,times[1:]))
                except TypeError:raise ContractError('inconsistent datetime timezones') from None
                if not increasing:raise ContractError('datetimes not strictly increasing')
        elif v['weightings_from_timedelta']:raise ContractError('timedelta weights require datetimes')
    if 'bus' in v:
        bus=v['bus'];nb=len(bus)
        if [r[0] for r in bus]!=list(range(nb)):raise ContractError('bus IDs must equal zero-based row indices')
        for key,positions in [('gen',[0]),('branch',[0,1])]:
            for row in v.get(key,[]):
                if any(type(row[i]) not in (int,float) or int(row[i])!=row[i] or not 0<=row[i]<nb for i in positions):raise ContractError('invalid '+key+' bus reference')
    if identifier in ('pypower.makeBdc','pypower.makeYbus'):
        for row in v['branch']:
            if row[10] and (row[3]==0 if identifier.endswith('makeBdc') else row[2]==row[3]==0):raise ContractError('zero active branch impedance')
    if identifier in ('pypower.dcpf','pypower.newtonpf'):
        nb=bound['nb'];sets=[v[k] for k in ('ref','pv','pq')];flat=sum(sets,[])
        if len(sets[0])!=1 or sorted(flat)!=list(range(nb)):raise ContractError('bus sets must be disjoint complete partition with one reference')

def compatibility(source_id,output,target_id,input_,source_context=None,target_context=None):
    """Read standard transport types and separate scientific contracts together.
    Optional contexts carry actual artifact base/order identity. Without them,
    a schema-level match still requires runtime revalidation.
    """
    a=document(source_id)['outputs'][output];b=document(target_id)['inputs'][input_];issues=[]
    sa=scientific_contract(source_id);sb=scientific_contract(target_id)
    pa='/outputs/'+output;pb='/inputs/'+input_
    if a['type']!=b['type']:issues.append('CWL transport type mismatch')
    if a.get('format')!=b.get('format'):issues.append('file format mismatch')
    ua=sa['units_and_base'].get(pa,{});ub=sb['units_and_base'].get(pb,{})
    if ua.get('unit','1')!=ub.get('unit','1'):issues.append('unit mismatch')
    ma=sa['meaning_and_sign'].get(pa,{});mb=sb['meaning_and_sign'].get(pb,{})
    if ma.get('meaning')!=mb.get('meaning'):issues.append('physical meaning mismatch')
    if ma.get('sign') and mb.get('sign') and ma['sign']!=mb['sign']:issues.append('sign convention mismatch')
    ax=sa['dimensions'].get(pa);bx=sb['dimensions'].get(pb)
    if ax is not None and bx is not None and ax!=bx:issues.append('shape contract differs; explicit dimension binding needed')
    ca=source_context or {};cb=target_context or {}
    if ua.get('unit')=='pu' and ca.get('baseMVA') is not None and cb.get('baseMVA') is not None and ca['baseMVA']!=cb['baseMVA']:
        issues.append('per-unit power base mismatch')
    for field in ('bus_labels','branch_labels','generator_labels','snapshot_labels','network_version'):
        if field in ca and field in cb and ca[field]!=cb[field]:issues.append(field+' identity/order mismatch')
    return {'compatible':not issues,'issues':issues,'requires_runtime_revalidation':True,
            'note':'A transport/scientific schema match is not proof of all artifact state, base or ordering preconditions.'}
