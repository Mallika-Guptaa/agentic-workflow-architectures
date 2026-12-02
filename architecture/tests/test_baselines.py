import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_pilot import case
from pilot.agent import ScriptedAgent,NoToolsOpenAIAgent
from pilot.baselines import run,raw_execute

class BaselineTests(unittest.TestCase):
 def test_all_five_six_cases(self):
  with tempfile.TemporaryDirectory() as d:
   for label in ['B1','B2','B3','B4','B5']:
    for domain in ['climate','power']:
     for shape in ['linear','dag','cyclic']:
      c,s,data=case(domain+'_'+shape)
      with self.subTest(label=label,domain=domain,shape=shape):
       r=run(label,c,s,data,ScriptedAgent([]),d)
       self.assertTrue(r['success']);self.assertNotIn('regression',[e['stage'] for e in r['events']])
 def test_b1_never_calls_agent_or_analysis(self):
  c,s,data=case('climate_linear')
  with tempfile.TemporaryDirectory() as d,patch('pilot.baselines.static',side_effect=AssertionError),patch('pilot.baselines.execute',side_effect=AssertionError):
   self.assertTrue(run('B1',c,s,data,None,d)['success'])
 def test_b2_exactly_one_attempt(self):
  c,s,data=case('climate_linear');bad={**c,'source':c['source'].replace('values=k','wrong=k')}
  with tempfile.TemporaryDirectory() as d:
   r=run('B2',bad,s,data,ScriptedAgent([bad,c]),d)
   self.assertFalse(r['success']);self.assertEqual(r['metrics']['repairs'],0)
 def test_b3_runtime_feedback_only(self):
  c,s,data=case('climate_linear');bad={**c,'source':c['source'].replace('values=k','wrong=k')}
  with tempfile.TemporaryDirectory() as d:
   r=run('B3',bad,s,data,ScriptedAgent([bad,c]),d)
   self.assertTrue(r['success']);self.assertEqual([e['stage'] for e in r['events']],['agent','execution','agent_repair','execution'])
 def test_black_box_failure_not_fed_to_b3(self):
  c,s,data=case('climate_cyclic');bad={**c,'source':c['source'].replace('range(8)','range(1)')}
  with tempfile.TemporaryDirectory() as d:
   r=run('B3',bad,s,data,ScriptedAgent([bad,c]),d)
   self.assertTrue(r['execution_success']);self.assertFalse(r['success']);self.assertEqual(r['metrics']['repairs'],0)
 def test_b4_b5_repair_order(self):
  c,s,data=case('climate_cyclic');bad={**c,'source':c['source'].replace('range(8)','range(1)')}
  with tempfile.TemporaryDirectory() as d:
   for label in ['B4','B5']:
    r=run(label,bad,s,data,ScriptedAgent([bad,c]),d);self.assertTrue(r['success'])
    stages=[e['stage'] for e in r['events']]
    self.assertEqual(stages,(['static'] if label=='B5' else [])+['agent','execution','agent_repair','regression']+(['static_recheck'] if label=='B5' else [])+['execution'])
 def test_bounded_exhaustion_and_security(self):
  c,s,data=case('power_linear');c['source']='import os\n'+c['source']
  self.assertFalse(raw_execute(c,s,data)['ok'])
  with tempfile.TemporaryDirectory() as d:
   r=run('B3',c,s,data,ScriptedAgent([]),d,max_repairs=2)
   self.assertFalse(r['success']);self.assertEqual(r['metrics']['repairs'],2)
 def test_no_tools_adapter(self):
  from types import SimpleNamespace as N
  c,s,data=case('power_linear');requests=[]
  class Responses:
   def create(self,**kw): requests.append(kw);return N(output_text=json.dumps(c),usage=None)
  agent=NoToolsOpenAIAgent('mock',client=N(responses=Responses()))
  self.assertEqual(agent.repair(c,{'specification':s}),c)
  self.assertNotIn('tools',requests[0]);self.assertEqual(len(requests),1)
