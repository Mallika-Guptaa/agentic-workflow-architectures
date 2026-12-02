import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

class HPCPackageTests(unittest.TestCase):
    def test_shell_syntax(self):
        for path in sorted((ROOT/'hpc').iterdir()):
            if path.suffix in ('.sh','.sbatch'):
                with self.subTest(path=path.name):subprocess.run(['bash','-n',str(path)],check=True)
    def test_mock_submission_dependency_and_quoting(self):
        with tempfile.TemporaryDirectory(prefix='hpc scripts with spaces ') as tmp:
            root=Path(tmp);(root/'hpc').mkdir();(root/'bin').mkdir()
            for name in ['common.sh','site.env','submit.sh']:shutil.copyfile(ROOT/'hpc'/name,root/'hpc'/name)
            fake=root/'bin/sbatch'
            fake.write_text('#!'+sys.executable+'\nimport json,os,sys\nwith open(os.environ["SUBMISSION_LOG"],"a") as f:f.write(json.dumps({"args":sys.argv[1:],"root":os.environ.get("HPC_PACKAGE_ROOT"),"mode":os.environ.get("HPC_RUN_MODE")})+"\\n")\nprint("12345;fake-cluster")\n')
            fake.chmod(0o755)
            env=dict(os.environ,PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],SUBMISSION_LOG=str(root/'calls.jsonl'),HPC_WORK_ROOT=str(root/'runtime with spaces'))
            env.pop('HPC_PACKAGE_ROOT',None);env.pop('HPC_RUN_MODE',None)
            result=subprocess.run(['bash',str(root/'hpc/submit.sh'),'smoke'],env=env,text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            calls=[json.loads(x) for x in (root/'calls.jsonl').read_text().splitlines()]
            self.assertEqual(len(calls),2)
            self.assertIn('--partition=share',calls[0]['args'])
            self.assertIn('--dependency=afterok:12345',calls[1]['args'])
            self.assertIn('--constraint=h200',calls[1]['args'])
            self.assertIn('--chdir='+str(root.resolve()),calls[1]['args'])
            self.assertEqual(calls[1]['mode'],'smoke')
            self.assertFalse(any(x.startswith('--account=') for x in calls[1]['args']))
            venv=Path(env['HPC_WORK_ROOT'])/'venv/bin';venv.mkdir(parents=True)
            interpreter=venv/'python';interpreter.write_text('#!/bin/sh\nexit 0\n');interpreter.chmod(0o755)
            (Path(env['HPC_WORK_ROOT'])/'prepared.json').write_text('{}')
            config=root/'hpc/site.env';config.write_text(config.read_text().replace('ACCOUNT=""','ACCOUNT="test-allocation"'))
            r=subprocess.run(['bash',str(root/'hpc/submit.sh'),'matrix'],env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            calls=[json.loads(x) for x in (root/'calls.jsonl').read_text().splitlines()]
            self.assertEqual(len(calls),3);self.assertEqual(calls[-1]['mode'],'matrix')
            self.assertIn('--account=test-allocation',calls[-1]['args'])
            self.assertFalse(any(x.startswith('--dependency=') for x in calls[-1]['args']))
    def test_offline_matrix_paired_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'matrix'
            r=subprocess.run([sys.executable,str(ROOT/'hpc/run_pilot.py'),'--mode','matrix','--offline','--skip-plots','--output',str(output)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            m=json.loads((output/'manifest.json').read_text())
            self.assertEqual(m['run_kind'],'offline_scripted');self.assertTrue(m['complete'])
            self.assertEqual(len(m['runs']),18)
            self.assertEqual(len((output/'scores.csv').read_text().splitlines()),19)
            self.assertEqual(json.loads((output/'progress.json').read_text())['state'],'completed')
            self.assertEqual(len(list((output/'memory').glob('*.sqlite'))),3)
    def test_live_run_requires_allocation(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ);env.pop('SLURM_JOB_ID',None)
            r=subprocess.run([sys.executable,str(ROOT/'hpc/run_pilot.py'),'--output',str(Path(tmp)/'run')],env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertIn('Slurm GPU job',r.stderr)
    def test_nine_original_bundles_are_intact(self):
        folders=sorted(p for p in (ROOT/'workflow-inputs').iterdir() if p.is_dir())
        self.assertEqual(len(folders),9)
        for folder in folders:
            with self.subTest(bundle=folder.name):
                self.assertTrue((folder/'dataset input').is_dir())
                self.assertTrue(list((folder/'dataset input').glob('*.csv')))
                r=subprocess.run([sys.executable,str(folder/'verify_bundle.py')],capture_output=True,text=True)
                self.assertEqual(r.returncode,0,r.stderr)

if __name__=='__main__':unittest.main()
