#!/usr/bin/env python3
"""Bounded, restartable rectangle survey with durable completed results."""
import argparse,datetime,hashlib,json,math,os,re,signal,subprocess,time
from pathlib import Path

RE_LINE=re.compile(r'^n=(\d+), m=(\d+):\s*(.*)$')
RE_MOVE=re.compile(r'\((\d+),\s*(\d+)\)')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def atomic(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(path)
def bitmap_bytes(h,w):
    return 8*((math.comb(h+w,h)+63)//64)
def working_bitmap_bytes(h,w,streaming=True):
    if not streaming:return bitmap_bytes(h,w)
    return 8*((math.comb(h+w-2,h-1)+63)//64) if w>1 else 0
def peak_bytes(h,w,streaming=True,deferred=True):
    auxiliary=8*((math.comb(h+w-1,h-1)+63)//64)+8
    # Decoder plus a conservative allowance for opening summaries and output.
    work=working_bitmap_bytes(h,w,streaming)
    major=max(auxiliary,2*work) if streaming and deferred else work+auxiliary
    return major+256*1024+(1024*1024+64*1024 if streaming else 0)

def parse_results(path,h,w):
    found={}
    for line in path.read_text().splitlines():
        match=RE_LINE.match(line)
        if not match:continue
        r,c=int(match[1]),int(match[2]);body=match[3]
        moves=sorted([list(map(int,p)) for p in RE_MOVE.findall(body)])
        if RE_MOVE.sub('',body).strip():raise ValueError('Unparsed move text')
        if not (1<=r<=h and 1<=c<=w):raise ValueError('Out-of-bounds rectangle')
        if (r,c) in found:raise ValueError('Duplicate rectangle')
        if any(not(0<=i<r and 0<=j<c) or (i,j)==(0,0) for i,j in moves):raise ValueError('Illegal opening')
        if bool(moves)==((r,c)==(1,1)):raise ValueError('Rectangle answer contradicts strategy stealing')
        found[(r,c)]=moves
    if len(found)!=h*w:raise ValueError('Incomplete rectangle output')
    return found

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--solver',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--no-job-time-limit',action='store_true',help='Disable per-job timeout and ignore control.json time limits')
    p.add_argument('--seconds',type=int,default=3600);p.add_argument('--job-seconds',type=int,default=300)
    p.add_argument('--memory-gib',type=float,default=8);p.add_argument('--workers',type=int,default=2)
    p.add_argument('--quick-first',action='store_true',help='Uncovered rectangles in ascending state count, excluding overlapping active bounds')
    p.add_argument('--extra-results',type=Path)
    p.add_argument('--only',help='Run only this HxW rectangle')
    p.add_argument('--stop-file',type=Path,help='Separate stop marker for a dedicated job')
    p.add_argument('--solver-arg',action='append',default=[])
    p.add_argument('--recursive',action='store_true',help='Exact 128-bit recursive engine; requires --only')
    p.add_argument('--cache-mib',type=int)
    p.add_argument('--checkpoint',type=int,help='Experimental segmented binary: fixed checkpoint width; requires --only')
    p.add_argument('--eager-absorption',action='store_true',help='Use separate streaming work and eagerly expanded mask')
    p.add_argument('--retain-positions',action='store_true',help='Use the original full retained-position bitmap instead of streaming')
    p.add_argument('--retry-timeouts',action='store_true',help='Retry earlier timeouts, for example with one worker')
    p.add_argument('--unbounded',action='store_true',help='No global deadline; stop when the feasible queue finishes or STOP is written')
    p.add_argument('--plotter',type=Path);p.add_argument('--reference',type=Path);p.add_argument('--reference-source',type=Path)
    args=p.parse_args()
    if min(args.seconds,args.job_seconds,args.memory_gib,args.workers)<=0:p.error('Budgets must be positive')
    if args.no_job_time_limit:args.job_seconds=None
    streaming=not args.retain_positions
    deferred=streaming and not args.eager_absorption
    forward_mode='streaming-deferred' if deferred else 'streaming-eager' if streaming else 'retained'
    if args.checkpoint is not None and (not args.only or args.checkpoint<1):p.error('--checkpoint requires --only and a positive width')
    forward_mode=f'checkpoint-segmented-{args.checkpoint}' if args.checkpoint else forward_mode
    if args.recursive:
        if not args.only or args.checkpoint:p.error('Recursive mode requires --only and no checkpoint')
        if args.cache_mib is not None and args.cache_mib<=0:p.error('Invalid cache budget')
        forward_mode='recursive-128'
    work_bytes=lambda h,w:8*((math.comb(h-1+args.checkpoint,h-1)+63)//64) if args.checkpoint else working_bitmap_bytes(h,w,streaming)
    estimate_peak=lambda h,w:2*work_bytes(h,w)+64*1024*1024 if args.checkpoint else peak_bytes(h,w,streaming,deferred)
    if args.recursive:
        work_bytes=lambda h,w:(math.comb(h+w,h)+3)//4
        estimate_peak=lambda h,w:(args.cache_mib*1024**2 if args.cache_mib else work_bytes(h,w))+64*1024**2
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True);solver=args.solver.resolve()
    stop_file=args.stop_file.resolve() if args.stop_file else out/'STOP'
    control_path=out/'control.json'
    def refresh_limit():
        if args.no_job_time_limit:return
        if control_path.exists():
            limit=json.loads(control_path.read_text()).get('job_seconds',args.job_seconds)
            if type(limit) is not int or limit<=0:raise ValueError('Invalid per-job time limit')
            args.job_seconds=limit
    refresh_limit()
    started=time.monotonic();deadline=float('inf') if args.unbounded else started+args.seconds
    previous=json.loads((out/'results.json').read_text()) if (out/'results.json').exists() else {'boards':[]}
    boards={(b['height'],b['width']):b for b in previous['boards']}
    if args.extra_results and args.extra_results.exists():
        for b in json.loads(args.extra_results.read_text())['boards']:
            key=(b['height'],b['width'])
            if key in boards and boards[key]['moves']!=b['moves']:raise ValueError('Conflicting auxiliary result')
            boards[key]=b
    blocked=set()
    if (out/'events.jsonl').exists():
        for line in (out/'events.jsonl').read_text().splitlines():
            if not line.strip():continue
            event=json.loads(line)
            if event.get('state')=='timeout' and not args.retry_timeouts:blocked.add((event['height'],event['width']))
    previous_manifest=json.loads((out/'manifest.json').read_text()) if (out/'manifest.json').exists() else {}
    memory=int(args.memory_gib*1024**3);jobs=[];planned=set();active=[]
    def add(h,w,reason):
        while (h,w) in blocked and w>=h:
            w-=1;reason='smaller width after earlier timeout'
        if w<h:return
        if (h,w) in planned or estimate_peak(h,w)>memory or (h+w>128 if args.recursive else h>63 or w>(63 if args.checkpoint else 10000) or math.comb(h+w,h)>2**64-64):return
        planned.add((h,w));jobs.append({'height':h,'width':w,'reason':reason,'state':'pending','states':math.comb(h+w,h),'bitmap_bytes':work_bytes(h,w),'full_bitmap_bytes':bitmap_bytes(h,w),'estimated_bitmap_total_bytes':estimate_peak(h,w),'forward_mode':forward_mode})
    if args.only:
        h,w=map(int,args.only.lower().split('x'))
        if h<1 or w<h or (h+w>128 if args.recursive else h>63 or w>(63 if args.checkpoint else 10000) or math.comb(h+w,h)>2**64-64):p.error('Invalid dedicated HxW rectangle')
        if not args.recursive and (h>63 or w>(63 if args.checkpoint else 10000) or math.comb(h+w,h)>2**64-64):p.error('Forward rank/dimension limit exceeded')
        if args.checkpoint and args.checkpoint>=w:p.error('Checkpoint must be smaller than width')
        add(h,w,'explicit dedicated rectangle')
        if not jobs:p.error('Dedicated rectangle exceeds memory budget or is blocked; use --retry-timeouts when appropriate')
    elif args.quick_first:
        for h in range(4,32):
            for w in range(h,64-h):
                if (h,w) not in boards:add(h,w,'quick first: ascending full-state count')
        jobs.sort(key=lambda j:j['states'])
    else:
        add(8,32,'quick baseline and old-figure overlap')
        for h in range(1,10):add(h,63-h,'wide aspect ratios at encoding boundary')
        for h,w in [(10,42),(12,28),(14,24),(16,22),(18,18)]:add(h,w,'coverage milestone')
        frontier=[]
        for h in range(10,32):
            valid=[w for w in range(h,64-h) if estimate_peak(h,w)<=memory]
            if valid:frontier.append((h,max(valid)))
        for h,w in sorted(frontier,reverse=True):add(h,w,'memory-bounded frontier')
    metadata={'started_at':utc(),'budget_seconds':None if args.unbounded else args.seconds,'per_job_limit_seconds':args.job_seconds,'workers':args.workers,'per_job_bitmap_cap_gib':args.memory_gib,'solver':str(solver),'solver_sha256':hashlib.sha256(solver.read_bytes()).hexdigest(),'pid':os.getpid(),'reference_comparison':'benchmark.json; separate serial matched catalog task, not concurrent survey job timing','priority':'ascending state count; incomparable concurrent jobs' if args.quick_first else 'original boundary order','coordinates':'zero-based; (0,0) poison','transpose':'exact symmetry, marked as derived; no guessed cells'}
    metadata['forward_mode']=forward_mode
    metadata['unbounded']=args.unbounded
    metadata['campaign_started_at']=previous_manifest.get('campaign_started_at',previous_manifest.get('started_at',metadata['started_at']))
    metadata['campaign_budget_seconds']=None if args.unbounded else previous_manifest.get('campaign_budget_seconds',previous_manifest.get('budget_seconds',args.seconds))
    atomic(out/'manifest.json',metadata);atomic(out/'plan.json',{'jobs':jobs})
    dirty=True;last_plot=0
    def persist(state):
        nonlocal dirty,last_plot
        now=time.monotonic()
        if dirty:
            atomic(out/'results.json',{'metadata':metadata,'updated_at':utc(),'boards':sorted(boards.values(),key=lambda b:(b['height'],b['width']))});dirty=False
        atomic(out/'status.json',{'state':state,'updated_at':utc(),'started_at':metadata['started_at'],'budget_seconds':None if args.unbounded else args.seconds,'elapsed_seconds':now-started,'remaining_seconds':None if args.unbounded else max(0,deadline-now),'confirmed_boards':len(boards),'active':[{'height':a['job']['height'],'width':a['job']['width'],'pid':a['proc'].pid,'elapsed_seconds':now-a['start']} for a in active],'jobs':jobs})
        if args.plotter and (now-last_plot>=30 or state!='running'):
            with (out/'plot.log').open('a') as log:
                try:subprocess.run(['python3',str(args.plotter.resolve()),'--results',str(out/'results.json'),'--status',str(out/'status.json'),'--output-dir',str(out)],stdout=log,stderr=log,timeout=25,check=True)
                except Exception as e:log.write(str(e)+'\n')
            last_plot=time.monotonic()
    persist('running')
    # A serial matched reference comparison is separate from the multi-job survey.
    if args.reference and args.reference_source:
        cmd=['python3',str(Path(__file__).with_name('compare_forward.py')),'--reference',str(args.reference.resolve()),'--reference-source',str(args.reference_source.resolve()),'--solver',str(solver),'--board','10x32','--repeats','3','--report',str(out/'benchmark.json'),'--reference-build-description','GCC13.3 -O3 -DNDEBUG -march=native -flto C++17, one worker','--solver-build-description','GCC13.3 Release -O3 -DNDEBUG -march=native -flto C++20, one worker']
        with (out/'benchmark.log').open('w') as log:
            try:subprocess.run(cmd,stdout=log,stderr=log,timeout=min(180,max(1,deadline-time.monotonic())),check=True)
            except Exception as e:log.write(str(e)+'\n')
    try:
        while time.monotonic()<deadline and not stop_file.exists():
            refresh_limit()
            if metadata['per_job_limit_seconds']!=args.job_seconds:
                metadata['per_job_limit_seconds']=args.job_seconds
                atomic(out/'manifest.json',metadata)
            now=time.monotonic()
            for item in list(active):
                proc=item['proc'];job=item['job'];code=proc.poll()
                if code is None and args.job_seconds is not None and now-item['start']>=args.job_seconds:
                    os.killpg(proc.pid,signal.SIGTERM);job['state']='timeout'
                    try:proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                    code=proc.returncode
                if code is None:continue
                item['log'].close();job['elapsed_seconds']=time.monotonic()-item['start'];job['returncode']=code
                if code==0:
                    try:
                        h,w=job['height'],job['width'];found=parse_results(item['path'],h,w)
                        updates={}
                        for (r,c),moves in found.items():
                            for rr,cc,mm,tr in [(r,c,moves,False),(c,r,sorted([[b,a] for a,b in moves]),True)]:
                                old=updates.get((rr,cc),boards.get((rr,cc)))
                                if old and old['moves']!=mm:raise ValueError(f'Conflicting answer at {rr}x{cc}')
                                if not old or (old.get('derived_transpose') and not tr):updates[(rr,cc)]={'height':rr,'width':cc,'moves':mm,'source_job':f'{h}x{w}','derived_transpose':tr}
                        metric=out/f'{h}x{w}.rss';rss_value=int(metric.read_text().strip())
                        if rss_value<=0:raise ValueError('Invalid peak RSS measurement')
                        boards.update(updates);dirty=True;job['state']='done';job['new_or_refined_records']=len(updates)
                        job['max_rss_kib']=rss_value
                    except Exception as e:job['state']='failed';job['error']=str(e)
                elif job['state']!='timeout':job['state']='failed'
                with (out/'events.jsonl').open('a') as log:log.write(json.dumps({'at':utc(),**job})+'\n')
                active.remove(item);print(utc(),job['height'],job['width'],job['state'],'records',len(boards),flush=True)
            # Small-to-large seeds, followed by maximal feasible aspect-ratio frontier.
            while len(active)<args.workers:
                job=None
                for candidate in jobs:
                    if candidate['state']!='pending':continue
                    h,w=candidate['height'],candidate['width']
                    if all((r,c) in boards for r in range(1,h+1) for c in range(1,w+1)):
                        candidate['state']='covered';continue
                    if args.quick_first and any(
                        (h<=a['job']['height'] and w<=a['job']['width']) or
                        (h>=a['job']['height'] and w>=a['job']['width']) for a in active):
                        continue
                    job=candidate;break
                if job is None:break
                h,w=job['height'],job['width']
                # Retain at least 8GiB MemAvailable for the desktop and other tasks.
                available=next(int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
                if available<estimate_peak(h,w)+8*1024**3:break
                path=out/f'{h}x{w}.stdout';log=path.open('w');rss=out/f'{h}x{w}.rss'
                cmd=['/usr/bin/time','-f','%M','-o',str(rss),'nice','-n','5',str(solver),'--max',str(h),str(w),'--bitmap-mib',str(max(1,(work_bytes(h,w)+1048575)//1048576)),'--streaming' if streaming else '--retain-positions',*(['--deferred-absorption' if deferred else '--eager-absorption'] if streaming else []),*args.solver_arg]
                if args.recursive:
                    cmd=['/usr/bin/time','-f','%M','-o',str(rss),'nice','-n','5',str(solver),'--yes','--max',str(h),str(w),'--no-cache']
                    if args.cache_mib:cmd+=['--cache-mib',str(args.cache_mib)]
                if args.checkpoint:
                    scratch=out/'scratch';scratch.mkdir(exist_ok=True)
                    cmd=['/usr/bin/time','-f','%M','-o',str(rss),'nice','-n','5',str(solver),'--max',str(h),str(w),'--checkpoint',str(args.checkpoint),'--memory-bytes',str(memory),'--scratch-dir',str(scratch),*args.solver_arg]
                proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                job['state']='running';job['started_at']=utc();job['command']=cmd
                active.append({'proc':proc,'job':job,'log':log,'path':path,'start':time.monotonic()})
            persist('running')
            if not active and all(j['state']!='pending' for j in jobs):break
            time.sleep(1)
    finally:
        for item in active:
            proc=item['proc']
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
            item['log'].close();item['job']['state']='interrupted';item['job']['elapsed_seconds']=time.monotonic()-item['start']
        active.clear()
        final='stopped' if stop_file.exists() else 'budget_expired' if time.monotonic()>=deadline else 'complete'
        persist(final);print(utc(),final,'confirmed boards',len(boards),flush=True)
if __name__=='__main__':main()
