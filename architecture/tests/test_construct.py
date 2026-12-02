"""Fast offline tests for the construction framework (no model, no science execution)."""
import unittest

from construct.agents import ConstructAgent, NoToolsConstructAgent, AgentFailure, parse_calls, fenced_code
from construct.naive import compose
from construct.static import safety, candidate_check, schema_report
from construct.variants import Task


class Fake:
    identity = {}

    def __init__(self, texts):
        self.texts = list(texts)

    def __call__(self, messages, tools=None):
        return dict(text=self.texts.pop(0), input_tokens=1, output_tokens=1)


def call(name, **args):
    body = ''.join('<parameter=%s>\n%s\n</parameter>\n' % kv for kv in args.items())
    return '<tool_call>\n<function=%s>\n%s</function>\n</tool_call>' % (name, body)


class ConstructTests(unittest.TestCase):
    def test_unit_trap_flagged_only_by_schema_first_report(self):
        self.assertTrue(schema_report(Task('L1-B', 'case30', 'clean'))['ok'])
        report = schema_report(Task('L1-B', 'case30', 'unit_kw'))
        self.assertFalse(report['ok'])
        self.assertTrue(any('UNIT MISMATCH' in i and 'kW' in i for i in report['issues']))

    def test_private_canonical_inputs_stay_in_mw(self):
        t = Task('L1-B', 'case118', 'unit_kw')
        self.assertAlmostEqual(t.manifest['load_attributes']['p_set'], 1000 * t.canonical['load_attributes']['p_set'])
        self.assertNotIn('input_units', t.canonical)
        self.assertEqual(len(t.regression_inputs()), 2)

    def test_public_files_exclude_private_material(self):
        files = Task('L1-B', 'case30', 'clean').bundle.public_files()
        self.assertIn('functions.py', files)
        self.assertFalse(any('reference' in f or 'observer' in f for f in files))

    def test_safety_policy(self):
        self.assertIn('import not allowed: os', safety('import os\ndef workflow(inputs):\n    return {}\n'))
        self.assertTrue(any('eval' in i for i in safety('def workflow(inputs):\n    return eval("1")\n')))
        self.assertEqual(safety('import numpy as np\ndef workflow(inputs):\n    return {}\n'), [])

    def test_candidate_check_requires_every_node(self):
        t = Task('L1-B', 'case30', 'clean')
        bad = candidate_check('def workflow(inputs):\n    return {}\n', t)
        self.assertFalse(bad['ok'])
        self.assertTrue(candidate_check(compose(t.bundle), t)['ok'])

    def test_tool_agent_round_bound_and_fallbacks(self):
        t = Task('L1-B', 'case30', 'clean')
        files = t.bundle.public_files()
        agent = ConstructAgent(Fake([call('inspect', path='x')] * 3), files, max_rounds=3)
        with self.assertRaises(AgentFailure):
            agent.invoke(t.public_context())
        agent = ConstructAgent(Fake([call('edit', source='def workflow(inputs):\n    return {}'), 'DONE']), files)
        self.assertIn('def workflow', agent.invoke(t.public_context()))
        agent = ConstructAgent(Fake(['```python\ndef workflow(inputs):\n    return {}\n```']), files)
        self.assertIn('def workflow', agent.invoke(t.public_context()))

    def test_no_tool_agent_parses_fenced_code(self):
        t = Task('L1-B', 'case30', 'clean')
        agent = NoToolsConstructAgent(Fake(['text\n```python\ndef workflow(inputs):\n    return {}\n```']), {})
        self.assertEqual(agent.invoke(t.public_context()).strip(), 'def workflow(inputs):\n    return {}')
        with self.assertRaises(AgentFailure):
            NoToolsConstructAgent(Fake(['no code here']), {}).invoke(t.public_context())

    def test_parser_rejects_unknown_tools(self):
        with self.assertRaises(AgentFailure):
            parse_calls(call('shell', cmd='ls'))
        self.assertIsNone(fenced_code('nothing'))


if __name__ == '__main__':
    unittest.main()


import importlib.util


@unittest.skipUnless(importlib.util.find_spec('numpy'), 'needs numpy (run with runtime/science-venv)')
class ComplexTransportTest(unittest.TestCase):
    def test_records_and_native_decode_equally(self):
        import sys, numpy as np
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'construct' / 'references'))
        from transport import complex_array
        m = np.array([[1 + 2j, 0], [3j, 4]])
        recs = [[{'real': v.real, 'imag': v.imag} for v in row] for row in m]
        np.testing.assert_array_equal(complex_array(recs), m)
        np.testing.assert_array_equal(complex_array(m), m)
        np.testing.assert_array_equal(complex_array({'real': [1.0], 'imag': [2.0]}), np.array([1 + 2j]))


@unittest.skipUnless(importlib.util.find_spec('pypsa'), 'needs pypsa (run with runtime/science-venv)')
class EffectiveLoadTest(unittest.TestCase):
    def test_time_varying_p_set_overrides_static(self):
        import sys, pypsa
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'construct' / 'references'))
        from L3_B_observer import _effective
        n = pypsa.Network()
        n.set_snapshots([0])
        n.add('Bus', 'b')
        n.add('Load', 'l', bus='b', p_set=10.0, q_set=2.0)
        n.loads_t.p_set['l'] = [9.0]
        self.assertEqual(_effective(n, 'p_set'), {'l': 9.0})
        self.assertEqual(_effective(n, 'q_set'), {'l': 2.0})
