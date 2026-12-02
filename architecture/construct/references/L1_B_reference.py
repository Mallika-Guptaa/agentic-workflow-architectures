"""Private reference construction for L1-B; receives the CANONICAL (MW) manifest."""
from functions import get_function
import pypsa


def workflow(inputs):
    n = pypsa.Network(inputs['network']['path'])
    get_function('pypsa.set_snapshots')(n, list(inputs['snapshots']))
    attrs = dict(inputs['load_attributes'])
    class_name = attrs.pop('component')
    get_function('pypsa.add')(n, class_name, inputs['load_name'], **attrs)
    get_function('pypsa.lpf')(n)
    return {'network': n}
