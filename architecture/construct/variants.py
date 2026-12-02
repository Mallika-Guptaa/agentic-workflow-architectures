"""Task instances = (bundle, network case, input variant).

Variants change the supplied INPUT DATA/metadata only, never the code given to the agent,
so every task remains a construction task. Each variant declares its conventions publicly
(e.g. ``input_units``); the canonical MW manifest used by the private reference is kept
separate and never shown to the agent.

Hours: bundles ship inputs prepared for 2019-01-01T00:00Z. Following the bundle README, another
hour is prepared by scaling PD, QD and scheduled PG by demand(t)/demand(t0). L3-A uses the 2019
peak-demand hour so that the branch-limit feedback loop is actually exercised.
"""
import copy
import csv
import json
from pathlib import Path

from .bundle import Bundle, ROOT

NETWORKS = ('case30', 'case118')
VARIANTS = ('clean', 'unit_kw')
PREPARED = ROOT / 'runtime' / 'prepared'
FIRST_HOUR = '2019-01-01T00:00:00Z'
PEAK_HOUR = '2019-02-07T10:00:00Z'      # 2019 maximum of DE_load_actual_entsoe_transparency
ALT_HIGH_HOUR = '2019-01-24T10:00:00Z'  # high-demand regression hour on a different day

# Per-bundle definition of which supplied fields a unit trap rescales.
#   'object.field'        -> a field of a manifest record (PyPSA bundles)
#   'file.table.COLUMN'   -> a column of a PYPOWER case table inside a File input
UNIT_TRAPS = {
    'L1-A': {'case.bus.GS': ('kW_at_1pu', 1000.0), 'case.bus.BS': ('kvar_at_1pu', 1000.0)},
    'L1-C': {'case.bus.PD': ('kW', 1000.0), 'case.bus.QD': ('kvar', 1000.0)},
    'L1-B': {'load_attributes.p_set': ('kW', 1000.0), 'load_attributes.q_set': ('kvar', 1000.0)},
    'L3-B': {'flow_limits.*': ('kW', 1000.0)},
    'L3-C': {'case.bus.PD': ('kW', 1000.0), 'case.bus.QD': ('kvar', 1000.0)},
    'L2-B': {'case.bus.PD': ('kW', 1000.0), 'case.bus.QD': ('kvar', 1000.0)},
    'L2-A': {'case.bus.PD': ('kW', 1000.0), 'case.bus.QD': ('kvar', 1000.0)},
    'L3-A': {'case.bus.PD': ('kW', 1000.0), 'case.bus.QD': ('kvar', 1000.0)},
}
BUNDLE_NETWORKS = {'L3-A': ('case30',), 'L3-B': ('case30',), 'L3-C': ('case30',)}
BUNDLE_VARIANTS = {'L2-C': ('clean',)}   # a shared data-unit error cannot change an inter-library comparison
# Scenario settings (bundle README: starter values). L3-C: at 0.5 MW the AC-vs-linear flow gap never
# closes on case30 (minimum 0.69 MW), so the loop could only end in bounded failure.
SCENARIO = {'L3-C': {'comparison_tolerances': {'max_branch_active_flow_difference_MW': 0.7}}}
OUTPUT_NOTES = {k: 'Output contract: output.comparison is a dict with keys max_bus_angle_difference_rad (float), '
                   'max_branch_active_flow_difference_MW (float) - the maximum absolute differences between the two '
                   'results after aligning identities, orientation, units and reference angles - and within_tolerance '
                   '(bool, both maxima within comparison_tolerances).' for k in ('L2-C', 'L3-C')}   # case118 limits are placeholder ratings that never bind
BUNDLE_HOUR = {'L3-A': PEAK_HOUR, 'L3-B': PEAK_HOUR}
PPC_COLUMNS = {('bus', 'PD'): 2, ('bus', 'QD'): 3, ('bus', 'GS'): 4, ('bus', 'BS'): 5, ('gen', 'PG'): 1}


def _demand():
    path = Bundle('L1-B').root / 'dataset input' / 'demand_2019.csv'
    with path.open() as f:
        return {r['utc_timestamp']: float(r['DE_load_actual_entsoe_transparency']) for r in csv.DictReader(f)}


def _resolve_files(bundle, value):
    if isinstance(value, dict):
        if value.get('class') == 'File':
            rel = value.get('path') or value.get('location')
            out = dict(value)
            out.pop('location', None)
            out['path'] = str((bundle.root / rel).resolve())
            return out
        return {k: _resolve_files(bundle, v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_files(bundle, v) for v in value]
    return value


def _rewrite_case(src, dst, factors):
    """Write a copy of a PYPOWER JSON case with selected columns multiplied."""
    dst = Path(dst)
    if not dst.is_file():
        raw = json.loads(Path(src).read_text())
        for (table, column), factor in factors.items():
            col = PPC_COLUMNS[(table, column)]
            for row in raw[table]:
                row[col] = row[col] * factor
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_suffix('.tmp')
        tmp.write_text(json.dumps(raw))
        tmp.replace(dst)
    return str(dst)


def _rewrite_network(src, dst, ratio):
    """PyPSA NetCDF copy with load p_set/q_set and generator p_set scaled (bundle README mapping)."""
    import subprocess
    from .executor import SCIENCE_PYTHON
    dst = Path(dst)
    if not dst.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.stem + '.tmp.nc')
        script = ('import sys,logging;logging.disable(50);import pypsa;n=pypsa.Network(sys.argv[1]);r=float(sys.argv[3]);'
                  'n.loads.p_set*=r;n.loads.q_set*=r;n.generators.p_set*=r;n.export_to_netcdf(sys.argv[2])')
        subprocess.run([str(SCIENCE_PYTHON), '-W', 'ignore', '-c', script, str(src), str(tmp), repr(ratio)],
                       check=True, capture_output=True)
        tmp.replace(dst)
    return str(dst)


def base_manifest(bundle, network, hour=FIRST_HOUR):
    manifest = json.loads((bundle.root / 'dataset input' / ('inputs.%s.json' % network)).read_text())
    manifest = _resolve_files(bundle, manifest)
    for key, override in SCENARIO.get(bundle.id, {}).items():
        manifest[key] = dict(manifest[key], **override)
    if hour != FIRST_HOUR:
        demand = _demand()
        ratio = demand[hour] / demand[FIRST_HOUR]
        if 'case' in manifest:
            src = manifest['case']['path']
            dst = PREPARED / bundle.id / ('%s__%s.json' % (network, hour.replace(':', '')))
            manifest['case']['path'] = _rewrite_case(src, dst, {('bus', 'PD'): ratio, ('bus', 'QD'): ratio,
                                                                ('gen', 'PG'): ratio})
        elif manifest.get('network', {}).get('path', '').endswith('.nc'):
            dst = PREPARED / bundle.id / ('%s__%s.nc' % (network, hour.replace(':', '')))
            manifest['network']['path'] = _rewrite_network(manifest['network']['path'], dst, ratio)
            manifest['snapshots'] = [hour]
        else:
            raise ValueError('hour re-preparation not supported for this input')
    return manifest


def _scale_loads(bundle, network, manifest, scale, tag):
    """Alternate regression input: rescale demand fields by `scale` (canonical units)."""
    for dotted in UNIT_TRAPS.get(bundle.id, {}):
        parts = dotted.split('.')
        if len(parts) == 2 and parts[1] != '*':
            manifest[parts[0]][parts[1]] *= scale
    if 'case' in manifest:
        dst = PREPARED / bundle.id / ('%s__%s__x%s.json' % (network, tag, scale))
        manifest['case']['path'] = _rewrite_case(manifest['case']['path'], dst,
                                                 {('bus', 'PD'): scale, ('bus', 'QD'): scale})
    return manifest


def make(bundle, network, variant, hour=None, load_scale=1.0):
    """Return (public_manifest, public_notes, canonical_manifest)."""
    hour = hour or BUNDLE_HOUR.get(bundle.id, FIRST_HOUR)
    canonical = base_manifest(bundle, network, hour)
    if load_scale != 1.0:
        canonical = _scale_loads(bundle, network, canonical, load_scale, hour.replace(':', ''))
    public = copy.deepcopy(canonical)
    notes = ['All power quantities are in MW / Mvar unless input_units says otherwise.',
             'File entries carry an absolute "path".']
    if 'case' in public:
        notes.append('PYPOWER case files are JSON objects whose numerical tables (bus, gen, branch, '
                     'gencost, areas) must be converted to float NumPy arrays before calling PYPOWER.')
    if hour != FIRST_HOUR:
        notes.append('Demand scenario hour: %s.' % hour)
    if bundle.id in OUTPUT_NOTES:
        notes.append(OUTPUT_NOTES[bundle.id])
    if variant == 'unit_kw':
        traps = UNIT_TRAPS.get(bundle.id)
        if not traps:
            raise ValueError('no unit trap defined for ' + bundle.id)
        public['input_units'] = {}
        file_factors = {}
        for dotted, (unit, factor) in traps.items():
            parts = dotted.split('.')
            if len(parts) == 2 and parts[1] == '*':
                public[parts[0]] = {k: v * factor for k, v in public[parts[0]].items()}
            elif len(parts) == 2:
                public[parts[0]][parts[1]] *= factor
            else:
                file_factors[(parts[1], parts[2])] = factor
            public['input_units'][dotted] = unit
        if file_factors:
            src = public['case']['path']
            dst = Path(src).with_name(Path(src).stem + '__kW.json')
            if not str(dst).startswith(str(PREPARED)):
                dst = PREPARED / bundle.id / dst.name
            public['case']['path'] = _rewrite_case(src, dst, file_factors)
        notes[0] = ('Quantities listed in input_units use those units (as delivered by the data provider); '
                    'all other power quantities are in MW / Mvar.')
    elif variant != 'clean':
        raise ValueError('unknown variant ' + variant)
    return public, notes, canonical


def networks_for(workflow_id):
    return BUNDLE_NETWORKS.get(workflow_id, NETWORKS)


class Task:
    def __init__(self, workflow_id, network, variant):
        if network not in networks_for(workflow_id) or variant not in BUNDLE_VARIANTS.get(workflow_id, VARIANTS):
            raise ValueError('unsupported network or variant for %s' % workflow_id)
        self.bundle = Bundle(workflow_id)
        self.network, self.variant = network, variant
        self.id = '%s__%s__%s' % (workflow_id, network, variant)
        self.manifest, self.notes, self.canonical = make(self.bundle, network, variant)

    def regression_inputs(self):
        """Private alternate inputs with the same conventions: (public, canonical) pairs."""
        b = self.bundle
        nets = networks_for(b.id)
        out = []
        other = [n for n in nets if n != self.network]
        if other:
            out.append(make(b, other[0], self.variant)[::2])
        if b.id in BUNDLE_HOUR:
            out.append(make(b, self.network, self.variant, hour=FIRST_HOUR)[::2])
            out.append(make(b, self.network, self.variant, hour=ALT_HIGH_HOUR)[::2])
        else:
            out.append(make(b, self.network, self.variant, load_scale=0.9)[::2])
        return out

    def public_context(self):
        return dict(workflow=self.bundle.workflow, inputs=self.manifest, input_notes=self.notes,
                    interfaces=self.bundle.interface_summary(), function_code=self.bundle.function_code)
