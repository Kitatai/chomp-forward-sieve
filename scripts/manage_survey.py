#!/usr/bin/env python3
"""Start, stop or inspect the serial exact survey through the user systemd manager."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UNIT='chomp-survey.service'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['start','stop','status']);p.add_argument('--profile',choices=['atlas','wide-hour','five-hour','six-hour','seven-hour','eight-hour','nine-hour','ten-hour'],default='atlas');a=p.parse_args()
    if a.action=='status':
        subprocess.run(['systemctl','--user','status',UNIT,'--no-pager'],check=False)
        path=ROOT/'runs/sequence/status.json'
        if path.exists():
            s=json.loads(path.read_text());print(json.dumps({k:s.get(k) for k in ['state','active_board','completed','timeouts']},indent=2))
        return
    if a.action=='stop':
        path=ROOT/'runs/sequence/STOP';path.parent.mkdir(parents=True,exist_ok=True);path.touch()
        subprocess.run(['systemctl','--user','stop',UNIT],check=True);return
    active=subprocess.run(['systemctl','--user','is-active','--quiet',UNIT]).returncode==0
    if active:raise SystemExit('Survey is already running; refusing to start another controller')
    solvers={}
    for name in ['chomp_forward','chomp_segmented']:
        source=ROOT/'build/native'/name
        if not source.exists():raise SystemExit('Build first: cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release && cmake --build build/native -j2')
        original=source.read_bytes()
        digest=hashlib.sha256(original).hexdigest()
        frozen=ROOT/'runs/bin/versions'/digest/name
        if not frozen.exists():
            frozen.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,frozen)
        if frozen.read_bytes()!=original:raise SystemExit('Frozen solver content mismatch')
        solvers[name]=frozen
    campaign=ROOT/'runs/survey';campaign.mkdir(parents=True,exist_ok=True)
    if not (campaign/'results.json').exists():shutil.copy2(ROOT/'results/atlas/results.json',campaign/'results.json')
    (ROOT/'runs/sequence').mkdir(parents=True,exist_ok=True)
    (ROOT/'runs/sequence/STOP').unlink(missing_ok=True)
    (campaign/'STOP').unlink(missing_ok=True)
    subprocess.run(['systemctl','--user','reset-failed',UNIT],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(['systemd-run','--user','--collect','--unit='+UNIT,'--working-directory='+str(ROOT),
                    '--property=Nice=19','--property=CPUQuota=100%','--property=MemoryMax=45000000000',
                    '--property=OOMPolicy=stop','--property=KillMode=control-group','--property=TimeoutStopSec=40',
                    '/usr/bin/python3','-u',str(ROOT/'scripts/run_chomp_sequence.py'),
                    '--solver',str(solvers['chomp_segmented']),'--normal-solver',str(solvers['chomp_forward']),'--profile',a.profile,'--job-seconds',str(3600 if a.profile in ('wide-hour','five-hour','six-hour','seven-hour','eight-hour','nine-hour','ten-hour') else 86400)],check=True)


if __name__=='__main__':main()
