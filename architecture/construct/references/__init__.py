"""PRIVATE evaluator material. Never exposed to agents (not in Bundle.public_files)."""
import importlib
from pathlib import Path
HERE = Path(__file__).resolve().parent

def load(workflow_id):
    name = workflow_id.replace('-', '_')
    module = importlib.import_module('construct.references.' + name)
    return dict(module=module, reference=HERE / (name + '_reference.py'), observer=HERE / (name + '_observer.py'))
