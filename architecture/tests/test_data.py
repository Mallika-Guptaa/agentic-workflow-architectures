import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('freeze',ROOT/'integrations'/'freeze_data.py');freeze=importlib.util.module_from_spec(spec);spec.loader.exec_module(freeze)

class DataTests(unittest.TestCase):
    def test_downloaded_checksums(self):
        for kind,ext in [('ghcn','dly'),('opsd','csv'),('nasa','json')]:
            path=ROOT/'fixtures'/'downloaded'/f'{kind}.{ext}'
            provenance=json.loads(path.with_suffix(path.suffix+'.provenance.json').read_text())
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),provenance['saved_subset_sha256'])
    def test_reextract_frozen_rows(self):
        for kind,ext,count in [('ghcn','dly',730),('opsd','csv',24),('nasa','json',7)]:
            fixture=json.loads((ROOT/'fixtures'/f'{kind}_2019.json').read_text())
            self.assertEqual(freeze.extract(kind,ROOT/'fixtures'/'downloaded'/f'{kind}.{ext}'),fixture['rows'])
            self.assertEqual(len(fixture['rows']),count)
    def test_quality_flag_and_missing_exclusion(self):
        # Construct format fixture, independently of the real observations.
        line='USW00000000'+'2019'+'01'+'TMAX'+f'{123:5d}   '+f'{222:5d} X '+f'{-9999:5d}   '+(f'{-9999:5d}   '*28)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.dly';p.write_text(line+'\n')
            rows=freeze.extract('ghcn',p)
            self.assertEqual(len(rows),1);self.assertEqual(rows[0]['value'],12.3)
    def test_provenance_types_differ(self):
        ghcn=json.loads((ROOT/'fixtures'/'ghcn_2019.json').read_text())
        nasa=json.loads((ROOT/'fixtures'/'nasa_2019.json').read_text())
        self.assertEqual(ghcn['provenance']['kind'],'station_observations')
        self.assertIn('reanalysis',nasa['provenance']['kind'])
