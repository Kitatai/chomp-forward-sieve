#!/usr/bin/env python3
"""Run the atlas's predicted 24-hour region serially, prioritizing wide edges."""
import argparse
import datetime
import hashlib
import json
import shutil
import signal
import subprocess
import time
from pathlib import Path
from run_chomp_campaign import atomic,peak_bytes
from survey_plan import BUDGET,SECONDS,candidates,checkpoint_plan,wide_hour_candidates

ROOT=Path(__file__).resolve().parents[1]


def prepare_recursive(h,w):
    """Compile the existing exact solver for this box, then freeze its executable."""
    build=ROOT/'build'/f'recursive-{h}x{w}'
    destination=ROOT/'runs/bin/recursive'/f'{h}x{w}'/'chomp_enum'
    if destination.exists():return destination
    subprocess.run(['cmake','-S',str(ROOT),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release',
                    '-DCHOMP_NATIVE=ON','-DCMAKE_INTERPROCEDURAL_OPTIMIZATION=ON',
                    '-DBUILD_TESTING=OFF',f'-DCHOMP_N_GRID_SIZE={h}',f'-DCHOMP_M_GRID_SIZE={w}'],check=True)
    subprocess.run(['cmake','--build',str(build),'--target','chomp_enum','-j2'],check=True)
    destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(build/'chomp_enum',destination)
    atomic(destination.parent/'build.json',{'height':h,'width':w,'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),
                                        'git_revision':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
                                        'configuration':'GCC native Release LTO; exact existing recursive solver'})
    return destination


def next_attempt(root,h,w):
    run=root/f'{h}x{w}'
    attempt=1
    while run.exists():
        attempt+=1;run=root/f'{h}x{w}-attempt-{attempt}'
    run.mkdir();return run


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--solver',type=Path,default=ROOT/'runs/bin/chomp_segmented')
    p.add_argument('--normal-solver',type=Path,default=ROOT/'runs/bin/chomp_forward')
    p.add_argument('--run-root',type=Path,default=ROOT/'runs/sequence')
    p.add_argument('--campaign',type=Path,default=ROOT/'runs/survey')
    p.add_argument('--destination',type=Path,default=ROOT/'results/atlas')
    p.add_argument('--job-seconds',type=int,default=SECONDS)
    p.add_argument('--memory-bytes',type=int,default=BUDGET)
    p.add_argument("--profile",choices=["atlas","wide-hour","five-hour","six-hour","seven-hour","eight-hour","nine-hour","ten-hour"],default="atlas")
    a=p.parse_args()
    if a.job_seconds<=0 or a.memory_bytes<=64*1024**2:p.error('Invalid budget')
    root=a.run_root.resolve();root.mkdir(parents=True,exist_ok=True)
    stop=root/'STOP';state_path=root/'status.json'
    if stop.exists():raise SystemExit('Sequence STOP marker exists; use manage_survey.py start to resume')
    records=json.loads((a.campaign/'results.json').read_text()) if (a.campaign/'results.json').exists() else {'boards':[]}
    known={(b['height'],b['width']) for b in records['boards']}
    queue=wide_hour_candidates(known,budget=a.memory_bytes) if a.profile in ("wide-hour","five-hour","six-hour","seven-hour","eight-hour","nine-hour","ten-hour") else candidates(known,budget=a.memory_bytes,seconds=a.job_seconds)
    if a.profile=="five-hour":queue=[j for j in queue if j["height"]==5]
    if a.profile=="six-hour":
        queue=[dict(j,width=256,estimated_peak_bytes=peak_bytes(6,256)) for j in queue if j["height"]==6]
    if a.profile=="seven-hour":queue=[j for j in queue if j["height"]==7]
    if a.profile=="eight-hour":queue=[j for j in queue if j["height"]==8]
    if a.profile=="nine-hour":queue=[j for j in queue if j["height"]==9]
    if a.profile=="ten-hour":queue=[j for j in queue if j["height"]==10]
    previous=json.loads(state_path.read_text()) if state_path.exists() else {}
    state={'state':'starting','profile':a.profile,'queue':queue,'job_seconds':a.job_seconds,'forecast_limit_seconds':a.job_seconds,
           'completed':previous.get('completed',[]),'timeouts':previous.get('timeouts',[]),
           'memory_max_bytes':45000000000,'planning_budget_bytes':a.memory_bytes,
           'policy':'Wide-hour uses fixed targets for heights 4..10; otherwise only unknown nonsquare boards inside atlas forecast; wide-key edges first. Recursive runtime extrapolation is uncalibrated; attempts are capped.'}
    def save():
        state['updated_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();atomic(state_path,state)
    def interrupted(sig,frame):stop.touch()
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted);save()
    for job in queue:
        h,w=job['height'],job['width']
        if stop.exists():state.update(state='stopped',active_board=None);save();return 0
        records=json.loads((a.campaign/'results.json').read_text())
        if any((b['height'],b['width'])==(h,w) for b in records['boards']):continue
        state.update(state='preparing',active_board=[h,w]);save()
        original=prepare_recursive(h,w) if job['engine']=='recursive' else a.solver if job['engine']=='segmented' else a.normal_solver
        if stop.exists():state.update(state='stopped',active_board=None);save();return 0
        run=next_attempt(root,h,w);solver=run/original.name;shutil.copy2(original,solver)
        if solver.read_bytes()!=original.read_bytes():raise RuntimeError('Frozen binary changed')
        command=['python3','-u',str(Path(__file__).with_name('run_dedicated_chomp.py')),
                 '--solver',str(solver.resolve()),'--campaign',str(a.campaign.resolve()),'--run-dir',str(run),
                 '--destination',str(a.destination.resolve()),
                 '--board',f'{h}x{w}','--job-seconds',str(a.job_seconds)]
        if job['engine']=='recursive':
            command+=['--recursive']
            if job['cache_mib']:command+=['--cache-mib',str(job['cache_mib'])]
        elif job['checkpoint'] is not None:command+=['--checkpoint',str(job['checkpoint'])]
        state.update(state='running',active_board=[h,w],active_run=str(run),command=command);save()
        child=subprocess.Popen(command)
        try:
            while child.poll() is None:
                if stop.exists():
                    (run/'STOP').touch();child.terminate()
                    try:child.wait(timeout=30)
                    except subprocess.TimeoutExpired:child.kill();child.wait()
                    state.update(state='stopped',active_board=None);save();return 0
                time.sleep(2)
        finally:
            if child.poll() is None:child.terminate();child.wait(timeout=30)
        result=json.loads((run/'status.json').read_text())
        snapshot=a.campaign/'status.json'
        if snapshot.exists():shutil.copy2(snapshot,run/'campaign-final-status.json')
        jobs=result.get('target_jobs',[])
        completed=(result.get('state')=='finished' and len(jobs)==1 and
                   (jobs[0]['height'],jobs[0]['width'])==(h,w) and jobs[0]['state'] in ('done','covered'))
        if jobs and jobs[0]['state']=='timeout':
            state['timeouts'].append([h,w]);save();continue
        if child.returncode or not completed:
            state.update(state='blocked',reason=f'{h}x{w} did not complete successfully',returncode=child.returncode);save();return 1
        state['completed'].append([h,w]);save()
    state.update(state='complete',active_board=None);save();return 0


if __name__=='__main__':raise SystemExit(main())
