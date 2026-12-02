"""Private reference construction for L2-C."""
import json, os, sys
from functions import get_function
import pypsa
from pypower.ppoption import ppoption
sys.path.insert(0, os.environ.get('CONSTRUCT_REFERENCES', ''))
from compare_common import load, copy_case, compare  # noqa: E402


def workflow(inputs):
    case = load(inputs['case']['path'])
    with open(inputs['dc_options']['path']) as f:
        opt = ppoption(**json.load(f))
    results, success = get_function('pypower.runpf')(copy_case(case), opt)
    n = pypsa.Network(inputs['empty_network']['path'])
    get_function('pypsa.import_from_pypower_ppc')(n, copy_case(case))
    get_function('pypsa.lpf')(n)
    return {'comparison': compare(results, n, inputs['comparison_tolerances'])}
