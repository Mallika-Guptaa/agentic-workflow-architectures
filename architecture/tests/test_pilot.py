import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from pilot import science
from pilot.agent import RepositoryTools, ScriptedAgent, OpenAIAgent
from pilot.contracts import REGISTRY, validate_registry
from pilot.connectors import prepare
from pilot.engine import run, static
from pilot.evaluator import execute, reference
from pilot.faults import inject
from pilot.memory import Memory, digest
ROOT=Path(__file__).resolve().parents[1]

def case(name):
    spec=json.loads((ROOT/'examples'/f'{name}.json').read_text())
    c={'source':(ROOT/'examples'/f'{name}.py').read_text(),'connectors':[]}
    data=json.loads((ROOT/'fixtures'/f"{spec['domain']}.json").read_text())['values']
    return c,spec,data

class FunctionTests(unittest.TestCase):
    def test_individually_tested_functions(self):
        tests={
            'temperatures':({'data':[1,2,3]},[1,2,3]),'loads':({'data':[1,2]},[1,2]),
            'to_kelvin':({'values':[0,10,20]},[273.15,283.15,293.15]),
            'kw_to_mw':({'values':[1000,2000]},[1,2]),
            'mean_temperature':({'values':[280,290,300]},290),
            'minimum':({'values':[280,290,300]},280),'maximum':({'values':[280,290,300]},300),
            'spread':({'low':280,'high':300},20),'cool':({'values':[275.15,277.15,279.15]},[274.15,275.15,276.15]),
            'below':({'values':[270,280,279]},True),'total':({'values':[1,2]},3),
            'dc_flow':({'values':[3,0]},[-.2,-.1]),
            'power_summary':({'demand':3,'angles':[-.2,-.1]},[3,-.2,-.1]),
            'shed':({'values':[10,20]},[8,16]),'adequate':({'values':[.5,1]},True)}
        self.assertEqual(set(tests),set(REGISTRY)); validate_registry()
        for name,(args,expected) in tests.items():
            with self.subTest(name=name): self.assertEqual(getattr(science,name)(**args),expected)

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name); self.mem=Memory(self.path/'memory.sqlite')
    def tearDown(self): self.mem.close(); self.tmp.cleanup()
    def run_case(self,c,s,d,agent,**kw): return run(c,s,d,agent,self.mem,self.path/'runs',**kw)
    def test_six_structures_execute(self):
        for domain in ['power','climate']:
            for structure in ['linear','dag','cyclic']:
                with self.subTest(domain=domain,structure=structure):
                    c,s,d=case(domain+'_'+structure)
                    self.assertTrue(static(c,s)['ok'],static(c,s))
                    r=execute(c,s,d); self.assertTrue(r['ok'],r)
                    self.assertTrue(r['trace']); self.assertLessEqual(r['iterations'],8)
    def test_all_applicable_faults(self):
        count=0
        for domain in ['power','climate']:
            for structure in ['linear','dag','cyclic']:
                c,s,d=case(domain+'_'+structure)
                faults=['type','shape','argument','units']+(['semantic','branch'] if structure=='dag' else [])+(['loop'] if structure=='cyclic' else [])
                for f in faults:
                    with self.subTest(domain=domain,structure=structure,flaw=f):
                        bad={**c,'source':inject(c['source'],f,domain,structure)}
                        if f=='loop':
                            self.assertTrue(static(bad,s)['ok']); self.assertFalse(execute(bad,s,d)['ok'])
                            agent=ScriptedAgent([bad,c])
                        else:
                            self.assertFalse(static(bad,s)['ok']); agent=ScriptedAgent([c])
                        r=self.run_case(bad,s,d,agent); self.assertTrue(r['success']); count+=1
        self.assertEqual(count,30)
    def test_exact_failure_repair_order(self):
        c,s,d=case('climate_cyclic'); bad={**c,'source':c['source'].replace('range(8)','range(1)')}
        r=self.run_case(bad,s,d,ScriptedAgent([bad,c]))
        self.assertEqual([e['stage'] for e in r['events']],['static','agent','execution','agent_repair','regression','static_recheck','execution'])
    def test_no_regression_after_success_or_initial_static_repair(self):
        c,s,d=case('power_linear'); bad={**c,'source':c['source'].replace('values=m','values=p')}
        r=self.run_case(bad,s,d,ScriptedAgent([c]))
        self.assertTrue(r['success']); self.assertNotIn('regression',[e['stage'] for e in r['events']])
    def test_retry_exhaustion(self):
        c,s,d=case('power_cyclic'); c['source']=c['source'].replace('range(8)','range(1)')
        r=self.run_case(c,s,d,ScriptedAgent([]),max_repairs=2)
        self.assertFalse(r['success']); self.assertEqual(r['metrics']['repairs'],2)
        self.assertEqual(sum(e['stage']=='regression' for e in r['events']),2)
    def test_zero_repairs(self):
        c,s,d=case('power_cyclic'); c['source']=c['source'].replace('range(8)','range(1)')
        r=self.run_case(c,s,d,ScriptedAgent([]),max_repairs=0)
        self.assertFalse(r['success']); self.assertEqual(r['metrics']['repairs'],0)
    def test_memory_revalidation_and_version_invalidation(self):
        c,s,d=case('power_linear')
        first=self.run_case(c,s,d,ScriptedAgent([])); second=self.run_case(c,s,d,ScriptedAgent([]))
        self.assertEqual(second['metrics']['memory_revalidated'],1)
        changed={**s,'description':s['description']+' v2'}
        third=self.run_case(c,changed,d,ScriptedAgent([])); self.assertEqual(third['metrics']['memory_hits'],0)
        self.assertNotEqual(first['identity'],third['identity'])
    def test_memory_tampering(self):
        c,s,d=case('power_linear'); self.run_case(c,s,d,ScriptedAgent([]))
        self.mem.db.execute("UPDATE artifacts SET candidate='{}'"); self.mem.db.commit()
        self.assertEqual(self.run_case(c,s,d,ScriptedAgent([]))['metrics']['memory_hits'],0)
    def test_memory_rejects_plausible_but_wrong_candidate(self):
        c,s,d=case('power_linear'); r=self.run_case(c,s,d,ScriptedAgent([]))
        bad={**c,'source':c['source'].replace('result = dc_flow(values=m)','m = shed(values=m)\nresult = dc_flow(values=m)')}
        self.mem.put(r['identity'],bad,{'validated':True})
        r=self.run_case(c,s,d,ScriptedAgent([]))
        checks=[e['ok'] for e in r['events'] if e['stage']=='memory_revalidation']
        self.assertIn(False,checks); self.assertTrue(r['success'])
    def test_private_repository_boundaries(self):
        c,_,_=case('power_linear'); repo=RepositoryTools(c)
        for path in ['evaluator.py','../.env','/etc/passwd','tests/test_pilot.py','memory.sqlite']:
            self.assertIn('denied',repo.call('inspect',{'path':path}))
        self.assertTrue(repo.call('search',{'query':'dc_flow'}))
        self.assertEqual(repo.call('search',{'query':'private_inputs'}),[])
    def test_reject_arbitrary_execution(self):
        c,s,d=case('climate_linear')
        for snippet in ['import os','open("/tmp/x", "w")','x = data.__class__','while True:\n    pass','x = __import__("os")','x = [1]*999999999','for i in range(999999):\n    x = temperatures(data=data)', 'def f():\n    pass']:
            with self.subTest(snippet=snippet): self.assertFalse(static({**c,'source':snippet+'\n'+c['source']},s)['ok'])
    def test_generated_connector(self):
        c,s,d=case('climate_linear')
        c['source']=c['source'].replace('to_kelvin','kelvin_connector')
        c['connectors']=[dict(name='kelvin_connector',from_unit='degC',to_unit='K',scale=1,offset=273.15)]
        self.assertTrue(static(c,s)['ok']); self.assertTrue(execute(c,s,d)['ok'])
        c['connectors'][0]['offset']=270
        self.assertTrue(static(c,s)['ok']); r=execute(c,s,d)
        self.assertTrue(r['white_box']); self.assertFalse(r['black_box'])
        self.assertNotIn('293.15',json.dumps(r['feedback']))
    def test_semantic_connector_forbidden(self):
        with self.assertRaises(ValueError): prepare([dict(name='lie',from_unit='degC',to_unit='MW',scale=1,offset=0)])
    def test_immutable_files_and_evidence(self):
        from pilot.engine import code_identity
        before=code_identity(); c,s,d=case('power_linear')
        r=self.run_case(c,s,d,ScriptedAgent([]))
        self.assertEqual(before,code_identity())
        saved=json.loads((self.path/'runs'/f"{r['run_id']}.json").read_text())
        self.assertEqual(saved['candidates'][0]['hash'],digest(c))
        self.assertIn('fixture_hash',saved['provenance'])
    def test_live_adapter_mock(self):
        c,s,d=case('climate_linear'); received=[]
        outputs=[NS(output=[NS(type='function_call',name='inspect',arguments='{"path":"science.py"}',call_id='a')],usage=NS(input_tokens=2,output_tokens=3)),
                 NS(output=[NS(type='function_call',name='edit',arguments=json.dumps(c),call_id='b')],usage=None),
                 NS(output=[],usage=None)]
        class Responses:
            def create(self,**kw): received.append(copy.deepcopy(kw)); return outputs.pop(0)
        agent=OpenAIAgent('mock',client=NS(responses=Responses()))
        result=agent.repair(c,{'specification':s})
        self.assertEqual(result,c); self.assertEqual(agent.usage['requests'],3)
        self.assertFalse(received[0]['store'])
        self.assertNotIn('private_inputs',str(received))
    def test_regression_failure_prevents_rerun(self):
        c,s,d=case('climate_cyclic'); bad={**c,'source':c['source'].replace('range(8)','range(1)')}
        r=self.run_case(bad,s,d,ScriptedAgent([bad,bad]),max_repairs=1)
        self.assertFalse(r['success']); self.assertEqual(r['metrics']['executions'],1)

if __name__=='__main__': unittest.main()
