"""B1 for construction: mechanical, no-AI composition of workflow.json.

Calls the functions once each, in their listed order, and wires every connection literally:
inputs are passed as supplied (Files are loaded by declared format: PyPSA NetCDF via
pypsa.Network, PYPOWER JSON as float arrays), ``x.self`` passes the same object on,
``x.return.f`` takes field f of x's return value (dict key, or tuple position from the CWL output
order), a ``kwargs`` record is unpacked with its ``component`` tag as class_name. For a
connection with several sources the first is passed unchanged. No unit conversion, expression,
reordering or loop is inferred; feedback edges are not executed.
"""
import json


def compose(bundle):
    w = bundle.workflow
    lines = ['from functions import get_function', 'import json', 'import numpy as np', 'import pypsa', '', '',
             'def _load(entry):',
             '    if isinstance(entry, dict) and entry.get("class") == "File":',
             '        if entry.get("format", "").endswith("NetCDF"):',
             '            return pypsa.Network(entry["path"])',
             '        with open(entry["path"]) as f:',
             '            raw = json.load(f)',
             '        return {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}',
             '    return entry', '', '',
             'def _field(value, name, order):',
             '    if isinstance(value, dict):',
             '        return value[name]',
             '    if isinstance(value, tuple):',
             '        return value[order.index(name)]',
             '    return getattr(value, name)', '', '',
             'def workflow(inputs):', '    v = {}', '    loaded = {}']
    order = {node: list(bundle.cwl[rec['id']].get('outputs', {})) for node, rec in bundle.nodes.items()}
    for f in w['functions']:
        node = f['id']
        record = bundle.nodes[node]
        positional, keywords, unpack, seen = None, [], None, set()
        for c in w['connections']:
            if c['to'].split('.')[0] != node:
                continue
            param = c['to'].split('.', 1)[1]
            if param in seen:
                continue  # feedback edge onto an already wired parameter
            seen.add(param)
            ref = c['from'][0] if isinstance(c['from'], list) else c['from']
            src = _source(ref, order)
            if param in ('self', 'n') or (param == 'ppc' and not any(
                    c2['to'] in (node + '.self', node + '.n') for c2 in w['connections'])):
                positional = src
            elif param == 'kwargs':
                unpack = src
            else:
                keywords.append('%s=%s' % (param, src))
        args = [positional] if positional else []
        if unpack:
            lines.append('    rec_%s = dict(%s)' % (node, unpack))
            lines.append('    cls_%s = rec_%s.pop("component", None)' % (node, node))
            args.append('cls_%s' % node)
        call = 'get_function(%s)(%s)' % (json.dumps(record['id']),
                                         ', '.join(args + keywords + (['**rec_%s' % node] if unpack else [])))
        lines.append('    v[%s] = %s' % (json.dumps(node + '.return'), call))
        if positional:
            lines.append('    v[%s] = %s' % (json.dumps(node + '.self'), positional))
    outs, done = [], set()
    for c in w['connections']:
        if c['to'].startswith('output.') and c['to'] not in done:
            done.add(c['to'])
            ref = c['from'][0] if isinstance(c['from'], list) else c['from']
            outs.append('%s: %s' % (json.dumps(c['to'].split('.', 1)[1]), _source(ref, order)))
    lines.append('    return {%s}' % ', '.join(outs))
    return '\n'.join(lines) + '\n'


def _source(ref, order):
    head, rest = ref.split('.', 1)
    if head == 'input':
        return 'loaded.setdefault(%s, _load(inputs[%s]))' % (json.dumps(rest), json.dumps(rest))
    if rest in ('self', 'n'):
        return 'v[%s]' % json.dumps(head + '.self')
    if rest.startswith('return.'):
        return '_field(v[%s], %s, %s)' % (json.dumps(head + '.return'), json.dumps(rest.split('.', 1)[1]),
                                          json.dumps(order.get(head, [])))
    if rest == 'return':
        return 'v[%s]' % json.dumps(head + '.return')
    return 'v[%s]' % json.dumps(head + '.self')
