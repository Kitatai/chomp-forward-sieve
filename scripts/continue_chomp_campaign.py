#!/usr/bin/env python3
"""Use the remaining original one-hour budget for narrower timeout fallbacks."""
import argparse,datetime,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--solver',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--image',type=Path,required=True);a=p.parse_args()
out=a.campaign.resolve();manifest=json.loads((out/'manifest.json').read_text());
if manifest.get('unbounded'):raise SystemExit('Survey has no global deadline; use extend_chomp_campaign.py')
end=datetime.datetime.fromisoformat(manifest.get('campaign_started_at',manifest['started_at'])).timestamp()+manifest.get('campaign_budget_seconds',manifest['budget_seconds'])
phase=1
while time.time()<end:
 status=json.loads((out/'status.json').read_text())
 if status['state']=='running':time.sleep(5);continue
 if status['state']!='complete' or (out/'STOP').exists():break
 remaining=int(end-time.time())
 if remaining<90:break
 timed_out=any(json.loads(x).get('state')=='timeout' for x in (out/'events.jsonl').read_text().splitlines() if x.strip())
 if not timed_out:break
 # The runner completes final rendering after writing its terminal status.
 time.sleep(25);remaining=int(end-time.time())
 if remaining<60:break
 phase+=1
 print('Adaptive phase',phase,'remaining seconds',remaining,flush=True)
 cmd=['python3','-u',str(Path(__file__).with_name('run_chomp_campaign.py')),'--solver',str(a.solver.resolve()),'--output',str(out),'--seconds',str(remaining),'--job-seconds','300','--memory-gib','12','--workers','2','--plotter',str(Path(__file__).with_name('plot_chomp_campaign.py'))]
 with (out/f'phase-{phase}.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True,timeout=remaining+40)
 if phase>=6:break
subprocess.run(['python3',str(Path(__file__).with_name('export_chomp_campaign.py')),'--campaign',str(out),'--destination',str(a.destination.resolve()),'--image',str(a.image.resolve())],check=True)
print('Campaign continuation finished; final artifacts exported',flush=True)
