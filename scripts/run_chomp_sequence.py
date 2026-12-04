#!/usr/bin/env python3
"""Run exact rectangle jobs serially, with optional memory-bounded frontier."""
import argparse
import datetime
import hashlib
import json
import math
import shutil
import signal
import subprocess
import time
from pathlib import Path
from run_chomp_campaign import atomic,peak_bytes


def successful(status,board):
    jobs=status.get('target_jobs',[])
    return (status.get('state')=='finished' and len(jobs)==1 and
            (jobs[0]['height'],jobs[0]['width'])==tuple(board) and jobs[0]['state'] in ('done','covered'))


def checkpoint_plan(h,w,budget):
    for c in range(w-1,0,-1):
        arena=16*((math.comb(h-1+c,h-1)+63)//64)
        if arena+64*1024**2<=budget and math.comb(h-1+w-c,w-c)<=1000000:
            return {'height':h,'width':w,'checkpoint':c,'estimated_peak_bytes':arena+64*1024**2}
    return None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['solver','run-root','campaign','destination','image']:p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--normal-solver',type=Path)
    p.add_argument('--boards',nargs='+',required=True)
    p.add_argument('--checkpoint',type=int,default=20)
    p.add_argument('--job-seconds',type=int,default=1800)
    p.add_argument('--no-job-time-limit',action='store_true')
    p.add_argument('--all-memory-feasible',action='store_true')
    p.add_argument('--memory-bytes',type=int,default=40*1024**3)
    a=p.parse_args();root=a.run_root.resolve();root.mkdir(parents=True,exist_ok=True)
    stop=root/'STOP';state_path=root/'status.json'
    if stop.exists():raise SystemExit('Sequence STOP marker exists')
    if a.job_seconds<=0 or a.memory_bytes<=64*1024**2:p.error('Invalid budget')
    requested=[tuple(map(int,b.lower().split('x'))) for b in a.boards]
    if any(h<1 or w<h or h+w>63 or not 1<=a.checkpoint<w for h,w in requested):p.error('Invalid rectangle/checkpoint')
    def known():
        path=a.campaign/'results.json'
        if not path.exists():return set()
        return {(x['height'],x['width']) for x in json.loads(path.read_text())['boards']}
    solved=known();queue=[];planned=set()
    for h,w in requested:
        arena=16*((math.comb(h-1+a.checkpoint,h-1)+63)//64)
        if arena+64*1024**2>a.memory_bytes:p.error('Requested checkpoint exceeds memory budget')
        queue.append({'height':h,'width':w,'checkpoint':a.checkpoint,'estimated_peak_bytes':arena+64*1024**2})
        planned.add((h,w))
    if a.all_memory_feasible:
        extra=[]
        for h in range(4,32): # 1..3-row initial boards are already covered; no redundant searches.
            for w in range(h,64-h):
                if (h,w) in solved or (h,w) in planned:continue
                if a.normal_solver and peak_bytes(h,w)<=a.memory_bytes:
                    candidate={'height':h,'width':w,'checkpoint':None,'estimated_peak_bytes':peak_bytes(h,w)}
                else:candidate=checkpoint_plan(h,w,a.memory_bytes)
                if candidate:extra.append(candidate)
        queue+=sorted(extra,key=lambda x:math.comb(x['height']+x['width'],x['height']))
    binaries={str(a.solver.resolve()):hashlib.sha256(a.solver.read_bytes()).hexdigest()}
    if a.normal_solver:binaries[str(a.normal_solver.resolve())]=hashlib.sha256(a.normal_solver.read_bytes()).hexdigest()
    state={'state':'starting','queue':queue,'job_seconds':None if a.no_job_time_limit else a.job_seconds,
           'completed':[],'skipped_covered':[],'solver_hashes':binaries,'memory_max_bytes':45000000000,
           'all_memory_feasible':a.all_memory_feasible}
    def save():
        state['updated_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();atomic(state_path,state)
    def interrupted(sig,frame):stop.touch()
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted);save()
    for job in queue:
        h,w=job['height'],job['width']
        if stop.exists():state['state']='stopped';save();return 1
        if (h,w) in known():state['skipped_covered'].append([h,w]);save();continue
        run=root/f'{h}x{w}';run.mkdir(exist_ok=False)
        original=(a.solver if job['checkpoint'] is not None else a.normal_solver).resolve()
        solver=run/original.name;shutil.copy2(original,solver)
        if hashlib.sha256(solver.read_bytes()).hexdigest()!=binaries[str(original)]:raise RuntimeError('Frozen binary changed')
        command=['python3','-u',str(Path(__file__).with_name('run_dedicated_chomp.py')),
                 '--solver',str(solver),'--campaign',str(a.campaign.resolve()),'--run-dir',str(run),
                 '--destination',str(a.destination.resolve()),'--image',str(a.image.resolve()),
                 '--board',f'{h}x{w}','--job-seconds',str(a.job_seconds)]
        if job['checkpoint'] is not None:command+=['--checkpoint',str(job['checkpoint'])]
        if a.no_job_time_limit:command+=['--no-job-time-limit']
        state.update(state='running',active_board=[h,w],active_run=str(run),command=command);save()
        child=subprocess.Popen(command)
        try:
            while child.poll() is None:
                if stop.exists():
                    (run/'STOP').touch();child.terminate()
                    try:child.wait(timeout=30)
                    except subprocess.TimeoutExpired:child.kill();child.wait()
                    state['state']='stopped';save();return 1
                time.sleep(5)
        finally:
            if child.poll() is None:child.terminate();child.wait(timeout=30)
        result=json.loads((run/'status.json').read_text())
        snapshot=a.campaign/'status.json'
        if snapshot.exists():shutil.copy2(snapshot,run/'campaign-final-status.json')
        if child.returncode or not successful(result,(h,w)):
            state.update(state='blocked',reason=f'{h}x{w} did not complete successfully',returncode=child.returncode);save();return 1
        state['completed'].append([h,w]);save()
    state.update(state='complete',active_board=None);save();return 0

if __name__=='__main__':raise SystemExit(main())
