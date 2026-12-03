#!/usr/bin/env python3
"""Continue an active survey after its current phase, without a global deadline."""
import argparse,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--solver',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--drain-rectangle',type=int,nargs=2);a=p.parse_args();out=a.campaign.resolve()
# Recover the current costly job before handing over the old phase.
marker='Automatic handover after recovering current rectangle\n'
handover=False
while True:
    status=json.loads((out/'status.json').read_text())
    if status['state']!='running':break
    if a.drain_rectangle and not (out/'STOP').exists():
        h,w=a.drain_rectangle
        target=next((j for j in status['jobs'] if j['height']==h and j['width']==w),None)
        if target and target['state'] in ['done','timeout','failed']:
            (out/'STOP').write_text(marker);handover=True
    time.sleep(1)
time.sleep(25)
if handover and (out/'STOP').exists() and (out/'STOP').read_text()==marker:
    (out/'STOP').unlink()
if not (out/'STOP').exists():
    cmd=['python3','-u',str(Path(__file__).with_name('run_chomp_campaign.py')),'--solver',str(a.solver.resolve()),'--output',str(out),'--unbounded','--job-seconds','900','--memory-gib','32','--workers','1','--quick-first','--retry-timeouts','--extra-results',str(out/'quick-probes.json'),'--plotter',str(Path(__file__).with_name('plot_chomp_campaign.py'))]
    with (out/'extended.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
subprocess.run(['python3',str(Path(__file__).with_name('export_chomp_campaign.py')),'--campaign',str(out),'--destination',str(a.destination.resolve()),'--image',str(a.image.resolve())],check=True)
print('Extended survey finished; results exported',flush=True)
