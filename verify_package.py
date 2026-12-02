"""Verify the transfer against its frozen manifest without installing dependencies."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'MANIFEST.json').read_text())
bad=[]
for name,expected in manifest.items():
    path=ROOT/name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:bad.append(name)
if bad:
    print('Missing or modified packaged files:',*bad,sep='\n')
    print('Restore the archive. For intentional site.env edits use verify_package.py --site-config-edited.')
    if sys.argv[1:]!=['--site-config-edited'] or bad!=['hpc/site.env']:raise SystemExit(1)
print('Verified %d packaged files.'%len(manifest))
