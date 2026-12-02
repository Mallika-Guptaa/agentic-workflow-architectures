"""Validate transport values and implemented scientific constraints, without executing a function."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
from contract_check import validate_values,ContractError,catalog_entry
p=argparse.ArgumentParser();p.add_argument('function');p.add_argument('job',type=Path)
p.add_argument('--direction',choices=['inputs','outputs'],default='inputs');p.add_argument('--check-files',action='store_true')
p.add_argument('--bindings',type=Path,help='JSON dimension bindings from input validation for output validation')
a=p.parse_args()
try:
    _,bound=validate_values(a.function,json.loads(a.job.read_text()),a.direction,json.loads(a.bindings.read_text()) if a.bindings else None,a.check_files)
except ContractError as exc:raise SystemExit(str(exc))
print(json.dumps({'valid':True,'dimensions':bound,'executed':False,'admission':catalog_entry(a.function)['admission']},indent=2))
