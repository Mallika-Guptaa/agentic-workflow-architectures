import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pilot.qwen_model import ModelStore, LocalGenerator
from pilot.qwen_agent import QwenAgent, NoToolsQwenAgent, parse_calls, clean_output
from pilot.engine import run
from pilot.memory import Memory

ROOT=Path(__file__).resolve().parents[1]
def edit(c):
    return '<tool_call><function=edit><parameter=source>\n'+c['source']+'\n</parameter><parameter=connectors>\n'+json.dumps(c['connectors'])+'\n</parameter></function></tool_call>'
class FakeGenerator:
    identity={'model':'MOCK-not-live','revision':'mock'}
    def __init__(self,texts):self.texts=iter(texts);self.calls=[]
    def __call__(self,messages,tools=None):
        self.calls.append((messages.copy(),tools))
        return dict(text=next(self.texts),input_tokens=10,output_tokens=5)

class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.payload=b'not-real-weights'
        self.lock=dict(model_id='Qwen/test',revision='abc',files=[dict(path='model.safetensors',size=len(self.payload),algorithm='sha256',digest=hashlib.sha256(self.payload).hexdigest())])
        self.store=ModelStore(self.tmp.name,self.lock)
    def tearDown(self):self.tmp.cleanup()
    def test_pinned_download_cache(self):
        calls=[]
        def dl(**kw):
            calls.append(kw);(Path(kw['local_dir'])/'model.safetensors').write_bytes(self.payload)
        folder=self.store.ensure(dl)
        self.assertEqual(self.store.ensure(lambda **kw:self.fail('cached download')),folder)
        self.assertEqual(calls[0]['revision'],'abc');self.assertFalse(calls[0]['token'])
    def test_disk_failure_before_download(self):
        with patch('pilot.qwen_model.shutil.disk_usage',return_value=SimpleNamespace(free=1)):
            with self.assertRaisesRegex(RuntimeError,'Insufficient'):
                self.store.ensure(lambda **kw:self.fail('download despite insufficient disk'))
    def test_hash_mismatch(self):
        def dl(**kw):(Path(kw['local_dir'])/'model.safetensors').write_bytes(b'x'*len(self.payload))
        with self.assertRaisesRegex(RuntimeError,'hash verification'):self.store.ensure(dl)
    def test_paths_and_symlinks(self):
        with self.assertRaises(ValueError):ModelStore(self.tmp.name,{**self.lock,'files':[{**self.lock['files'][0],'path':'../bad'}]})
        self.store.folder.mkdir();target=Path(self.tmp.name)/'other';target.write_bytes(self.payload)
        (self.store.folder/'model.safetensors').symlink_to(target)
        self.assertFalse(self.store.valid(self.lock['files'][0]))
    def test_git_blob_hash(self):
        f=self.lock['files'][0]
        f.update(algorithm='git-blob-sha1',digest=hashlib.sha1(b'blob '+str(len(self.payload)).encode()+b'\0'+self.payload).hexdigest())
        self.store.folder.mkdir();(self.store.folder/f['path']).write_bytes(self.payload)
        self.assertTrue(self.store.valid(f))
    def test_real_lock(self):
        store=ModelStore(self.tmp.name)
        self.assertEqual(store.lock['model_id'],'Qwen/Qwen3.8-27B');self.assertEqual(len(store.lock['revision']),40)
        self.assertGreater(sum(f['size'] for f in store.lock['files']),55_000_000_000)
        self.assertFalse(any(f['path'].endswith(('.py','.bin','.pkl')) for f in store.lock['files']))
    def test_bounds(self):
        with self.assertRaises(ValueError):LocalGenerator(max_new_tokens=999999)

class AgentTests(unittest.TestCase):
    def test_native_edit(self):
        c=dict(source='x = loads(data=data)\n',connectors=[])
        g=FakeGenerator([edit(c),'DONE']);a=QwenAgent(g)
        self.assertEqual(a.repair(c,{}),c);self.assertTrue(g.calls[0][1]);self.assertEqual(a.usage['tool_calls'],1)
    def test_malformed_calls(self):
        for s in ['<tool_call>broken','<tool_call><function=shell></function></tool_call>','<tool_call><function=inspect><parameter=path>x</parameter><parameter=path>y</parameter></function></tool_call>']:
            with self.subTest(s=s),self.assertRaises(ValueError):parse_calls(s)
    def test_reasoning(self):
        self.assertEqual(parse_calls(clean_output('<think><tool_call>danger</tool_call></think>DONE')),[])
        with self.assertRaises(ValueError):clean_output('<think>incomplete')
    def test_no_tools(self):
        c=dict(source='x = loads(data=data)',connectors=[]);g=FakeGenerator([json.dumps(c)])
        self.assertEqual(NoToolsQwenAgent(g).repair(c,{}),c);self.assertIsNone(g.calls[0][1])
    def test_rounds(self):
        c=dict(source='x = loads(data=data)',connectors=[])
        with self.assertRaisesRegex(RuntimeError,'round budget'):QwenAgent(FakeGenerator([edit(c)]),max_rounds=1).repair(c,{})
        with self.assertRaises(ValueError):QwenAgent(FakeGenerator(['DONE'])).repair(c,{})
    def test_full_loop_model_memory_isolation(self):
        spec=json.loads((ROOT/'examples/climate_cyclic.json').read_text())
        good=dict(source=(ROOT/'examples/climate_cyclic.py').read_text(),connectors=[])
        bad={**good,'source':good['source'].replace('range(8)','range(1)')}
        data=json.loads((ROOT/'fixtures/climate.json').read_text())['values']
        with tempfile.TemporaryDirectory() as tmp:
            mem=Memory(Path(tmp)/'memory.sqlite')
            a=QwenAgent(FakeGenerator([edit(bad),'DONE',edit(good),'DONE']))
            r=run(bad,spec,data,a,mem,Path(tmp)/'runs')
            self.assertTrue(r['success'],r)
            self.assertEqual([e['stage'] for e in r['events']],['static','agent','execution','agent_repair','regression','static_recheck','execution'])
            b=QwenAgent(FakeGenerator([edit(good),'DONE']));b.identity={**b.identity,'revision':'different'}
            second=run(good,spec,data,b,mem,Path(tmp)/'runs')
            self.assertTrue(second['success']);self.assertNotEqual(r['identity'],second['identity']);self.assertEqual(second['metrics']['memory_hits'],0)
            self.assertEqual(r['provenance']['agent']['configuration']['revision'],'mock');mem.close()

class QwenBaselineTests(unittest.TestCase):
    def test_b2_to_b5_use_same_backend_with_correct_tools(self):
        from pilot.baselines import run as baseline_run
        spec=json.loads((ROOT/'examples/power_linear.json').read_text())
        c=dict(source=(ROOT/'examples/power_linear.py').read_text(),connectors=[])
        data=json.loads((ROOT/'fixtures/power.json').read_text())['values']
        with tempfile.TemporaryDirectory() as tmp:
            for label in ['B2','B3','B4','B5']:
                no_tools=label in ['B2','B3']
                g=FakeGenerator([json.dumps(c)] if no_tools else [edit(c),'DONE'])
                a=(NoToolsQwenAgent if no_tools else QwenAgent)(g)
                r=baseline_run(label,c,spec,data,a,Path(tmp),max_repairs=2)
                self.assertTrue(r['success'],(label,r))
                self.assertEqual(bool(g.calls[0][1]),not no_tools)
                self.assertEqual(r['provenance']['agent']['configuration']['model'],'MOCK-not-live')

class GenerationBoundaryTests(unittest.TestCase):
    def test_local_generation_budget_and_safe_loader(self):
        import contextlib
        import sys
        class Inputs(dict):
            def to(self, device):return self
        class Tokens:
            def apply_chat_template(self,*args,**kw):
                self.template_options=kw;return 'prompt'
            def __call__(self,*args,**kw):return Inputs(input_ids=SimpleNamespace(shape=(1,5)))
            def decode(self,*args,**kw):return 'DONE<|im_end|>'
        class Output:
            def __getitem__(self,key):return [42,43]
        class Model:
            device='cpu'
            def eval(self):pass
            def generate(self,**kwargs):return Output()
        tokenizer=Tokens();loader_calls=[]
        def model_loader(*args,**kw):loader_calls.append(kw);return Model()
        mock_torch=SimpleNamespace(bfloat16='BF16',inference_mode=contextlib.nullcontext)
        mock_transformers=SimpleNamespace(AutoTokenizer=SimpleNamespace(from_pretrained=lambda *a,**k:tokenizer),AutoModelForImageTextToText=SimpleNamespace(from_pretrained=model_loader))
        g=LocalGenerator(max_input_tokens=5,max_new_tokens=3)
        with patch.dict(sys.modules,{'torch':mock_torch,'transformers':mock_transformers}),patch.object(g.store,'ensure',return_value=Path('/verified-cache')):
            result=g([dict(role='user',content='test')])
            self.assertEqual(result['output_tokens'],2)
            self.assertTrue(loader_calls[0]['local_files_only']);self.assertTrue(loader_calls[0]['use_safetensors'])
            self.assertFalse(loader_calls[0]['trust_remote_code']);self.assertFalse(tokenizer.template_options['enable_thinking'])
            g.max_input_tokens=4
            with self.assertRaisesRegex(RuntimeError,'input token budget'):g([])
            g.max_input_tokens=5;g.max_new_tokens=2
            with self.assertRaisesRegex(RuntimeError,'output token budget'):g([])
