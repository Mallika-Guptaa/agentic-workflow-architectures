"""Direct access to original selected functions. Import this before power libraries.
Original function bodies are in upstream/; function_code.txt contains verbatim inspection excerpts.
"""
import importlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CATALOG=json.loads((ROOT/'catalog.json').read_text())
for repository in CATALOG['sources']:
 package='pypsa' if repository=='PyPSA' else 'pypower'
 base=ROOT/'upstream'/repository
 if package in sys.modules and not Path(sys.modules[package].__file__).resolve().is_relative_to(base):
  raise RuntimeError('A different source is already imported; use a fresh process for each workflow bundle.')
 sys.path.insert(0,str(base))
def get_function(identifier):
 record=next((r for r in CATALOG['functions'] if r['id']==identifier),None)
 if record is None:raise KeyError(identifier)
 obj=importlib.import_module(record['module'])
 for part in record['attribute'].split('.'):obj=getattr(obj,part)
 return obj
