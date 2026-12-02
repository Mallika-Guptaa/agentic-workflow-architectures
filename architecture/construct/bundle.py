"""Read-only view of one finalized workflow bundle (workflow-inputs/L*-*)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUNDLES = ROOT / 'workflow-inputs'


class Bundle:
    def __init__(self, workflow_id):
        self.id = workflow_id
        self.root = BUNDLES / workflow_id
        if not (self.root / 'workflow.json').is_file():
            raise FileNotFoundError(workflow_id)
        self.workflow = json.loads((self.root / 'workflow.json').read_text())
        self.catalog = json.loads((self.root / 'catalog.json').read_text())
        self.function_code = (self.root / 'function_code.txt').read_text()
        self.structure = self.workflow['structure']
        # workflow node id -> catalog record
        by_name = {r['module'] + '.' + r['attribute']: r for r in self.catalog['functions']}
        self.nodes = {}
        for f in self.workflow['functions']:
            record = by_name.get(f['function'])
            if record is None:
                raise KeyError('catalog lacks ' + f['function'])
            self.nodes[f['id']] = record
        self.cwl = {r['id']: json.loads((self.root / r['cwl_document']).read_text()) for r in self.catalog['functions']}
        self.contracts = {r['id']: json.loads((self.root / r['scientific_contract']).read_text()) for r in self.catalog['functions']}

    # ---- schema helpers -------------------------------------------------
    def resolve_pointer(self, catalog_id, pointer):
        """'/inputs/attributes/type/3/fields/2' -> 'attributes.LoadAttributes.p_set'."""
        node = self.cwl[catalog_id]
        names = []
        parts = [p for p in pointer.split('/') if p]
        for i, part in enumerate(parts):
            node = node[int(part)] if isinstance(node, list) else node[part]
            if i == 1:
                names.append(part)  # port name
            elif isinstance(node, dict) and 'name' in node and part.isdigit():
                names.append(node['name'])
        return '.'.join(names)

    def port_units(self, catalog_id):
        units = {}
        for pointer, value in self.contracts[catalog_id].get('units_and_base', {}).items():
            try:
                units[self.resolve_pointer(catalog_id, pointer)] = value.get('unit')
            except (KeyError, IndexError, ValueError):
                continue
        return units

    def port_for_parameter(self, catalog_id, parameter):
        """Map a workflow.json parameter (self, n, kwargs, name ...) to its CWL port name."""
        cwl_inputs = self.cwl[catalog_id].get('inputs', {})
        if parameter in cwl_inputs:
            return parameter
        mapping = self.nodes_by_catalog(catalog_id).get('interface_profile', {}).get('argument_mapping', {}) or {}
        for port, text in mapping.items():
            if text == parameter or text.startswith(parameter + ' ') or (parameter == 'kwargs' and '**kwargs' in text):
                return port
        return None

    def nodes_by_catalog(self, catalog_id):
        return next(r for r in self.catalog['functions'] if r['id'] == catalog_id)

    def interface_summary(self):
        """Compact public description of every selected function's interface and contract."""
        out = []
        for node_id, record in self.nodes.items():
            cid = record['id']
            cwl = self.cwl[cid]
            contract = self.contracts[cid]
            ports = []
            for name, spec in cwl.get('inputs', {}).items():
                ports.append('  in  %s: %s' % (name, _type_text(spec.get('type'))))
            for name, spec in cwl.get('outputs', {}).items():
                ports.append('  out %s: %s' % (name, _type_text(spec.get('type'))))
            units = self.port_units(cid)
            cond = contract.get('scientific_conditions', {})
            text = ['%s  (node "%s", get_function("%s"))' % (record['module'] + '.' + record['attribute'], node_id, cid),
                    '  signature: ' + record['signature'],
                    '  argument mapping: ' + json.dumps(record.get('interface_profile', {}).get('argument_mapping', {}))]
            text += ports
            if units:
                text.append('  units: ' + ', '.join('%s [%s]' % kv for kv in units.items()))
            for key in ('before', 'after'):
                if cond.get(key):
                    text.append('  %s: %s' % (key, '; '.join(cond[key])))
            req = contract.get('required_network_state', {})
            if req.get('handling'):
                text.append('  state handling: ' + req['handling'])
            out.append('\n'.join(text))
        return '\n\n'.join(out)

    def public_files(self):
        """Files an agent may inspect: bundle metadata, schemas and the selected original sources."""
        files = {}
        for rel in ('workflow.json', 'catalog.json', 'functions.py', 'function_code.txt', 'README.md', 'dataset input/README.md'):
            if (self.root / rel).is_file():
                files[rel] = (self.root / rel).read_text()
        for path in sorted((self.root / 'schemas').rglob('*.json')) + sorted((self.root / 'schemas').rglob('*.cwl')):
            files[str(path.relative_to(self.root))] = path.read_text()
        for record in self.catalog['functions']:
            rel = 'upstream/%s/%s' % (record['repository'], record['source_path'])
            if (self.root / rel).is_file():
                files[rel] = (self.root / rel).read_text()
        return files

    def source_integrity(self):
        """Verify that the selected original source files still match their catalog hashes."""
        import hashlib
        bad = []
        for record in self.catalog['functions']:
            path = self.root / 'upstream' / record['repository'] / record['source_path']
            if hashlib.sha256(path.read_bytes()).hexdigest() != record['source_sha256']:
                bad.append(record['id'])
        return bad


def _type_text(t):
    if isinstance(t, str):
        return t
    if isinstance(t, list):
        return ' | '.join(_type_text(x) for x in t)
    if isinstance(t, dict):
        if t.get('type') == 'record':
            return '%s{%s}' % (t.get('name', 'record'), ', '.join(
                '%s:%s' % (f['name'], _type_text(f['type'])) for f in t.get('fields', [])))
        if t.get('type') == 'enum':
            return 'enum[%s]' % ','.join(t.get('symbols', []))
        if t.get('type') == 'array':
            return 'array<%s>' % _type_text(t.get('items'))
        return str(t.get('type'))
    return str(t)
