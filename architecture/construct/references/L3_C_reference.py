"""Private reference construction for L3-C."""
import json, os, sys
from functions import get_function
import pypsa
from pypower.ppoption import ppoption
sys.path.insert(0, os.environ.get('CONSTRUCT_REFERENCES', ''))
from compare_common import load, copy_case, compare, PD, QD  # noqa: E402


def workflow(inputs):
    original = load(inputs['case']['path'])
    with open(inputs['ac_options']['path']) as f:
        opt = ppoption(**json.load(f))
    policy, tol = inputs['trial_policy'], inputs['comparison_tolerances']
    scale, result = policy['initial_scale'], None
    for _ in range(int(policy['max_iterations']) + 1):
        trial = copy_case(original)
        trial['bus'][:, PD] *= scale
        trial['bus'][:, QD] *= scale
        results, success = get_function('pypower.runpf')(copy_case(trial), opt)
        n = pypsa.Network(inputs['empty_network']['path'])
        get_function('pypsa.import_from_pypower_ppc')(n, copy_case(trial))
        get_function('pypsa.lpf')(n)
        result = compare(results, n, tol)
        if success and result['within_tolerance']:
            return {'comparison': result}
        scale *= policy['reduction_factor']
        if scale < policy['minimum_scale']:
            break
    return {'comparison': result, 'status': 'bounded failure'}
