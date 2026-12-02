"""Private reference construction for L1-C (canonical MW inputs)."""
import json
import numpy as np
from functions import get_function
import pypsa


def workflow(inputs):
    with open(inputs['case']['path']) as f:
        raw = json.load(f)
    ppc = {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()}
    n = pypsa.Network(inputs['empty_network']['path'])
    get_function('pypsa.import_from_pypower_ppc')(n, ppc)
    get_function('pypsa.lpf')(n)
    return {'network': n}
