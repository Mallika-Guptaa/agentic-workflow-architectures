"""Check the packaged files without installing dependencies or contacting a service."""
import hashlib
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'MANIFEST.json').read_text())
failures=[]
for name,expected in manifest.items():
    path=root/name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        failures.append(name)
if failures:
    print('Missing or modified packaged files:',*failures,sep='\n')
    raise SystemExit(1)
print(f'Verified {len(manifest)} packaged files. Extra locally generated files are ignored.')
