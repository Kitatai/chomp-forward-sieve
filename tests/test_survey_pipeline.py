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
from survey_plan import candidates,forecast,wide_hour_candidates


class SurveyPipeline(unittest.TestCase):
    def test_child_exit_during_export_saves_finished_state(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);scripts=root/'scripts';scripts.mkdir()
            (scripts/'run_dedicated_chomp.py').write_text((ROOT/'scripts/run_dedicated_chomp.py').read_text())
            # The child exits while export is sleeping, after the first poll saw it running.
            (scripts/'run_chomp_campaign.py').write_text(
                "import json,sys,time\nfrom pathlib import Path\n"
                "def atomic(path,data):\n path.write_text(json.dumps(data))\n"
                "if __name__=='__main__':\n"
                " out=Path(sys.argv[sys.argv.index('--output')+1])\n"
                " atomic(out/'status.json',{'state':'complete','active':[],'jobs':[{'height':3,'width':4,'state':'done'}]})\n"
                " time.sleep(0.2)\n")
            (scripts/'export_chomp_campaign.py').write_text('import time\ntime.sleep(0.5)\n')
            campaign=root/'campaign';campaign.mkdir();(campaign/'metadata.json').write_text('{}')
            run=root/'run';solver=root/'solver';solver.write_text('unused fixture')
            subprocess.run([sys.executable,str(scripts/'run_dedicated_chomp.py'),
                            '--solver',str(solver),'--campaign',str(campaign),'--run-dir',str(run),
                            '--destination',str(root/'published'),'--board','3x4'],
                           check=True,capture_output=True,text=True,timeout=15)
            status=json.loads((run/'status.json').read_text())
            self.assertEqual(status['state'],'finished')
            self.assertEqual(status['target_jobs'][0]['state'],'done')

    def test_edge_priority_and_forecast_limit(self):
        known={(h,w) for h in range(4,6) for w in range(h,61)}
        queue=candidates(known)
        self.assertEqual((queue[0]['height'],queue[0]['width'],queue[0]['engine']),(6,60,'forward'))
        self.assertTrue(all(j['estimated_seconds']<=86400 and j['height']!=j['width'] for j in queue))
        self.assertNotIn((23,24),[(j['height'],j['width']) for j in queue])
        self.assertLess(forecast(6,60)['estimated_seconds'],86400)

    def test_wide_forward_and_segmented_boundary(self):
        queue=candidates(set())
        indexed={(j['height'],j['width']):j for j in queue}
        self.assertEqual(indexed[9,60]['engine'],'forward')
        self.assertEqual(indexed[10,60]['engine'],'forward')
        self.assertEqual(indexed[11,60]['engine'],'segmented')
        self.assertEqual(indexed[21,22]['engine'],'segmented')

    def test_wide_hour_targets(self):
        queue=wide_hour_candidates({(4,3000)})
        self.assertEqual([(j['height'],j['width']) for j in queue],[(5,750),(6,300),(7,165),(8,109),(9,80),(10,63)])
        self.assertTrue(all(j['estimated_peak_bytes']<=40*1024**3 and j['engine']=='forward' for j in queue))

    def test_readme_includes_wide_results_and_checks_transposes(self):
        from update_readme_results import canonical_boards
        data={'boards':[{'height':6,'width':93,'moves':[[1,51],[2,38]]},
                        {'height':93,'width':6,'moves':[[51,1],[38,2]]}]}
        self.assertEqual(canonical_boards(data)[6,93],((1,51),(2,38)))
        self.assertEqual(canonical_boards(data,limit=60),{})
        data['boards'][1]['moves']=[[51,1]]
        with self.assertRaises(ValueError):canonical_boards(data)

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
