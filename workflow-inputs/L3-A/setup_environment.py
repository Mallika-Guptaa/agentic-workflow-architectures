"""Install pinned dependencies and source metadata from temporary copies."""
import json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if sys.prefix==sys.base_prefix:raise SystemExit('Create and activate a virtual environment first.')
subprocess.run([sys.executable,'-m','pip','install','-r',str(ROOT/'requirements.lock.txt'),'-r',str(ROOT/'requirements-cwl.lock.txt')],check=True)
with tempfile.TemporaryDirectory() as tmp:
 paths=[]
 for name in json.loads((ROOT/'catalog.json').read_text())['sources']:
  target=Path(tmp)/name;shutil.copytree(ROOT/'upstream'/name,target);paths.append(str(target))
 subprocess.run([sys.executable,'-m','pip','install','--no-deps',*paths],check=True,
  env=dict(os.environ,SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PYPSA='1.4.0'))
print('Setup complete. Import through functions.py for the preserved source trees.')
