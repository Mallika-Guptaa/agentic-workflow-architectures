"""Check input-bundle integrity, function/schema mapping, and optional imports."""
import argparse,ast,hashlib,json,inspect,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--import-functions',action='store_true');p.add_argument('--check-inputs',action='store_true');a=p.parse_args()
manifest=json.loads((ROOT/'MANIFEST.json').read_text())
for name,h in manifest.items():
 path=ROOT/name
 assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==h,name
catalog=json.loads((ROOT/'catalog.json').read_text());workflow=json.loads((ROOT/'workflow.json').read_text())
assert len(catalog['functions'])==len(workflow['functions'])
for record,node in zip(catalog['functions'],workflow['functions']):
 assert record['module']+'.'+record['attribute']==node['function']
 path=ROOT/node['file'];lines=path.read_text().splitlines(keepends=True)
 assert hashlib.sha256(path.read_bytes()).hexdigest()==record['source_sha256']
 assert hashlib.sha256(''.join(lines[record['definition_line']-1:record['end_line']]).encode()).hexdigest()==record['function_sha256']
 tree=ast.parse(path.read_text())
 assert any(isinstance(x,ast.FunctionDef) and x.lineno==node['line'] and x.name==node['definition'].split('.')[-1] for x in ast.walk(tree))
 for key in ['cwl_document','scientific_contract']:assert (ROOT/record[key]).is_file()
 cwl=json.loads((ROOT/record['cwl_document']).read_text())
 assert cwl['class']=='Operation' and 'pfc:' not in json.dumps(cwl)
# All explicitly referenced external inputs exist in the input manifest.
inputs=json.loads((ROOT/'inputs.json').read_text())
for edge in workflow['connections']:
 endpoints=edge['from'] if isinstance(edge['from'],list) else [edge['from']]
 for endpoint in endpoints:
  if endpoint.startswith('input.'):assert endpoint.split('.')[1] in inputs,endpoint
if a.check_inputs:
 from jsonschema import Draft202012Validator
 import sys
 sys.path.insert(0,str(ROOT))
 from contract_check import NS
 for value in inputs.values():
  if isinstance(value,dict) and value.get('class')=='File':
   path=ROOT/value['location'];assert path.is_file()
   kind=value['format']
   schema='pypower-case' if kind==NS+'PPC_external' else 'pypower-options' if kind==NS+'PYPOWEROptionsJSON' else None
   if schema:
    definition=json.loads((ROOT/'schemas/payloads'/(schema+'.schema.json')).read_text())
    Draft202012Validator(definition).validate(json.loads(path.read_text()))
if a.import_functions:
 spec=importlib.util.spec_from_file_location('bundle_functions',ROOT/'functions.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 for record in catalog['functions']:
  fn=module.get_function(record['id'])
  assert str(inspect.signature(fn))==record['signature']
  assert Path(inspect.getsourcefile(fn)).resolve()==(ROOT/'upstream'/record['repository']/record['source_path']).resolve()
if a.import_functions and a.check_inputs and 'PyPSA' in catalog['sources']:
 import pypsa
 for value in inputs.values():
  if isinstance(value,dict) and value.get('format')=='https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF':
   loaded=pypsa.Network(ROOT/value['location'])
   assert len(loaded.snapshots)>0
print('Verified',workflow['workflow_id'],len(catalog['functions']),'selected functions;',len(manifest),'files')
