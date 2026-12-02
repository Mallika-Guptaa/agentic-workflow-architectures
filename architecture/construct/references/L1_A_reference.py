"""Private reference construction for L1-A (canonical MW inputs)."""
import json
import numpy as np
from functions import get_function


def workflow(inputs):
    with open(inputs['case']['path']) as f:
        raw = json.load(f)
    ppc = get_function('pypower.ext2int')({k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in raw.items()})
    return {'admittance_matrices': get_function('pypower.makeYbus')(ppc['baseMVA'], ppc['bus'], ppc['branch'])}
