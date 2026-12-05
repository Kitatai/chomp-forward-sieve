"""Regression checks for exact result admission and restart-safe survey control."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from run_chomp_sequence import next_attempt
from survey_plan import candidates,forecast


class SurveyPipeline(unittest.TestCase):
    def test_edge_priority_and_forecast_limit(self):
        known={(h,w) for h in range(4,6) for w in range(h,61)}
        queue=candidates(known)
        self.assertEqual((queue[0]['height'],queue[0]['width'],queue[0]['engine']),(6,60,'recursive'))
        self.assertTrue(all(j['estimated_seconds']<=86400 and j['height']!=j['width'] for j in queue))
        self.assertNotIn((23,24),[(j['height'],j['width']) for j in queue])
        self.assertLess(forecast(6,60)['estimated_seconds'],86400)

    def test_retry_never_overwrites_an_attempt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);first=next_attempt(root,6,60)
            (first/'status.json').write_text('retained measurement')
            second=next_attempt(root,6,60)
            self.assertNotEqual(first,second)
            self.assertEqual((first/'status.json').read_text(),'retained measurement')

    def run_campaign(self,folder,solver,seed=None):
        folder.mkdir()
        if seed is not None:(folder/'results.json').write_text(json.dumps({'boards':seed}))
        cmd=[sys.executable,str(ROOT/'scripts/run_chomp_campaign.py'),'--solver',str(solver),
             '--output',str(folder),'--only','3x4','--recursive','--seconds','20',
             '--job-seconds','10','--memory-gib','1','--workers','1']
        subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=25)
        return json.loads((folder/'results.json').read_text()),json.loads((folder/'status.json').read_text())

    def test_partial_success_exit_is_not_a_result(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);solver=root/'partial'
            solver.write_text('#!/usr/bin/python3\nprint("n=1, m=1:")\n');solver.chmod(0o755)
            data,status=self.run_campaign(root/'campaign',solver)
            self.assertEqual(data['boards'],[])
            self.assertEqual(status['jobs'][0]['state'],'failed')

    def test_conflict_rejects_all_new_records(self):
        solver=ROOT/'runs/bin/recursive/6x60/chomp_enum'
        if not solver.exists():self.skipTest('Prepare the recursive validation binary first')
        with tempfile.TemporaryDirectory() as d:
            seed=[{'height':2,'width':2,'moves':[[1,0]],'source_job':'deliberate negative control'}]
            data,status=self.run_campaign(Path(d)/'campaign',solver,seed)
            self.assertEqual(data['boards'],seed)
            self.assertEqual(status['jobs'][0]['state'],'failed')

    def test_complete_recursive_output_is_admitted(self):
        solver=ROOT/'runs/bin/recursive/6x60/chomp_enum'
        if not solver.exists():self.skipTest('Prepare the recursive validation binary first')
        with tempfile.TemporaryDirectory() as d:
            data,status=self.run_campaign(Path(d)/'campaign',solver)
            self.assertEqual(status['jobs'][0]['state'],'done')
            records={(b['height'],b['width']):b['moves'] for b in data['boards']}
            self.assertEqual(records[2,2],[[1,1]])
            self.assertEqual(records[1,1],[])
            self.assertEqual(len(records),15)  # 3×4 domain plus its explicit transpose union.


if __name__=='__main__':unittest.main()
