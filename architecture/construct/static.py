"""Shared safety policy (all architectures) and schema-first Test 1 (B5 and P only)."""
import ast

ALLOWED_IMPORTS = {'functions', 'pypsa', 'pypower', 'numpy', 'pandas', 'json', 'math', 'copy'}
FORBIDDEN_NAMES = {'exec', 'eval', 'compile', '__import__', 'input', 'globals', 'locals', 'vars',
                   'setattr', 'delattr', 'breakpoint', 'exit', 'quit', 'memoryview', 'help'}
MAX_SOURCE = 20000
WRITE_ATTRS = {'to_netcdf', 'export_to_netcdf', 'to_csv', 'export_to_csv_folder', 'export_to_hdf5', 'to_pickle',
               'to_json', 'to_parquet', 'save', 'savez', 'savez_compressed', 'savetxt', 'tofile', 'dump',
               'write', 'write_text', 'write_bytes', 'unlink', 'remove', 'rmtree', 'rename', 'system', 'popen'}

# Unit conversions known to the static analyser: (from, to) -> factor.
UNIT_FACTORS = {('kW', 'MW'): 1e-3, ('kvar', 'Mvar'): 1e-3, ('W', 'MW'): 1e-6, ('GW', 'MW'): 1e3,
                ('MW', 'kW'): 1e3, ('Mvar', 'kvar'): 1e3,
                ('kW_at_1pu', 'MW_at_1pu'): 1e-3, ('kvar_at_1pu', 'Mvar_at_1pu'): 1e-3}


def safety(source):
    """Execution safety only: no research analysis. Applied identically to B1-B5 and P."""
    issues = []
    if not isinstance(source, str) or not source.strip():
        return ['empty candidate']
    if len(source) > MAX_SOURCE:
        return ['source exceeds %d characters' % MAX_SOURCE]
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return ['syntax error line %s: %s' % (exc.lineno, exc.msg)]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split('.')[0] not in ALLOWED_IMPORTS:
                    issues.append('import not allowed: ' + alias.name)
        elif isinstance(node, ast.ImportFrom):
            if (node.module or '').split('.')[0] not in ALLOWED_IMPORTS or node.level:
                issues.append('import not allowed: ' + str(node.module))
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            issues.append('name not allowed: ' + node.id)
        elif isinstance(node, ast.Attribute) and node.attr.startswith('__'):
            issues.append('dunder attribute not allowed: ' + node.attr)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'open':
            mode = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == 'mode'), None)
            if mode is not None and not (isinstance(mode, ast.Constant) and mode.value in ('r', 'rb', 'rt')):
                issues.append('open() is allowed for reading only')
        elif isinstance(node, ast.Attribute) and node.attr in WRITE_ATTRS:
            issues.append('file/system attribute not allowed: ' + node.attr)
    if not any(isinstance(n, ast.FunctionDef) and n.name == 'workflow' for n in tree.body):
        issues.append('module must define a top-level function workflow(inputs)')
    return sorted(set(issues))


def candidate_check(source, task):
    """Test 1 applied to a candidate (B5/P): safety + required functions + structure."""
    issues = safety(source)
    if issues:
        return dict(ok=False, issues=issues)
    tree = ast.parse(source)
    literals = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for node_id, record in task.bundle.nodes.items():
        last = record['attribute'].split('.')[-1]
        if record['id'] not in literals and last not in attrs and last not in names:
            issues.append('required function for node "%s" (%s) is never used' % (node_id, record['id']))
    loops = any(isinstance(n, (ast.For, ast.While)) for n in ast.walk(tree))
    if task.bundle.structure == 'cyclic' and not loops:
        issues.append('cyclic specification requires a bounded loop with a stopping condition')
    if any(isinstance(n, ast.While) for n in ast.walk(tree)):
        issues.append('use a bounded for-loop rather than while')
    return dict(ok=not issues, issues=issues)


def schema_report(task):
    """Schema-first compatibility analysis of the specification against the supplied inputs,
    computed BEFORE the LLM acts. Deterministic; uses only public schemas and the manifest."""
    b, manifest = task.bundle, task.manifest
    issues, notes, graph = [], [], []
    node_ids = set(b.nodes)
    for c in b.workflow['connections']:
        dst = c['to']
        sources = c['from'] if isinstance(c['from'], list) else [c['from']]
        graph.append('%s -> %s%s' % (' + '.join(sources), dst, ' [when %s]' % c['when'] if c.get('when') else ''))
        d_head = dst.split('.')[0]
        for src in sources:
            s_head = src.split('.')[0]
            if s_head == 'input' and src.split('.', 1)[1] not in manifest:
                issues.append('connection %s -> %s: input "%s" missing from manifest' % (src, dst, src.split('.', 1)[1]))
            if s_head not in ('input',) and s_head not in node_ids:
                issues.append('unknown source node ' + s_head)
        if d_head not in ('output',) and d_head not in node_ids:
            issues.append('unknown target node ' + d_head)
        if c.get('connection_logic'):
            notes.append('%s -> %s: %s' % (' + '.join(sources), dst, c['connection_logic']))
    # Type and unit compatibility of every supplied input with the port it feeds.
    declared = manifest.get('input_units', {})
    for c in b.workflow['connections']:
        src, dst = c['from'], c['to']
        if isinstance(src, list) or not src.startswith('input.') or dst.startswith('output.'):
            continue
        key = src.split('.', 1)[1]
        node_id, parameter = dst.split('.', 1)
        record = b.nodes[node_id]
        port = b.port_for_parameter(record['id'], parameter)
        value = manifest.get(key)
        if port is None:
            notes.append('%s: no CWL port for parameter %s' % (dst, parameter))
            continue
        port_units = {k.split('.')[-1]: (k, u) for k, u in b.port_units(record['id']).items()
                      if k.startswith(port + '.')}
        if isinstance(value, dict) and value.get('component'):
            # discriminated record: restrict to the matching record type
            port_units = {k.split('.')[-1]: (k, u) for k, u in b.port_units(record['id']).items()
                          if k.startswith('%s.%sAttributes.' % (port, value['component']))}
            if parameter == 'kwargs':
                notes.append('%s: record tag component=%s maps to class_name; unpack remaining fields as keyword arguments'
                             % (dst, value['component']))
        if isinstance(value, dict):
            for field in value:
                if field in port_units:
                    full, expected = port_units[field]
                    have = declared.get('%s.%s' % (key, field), 'MW' if expected in ('MW',) else expected)
                    if have != expected:
                        factor = UNIT_FACTORS.get((have, expected))
                        issues.append('UNIT MISMATCH: input %s.%s is declared in %s but %s %s expects %s%s' % (
                            key, field, have, record['id'], full, expected,
                            '; convert with factor %g before the call' % factor if factor else ''))
                    else:
                        notes.append('units ok: %s.%s [%s] -> %s' % (key, field, expected, full))
        if isinstance(value, dict) and value.get('class') == 'File':
            notes.append('%s: File %s must be loaded (format %s) before calling %s' % (
                key, value['path'].rsplit('/', 1)[-1], value.get('format', '?').rsplit('#', 1)[-1], record['id']))
    for key, unit in declared.items():
        head = key.split('.')[0]
        if key.endswith('.*') and (unit, 'MW') in UNIT_FACTORS:
            issues.append('UNIT MISMATCH: every value of input %s is declared in %s, but the repository functions report '
                          'active power in MW; convert with factor %g before comparing' % (head, unit, UNIT_FACTORS[(unit, 'MW')]))
    conversions = _table_units(task, declared, issues)
    order = [f['id'] for f in b.workflow['functions']]
    notes.append('declared node order: ' + ' -> '.join(order))
    return dict(ok=not issues, issues=issues, conversions=conversions, notes=notes, graph=graph, structure=b.structure)


def _columns(bundle):
    path = bundle.root / 'schemas' / 'pypower-columns.json'
    if not path.is_file():
        return {}
    import json
    tables = json.loads(path.read_text())['tables']
    return {(t, c['name']): c['unit'] for t, spec in tables.items() for c in spec['columns']}


def _table_units(task, declared, issues):
    """Column-level unit analysis for PYPOWER tables (pypower-columns.json + contracts)."""
    import re
    b = task.bundle
    columns = _columns(b)
    conversions = []
    if not columns:
        return conversions
    # (a) supplied data whose declared units differ from the column convention
    for key, unit in declared.items():
        parts = key.split('.')
        if len(parts) == 3 and (parts[1], parts[2]) in columns:
            expected = columns[(parts[1], parts[2])]
            if unit != expected:
                factor = UNIT_FACTORS.get((unit, expected))
                issues.append('UNIT MISMATCH: input %s is declared in %s but PYPOWER %s[:, %s] must be in %s%s' % (
                    key, unit, parts[1], parts[2], expected,
                    '; convert the column with factor %g after loading' % factor if factor else ''))
    # (b) table columns feeding a port with a specific unit
    for c in b.workflow['connections']:
        dst = c['to']
        node, param = dst.split('.', 1) if '.' in dst else (dst, '')
        if node not in b.nodes:
            continue
        target = b.port_units(b.nodes[node]['id']).get(param)
        if not target or target == 'mixed':
            continue
        for table, col in re.findall(r'(\w+)\[:,\s*(\w+)\]', c.get('connection_logic', '')):
            have = columns.get((table, col))
            if have and have != target:
                conversions.append('%s[:, %s] is in %s but %s %s expects %s (%s)' % (
                    table, col, have, b.nodes[node]['id'], param, target,
                    'deg -> rad: multiply by pi/180' if (have, target) == ('deg', 'rad') else
                    'MW -> per unit: divide by baseMVA' if have.startswith('MW') and target == 'pu' else 'convert'))
    return conversions
