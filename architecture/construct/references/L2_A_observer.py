import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dc_observer_common import observe as _observe  # noqa: E402


def observe(outputs, inputs):
    return _observe(outputs, inputs, cyclic=False)
