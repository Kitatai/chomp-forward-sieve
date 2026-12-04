#!/usr/bin/env python3
"""OS-service controller: recover, survey new rectangles, and render until STOP."""
import argparse,datetime,fcntl,hashlib,json,math,os,re,signal,subprocess,time,traceback
from pathlib import Path
from run_chomp_campaign import atomic,peak_bytes

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--campaign',required=True,type=Path);p.add_argument('--forward',required=True,type=Path);p.add_argument('--recursive',required=True,type=Path)
p.add_argument('--destination',required=True,type=Path);p.add_argument('--image',required=True,type=Path)
p.add_argument('--job-seconds',type=int,default=1800)
p.add_argument('--memory-gib',type=float,default=40)
p.add_argument('--recursive-cache-mib',type=int,default=40960)
a=p.parse_args()
if min(a.job_seconds,a.memory_gib,a.recursive_cache_mib)<=0:p.error('Budgets must be positive')
out=a.campaign.resolve();out.mkdir(parents=True,exist_ok=True);scripts=Path(__file__).resolve().parent
lock=(out/'autopilot.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
STOP=out/'STOP';attempt_path=out/'autopilot-attempts.jsonl'
forward=a.forward.resolve();recursive=a.recursive.resolve()
hashes={str(binary):hashlib.sha256(binary.read_bytes()).hexdigest() for binary in [forward,recursive]}
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(name,default=None):
    path=out/name
    return json.loads(path.read_text()) if path.exists() else default

def record(mode,**extra):
    atomic(out/'autopilot.json',{'updated_at':stamp(),'pid':os.getpid(),'mode':mode,'stop_file':str(STOP),'global_deadline':None,'display_height':32,'display_width':62,'forward_mode':'streaming-deferred','bulk_bitmap_cap_gib':a.memory_gib,'recursive_cache_mib':a.recursive_cache_mib,'per_job_limit_seconds':a.job_seconds,**extra})

def available():
    return next(int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))

last_published=None
def publish_if_ready():
    global last_published
    result_path=out/'results.json';meta_path=out/'metadata.json'
    if not result_path.exists() or not meta_path.exists():return
    digest=hashlib.sha256(result_path.read_bytes()).hexdigest();meta=json.loads(meta_path.read_text())
    generation=digest+json.dumps(meta.get('priorities',[]),sort_keys=True)
    if meta.get('results_sha256')!=digest or generation==last_published:return
    with (out/'autopilot-render.log').open('a') as log:
        subprocess.run(['python3',str(scripts/'export_chomp_campaign.py'),'--campaign',str(out),'--destination',str(a.destination.resolve()),'--image',str(a.image.resolve())],stdout=log,stderr=log,check=True,timeout=60)
    last_published=generation

def refresh():
    for cmd in [
        ['python3',str(scripts/'plot_chomp_campaign.py'),'--results',str(out/'results.json'),'--status',str(out/'status.json'),'--output-dir',str(out)],
        ['python3',str(scripts/'export_chomp_campaign.py'),'--campaign',str(out),'--destination',str(a.destination.resolve()),'--image',str(a.image.resolve())]]:
        with (out/'autopilot-render.log').open('a') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True,timeout=60)

# A subprocess session permits STOP to terminate the whole job without touching
# other processes. systemd additionally owns all children in its service cgroup.
def execute(command,log_path,timeout=None,board=None):
    with log_path.open('a') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        began=time.monotonic();last_render=0
        while proc.poll() is None:
            if board:
                h,w,count=board
                atomic(out/'status.json',{'state':'running','updated_at':stamp(),'budget_seconds':None,'remaining_seconds':None,'confirmed_boards':count,'active':[{'height':h,'width':w,'pid':proc.pid,'elapsed_seconds':time.monotonic()-began}],'jobs':[],'controller':'OS autopilot'})
            if board and time.monotonic()-last_render>=30:
                refresh();last_render=time.monotonic()
            publish_if_ready()
            if STOP.exists() or (timeout is not None and time.monotonic()-began>=timeout):
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                return 'stopped' if STOP.exists() else 'timeout',time.monotonic()-began
            time.sleep(1)
        return ('done' if proc.returncode==0 else 'failed'),time.monotonic()-began

def existing_alive(status):
    manifest=read('manifest.json',{});pid=manifest.get('pid')
    if not pid:return False
    try:
        cmd=(Path('/proc')/str(pid)/'cmdline').read_bytes()
        return b'run_chomp_campaign.py' in cmd and str(out).encode() in cmd
    except OSError:return False

def recover():
    status=read('status.json',{})
    if status.get('state')!='running' or status.get('controller')=='OS autopilot':return False
    if existing_alive(status):
        publish_if_ready()
        record('waiting_for_existing_survey',active=status.get('active',[]),confirmed_boards=status.get('confirmed_boards'))
        return True
    # Discard orphan partial jobs; preserve only previously committed results.
    for item in status.get('active',[]):
        try:
            pid=item['pid'];cmd=(Path('/proc')/str(pid)/'cmdline').read_bytes()
            if str(out).encode() in cmd and os.getpgid(pid)==pid:os.killpg(pid,signal.SIGTERM)
        except (OSError,KeyError):pass
    status['state']='interrupted';status['active']=[];status['updated_at']=stamp();atomic(out/'status.json',status)
    record('recovered_interrupted_survey')
    return False

def known():
    data=read('results.json',{'boards':[]})
    return data,{(b['height'],b['width']):b for b in data['boards']}

def attempts():
    entries=[]
    if attempt_path.exists():
        for line in attempt_path.read_text().splitlines():
            if line.strip():entries.append(json.loads(line))
    return entries

def log_attempt(entry):
    with attempt_path.open('a') as log:log.write(json.dumps({'at':stamp(),**entry})+'\n')

def bulk_pass():
    _,boards=known()
    feasible=[(h,w) for h in range(4,32) for w in range(h,64-h) if (h,w) not in boards and peak_bytes(h,w)<=a.memory_gib*1024**3]
    if not feasible:return False
    previous=[x for x in attempts() if x.get('engine')=='forward-pass' and x.get('memory_gib',32)==a.memory_gib and x.get('forward_mode')=='streaming-deferred' and x.get('binary_sha256')==hashes[str(forward)]]
    # Budget changes reopen timed-out frontiers; completed boards stay preserved.
    used={x['limit_seconds'] for x in previous}
    limit=a.job_seconds if not any(t>=a.job_seconds for t in used) else None
    if limit is None:return False
    if available()<peak_bytes(*min(feasible,key=lambda v:math.comb(sum(v),v[0])))+8*1024**3:
        record('waiting_for_memory');time.sleep(30);return True
    atomic(out/'control.json',{'job_seconds':limit,'note':'OS autopilot; no total deadline'})
    record('forward_pass',limit_seconds=limit,pending_feasible=len(feasible),next_candidates=[{'height':h,'width':w} for h,w in sorted(feasible,key=lambda v:math.comb(sum(v),v[0]))[:9]])
    cmd=['python3','-u',str(scripts/'run_chomp_campaign.py'),'--solver',str(forward),'--output',str(out),'--unbounded','--job-seconds',str(limit),'--memory-gib',str(a.memory_gib),'--workers','1','--quick-first','--retry-timeouts','--plotter',str(scripts/'plot_chomp_campaign.py')]
    if (out/'quick-probes.json').exists():cmd+=['--extra-results',str(out/'quick-probes.json')]
    state,elapsed=execute(cmd,out/'autopilot-forward.log')
    log_attempt({'engine':'forward-pass','forward_mode':'streaming-deferred','binary_sha256':hashes[str(forward)],'state':state,'memory_gib':a.memory_gib,'limit_seconds':limit,'elapsed_seconds':elapsed})
    refresh();return True

def sparse_step():
    data,boards=known();history=attempts();last={}
    for item in history:
        if item.get('engine')=='recursive':last[(item['height'],item['width'])]=item
    options=[]
    for h in range(4,33):
        for w in range(h,63):
            if (h,w) in boards:continue
            prior=last.get((h,w))
            if prior and prior['limit_seconds']>=a.job_seconds and prior.get('cache_mib',1024)>=a.recursive_cache_mib:continue
            options.append((0,math.comb(h+w,h),h,w,a.job_seconds))
    if not options:return False
    _,_,h,w,limit=min(options)
    if available()<a.recursive_cache_mib*1024**2+8*1024**3:record('waiting_for_memory');time.sleep(30);return True
    record('recursive_board',height=h,width=w,limit_seconds=limit,confirmed_boards=len(boards),next_candidates=[{'height':x[2],'width':x[3]} for x in sorted(options)[:9]])
    log_path=out/f'autopilot-recursive-{h}x{w}.stdout';log_path.unlink(missing_ok=True)
    state,elapsed=execute(['nice','-n','10',str(recursive),'--yes','--board',str(h),str(w),'--cache-mib',str(a.recursive_cache_mib)],log_path,limit,(h,w,len(boards)))
    if state=='done':
        lines=[line for line in log_path.read_text().splitlines() if line.startswith(f'n={h}, m={w}:')]
        if len(lines)!=1:raise RuntimeError('Missing complete recursive opening answer')
        body=lines[0].split(':',1)[1];pattern=r'\((\d+),\s*(\d+)\)'
        if re.sub(pattern,'',body).strip():raise RuntimeError('Malformed recursive answer')
        moves=sorted([list(map(int,m)) for m in re.findall(pattern,body)])
        if not moves or any(not(0<=r<h and 0<=c<w) or(r,c)==(0,0) for r,c in moves):raise RuntimeError('Invalid recursive opening')
        for hh,ww,mm,trans in [(h,w,moves,False),(w,h,sorted([[c,r] for r,c in moves]),True)]:
            previous=boards.get((hh,ww))
            if previous and previous['moves']!=mm:raise RuntimeError('Conflicting opening results')
            boards[hh,ww]={'height':hh,'width':ww,'moves':mm,'source_job':f'autopilot-recursive-{h}x{w}','derived_transpose':trans,'engine':'bounded recursive','binary_sha256':hashes[str(recursive)],'cache_mib':a.recursive_cache_mib}
        data['boards']=sorted(boards.values(),key=lambda b:(b['height'],b['width']));data['updated_at']=stamp();atomic(out/'results.json',data)
        atomic(out/'status.json',{'state':'running','updated_at':stamp(),'budget_seconds':None,'remaining_seconds':None,'confirmed_boards':len(boards),'active':[],'jobs':[],'controller':'OS autopilot'})
    log_attempt({'engine':'recursive','height':h,'width':w,'cache_mib':a.recursive_cache_mib,'state':state,'limit_seconds':limit,'elapsed_seconds':elapsed})
    if state=='done':refresh()
    return True

while not STOP.exists():
    try:
        if recover():time.sleep(10);continue
        if bulk_pass():continue
        if sparse_step():continue
        record('waiting_no_untried_candidates',note='Fixed atlas range exhausted under current retry caps; no redundant recomputation')
        time.sleep(60)
    except Exception:
        with (out/'autopilot-errors.log').open('a') as log:log.write(stamp()+'\n'+traceback.format_exc()+'\n')
        record('recovering_after_error');time.sleep(30)
record('stopped_by_request')
status=read('status.json',{})
if status.get('controller')=='OS autopilot':
 status.update(state='stopped',active=[],updated_at=stamp());atomic(out/'status.json',status)
 refresh()
