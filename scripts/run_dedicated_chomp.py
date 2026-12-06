#!/usr/bin/env python3
"""Supervise one explicitly requested rectangle and publish completed results."""
import argparse,datetime,hashlib,json,signal,subprocess,time
from pathlib import Path
from run_chomp_campaign import atomic
p=argparse.ArgumentParser(description=__doc__)
for name in ['solver','campaign','run-dir','destination']:p.add_argument('--'+name,required=True,type=Path)
p.add_argument('--recursive',action='store_true');p.add_argument('--cache-mib',type=int)
p.add_argument('--no-job-time-limit',action='store_true');p.add_argument('--checkpoint',type=int);p.add_argument('--board',required=True);p.add_argument('--job-seconds',type=int,default=1800)
a=p.parse_args();root=Path(__file__).resolve().parent;run=a.run_dir.resolve();run.mkdir(parents=True,exist_ok=True)
stop=run/'STOP'
if stop.exists():raise SystemExit('Dedicated STOP marker exists')
h,w=map(int,a.board.lower().split('x'))
cmd=['python3','-u',str(root/'run_chomp_campaign.py'),'--solver',str(a.solver.resolve()),'--output',str(a.campaign.resolve()),'--only',a.board,'--stop-file',str(stop),'--unbounded','--job-seconds',str(a.job_seconds),'--memory-gib','40','--workers','1','--retry-timeouts','--plotter',str(root/'plot_chomp_campaign.py'),*(['--solver-arg=--progress'] if not a.recursive else [])]
if a.recursive:cmd+=['--recursive']
if a.cache_mib:cmd+=['--cache-mib',str(a.cache_mib)]
if a.no_job_time_limit:cmd+=['--no-job-time-limit']
if a.checkpoint:cmd+=['--checkpoint',str(a.checkpoint)]
stamp=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
atomic(run/'metadata.json',{'started_at':stamp(),'board':[h,w],'command':cmd,'solver_sha256':hashlib.sha256(a.solver.read_bytes()).hexdigest(),'job_seconds':None if a.no_job_time_limit else a.job_seconds,'memory_max_bytes':45000000000,'other_survey_remains_stopped':True})
def requested_stop(sig,frame):stop.touch()
signal.signal(signal.SIGTERM,requested_stop);signal.signal(signal.SIGINT,requested_stop)
started=time.monotonic();proc=subprocess.Popen(cmd);last=None
try:
 while True:
  returncode=proc.poll()
  state={'updated_at':stamp(),'board':[h,w],'elapsed_seconds':time.monotonic()-started,'runner_pid':proc.pid,'state':'running' if returncode is None else 'finished'}
  status=a.campaign/'status.json'
  if status.exists():
   x=json.loads(status.read_text());state['campaign_state']=x['state'];state['active']=x.get('active',[]);state['confirmed_boards']=x.get('confirmed_boards')
   state['target_jobs']=[j for j in x.get('jobs',[]) if (j['height'],j['width'])==(h,w)]
  log=a.campaign/f'{h}x{w}.stdout'
  if log.exists():
   lines=[x for x in log.read_text().splitlines() if x.startswith('Progress:')]
   if lines:state['progress']=lines[-1]
   state['multiple_opening_boards']=[json.loads(line.removeprefix('Multiple-openings: ')) for line in log.read_text().splitlines() if line.startswith('Multiple-openings: ')]
   state['interim_scope']='Completed width slices; diagnostics only until the entire job passes validation'
  atomic(run/'status.json',state)
  meta=a.campaign/'metadata.json'
  if meta.exists():
   generation=meta.stat().st_mtime_ns
   if generation!=last or returncode is not None:
    subprocess.run(['python3',str(root/'export_chomp_campaign.py'),'--campaign',str(a.campaign.resolve()),'--destination',str(a.destination.resolve())],check=True,timeout=60)
    last=generation
  if returncode is not None:break
  time.sleep(5)
finally:
 if proc.poll() is None:
  stop.touch()
  try:proc.wait(timeout=15)
  except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=10)
raise SystemExit(proc.returncode)
