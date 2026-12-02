import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dc_independent as D  # noqa: E402
from L1_B_observer import observe as network_observe  # noqa: E402


def observe(outputs, inputs):
    obs = network_observe(outputs, inputs)
    case = D.load_case(inputs['case']['path'])
    m = D.model(case)
    va = D.solve(m)
    names = [str(int(b)) for b in case['bus'][:, 0]]
    obs['independent'] = dict(angles={n: float(v - va[m['ref']]) for n, v in zip(names, va)},
                              total_pd=float(case['bus'][:, 2].sum()))
    return obs
