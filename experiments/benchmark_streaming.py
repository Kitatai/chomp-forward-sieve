import argparse,hashlib,json,math,os,re,signal,statistics,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description='Serial complete-catalog benchmark for streaming forward sieve')
for name in ['before','after','reference','reference-source','opening-checker','work-dir']:p.add_argument('--'+name,required=True,type=Path)
p.add_argument('--repetitions',type=int,default=5)
p.add_argument('--board',action='append',help='HxW, repeat for several boards')
p.add_argument('--all-openings',action='store_true',help='Use --max and compare all subrectangle openings')
a=p.parse_args()
if a.repetitions<1:p.error('repetitions must be positive')
boards=[tuple(map(int,x.lower().split('x'))) for x in a.board] if a.board else [(10,32),(12,24),(16,17)]
if any(h<1 or h>32 or w<1 or h+w>63 or 8*((math.comb(h+w,h)+63)//64)>256*1024**2 for h,w in boards):p.error('Matched benchmark boards must fit a 256 MiB full bitmap')
D=a.work_dir.resolve();D.mkdir(parents=True,exist_ok=True)
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
assert digest(a.reference_source)=='bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6'
cpu=2 if 2 in os.sched_getaffinity(0) else min(os.sched_getaffinity(0))
variants={'before':a.before.resolve(),'retained':a.after.resolve(),'streaming':a.after.resolve(),'chomp_fast':a.reference.resolve()}
report={'date_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'cpu':'Intel Core i7-13700K','logical_cpu':cpu,'workers':1,'repetitions':a.repetitions,'source_commit':'cfc20dfdd8ffc3b4fd673eeda175d2f74f72bab2','scope':'process launch-to-exit including allocation, all enumeration and full raw P catalog output; validation excluded','build':'GCC13.3 -O3 -DNDEBUG -march=native LTO; ours C++20, chomp-fast C++17','reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892','reference_source_sha256':digest(a.reference_source),'binary_sha256':{k:digest(v) for k,v in variants.items()},'background_survey':'stopped; STOP persists; no 20x21 search','scope_note':'All modes output every P position. Ours additionally output the target rectangle opening; reference opening extraction is checked outside timing. Streaming retains requested openings, not arbitrary position-query history.','all_subrectangle_openings':a.all_openings,'boards':[]}
for h,w in boards:
 board={'height':h,'width':w,'states':math.comb(h+w,h),'samples':{k:[] for k in variants}}
 expected_hash=None;expected_moves=None;expected_all=None
 for rep in range(a.repetitions):
  names=list(variants);names=names[rep%len(names):]+names[:rep%len(names)]
  for name in names:
   cat=D/f'{h}x{w}-{name}.bin';rss=D/'time.txt';cat.unlink(missing_ok=True)
   if name=='chomp_fast':args=[str(w),str(h),'1',str(256*1024**2),str(cat)]
   else:
    args=['--max' if a.all_openings else '--board',str(h),str(w),'--bitmap-mib','256','--catalog',str(cat)]
    if name=='streaming':args+=['--streaming']
    elif name=='retained':args+=['--retain-positions']
   cmd=['taskset','-c',str(cpu),'/usr/bin/time','-f','%M %U %S','-o',str(rss),str(variants[name]),*args]
   began=time.perf_counter();proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
   try:stdout,stderr=proc.communicate(timeout=120)
   except subprocess.TimeoutExpired:
    os.killpg(proc.pid,signal.SIGKILL);proc.communicate();raise
   wall=time.perf_counter()-began
   if proc.returncode:raise RuntimeError(stderr)
   mx,us,sy=map(float,rss.read_text().split());sample={'seconds':wall,'max_rss_kib':int(mx),'user_seconds':us,'system_seconds':sy}
   sha=digest(cat)
   if expected_hash is None:expected_hash=sha
   assert sha==expected_hash,(h,w,name,'complete catalog byte mismatch')
   if name=='chomp_fast':
    check=json.loads(subprocess.check_output([str(a.opening_checker.resolve()),str(h),str(w),str(cat)],text=True));moves=check['moves']
   else:
    line=next(x for x in stdout.splitlines() if x.startswith(f'n={h}, m={w}:'))
    moves=[list(map(int,m)) for m in re.findall(r'\((\d+),\s*(\d+)\)',line)]
   if a.all_openings and name!='chomp_fast':
    all_lines=[x for x in stdout.splitlines() if x.startswith('n=')]
    assert len(all_lines)==h*w
    if expected_all is None:expected_all=all_lines
    assert all_lines==expected_all,(h,w,name,'subrectangle openings mismatch')
   moves=sorted(moves)
   if expected_moves is None:expected_moves=moves
   assert moves==expected_moves,(h,w,name,moves,expected_moves)
   board['P_positions']=cat.stat().st_size//8;sample['catalog_sha256']=sha
   for label,key in [('Absorption bitmap bytes: ','absorption_bytes')]:
    for line in stdout.splitlines():
     if line.startswith(label):sample[key]=int(line[len(label):])
   board['samples'][name].append(sample);cat.unlink()
  print('finished',h,w,'repeat',rep+1,flush=True)
 board['moves']=expected_moves
 board['summary']={name:{'median_seconds':statistics.median(x['seconds'] for x in samples),'min_seconds':min(x['seconds'] for x in samples),'max_seconds':max(x['seconds'] for x in samples),'median_max_rss_kib':statistics.median(x['max_rss_kib'] for x in samples)} for name,samples in board['samples'].items()}
 report['boards'].append(board);(D/'results.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'board':[h,w],**board['summary']}),flush=True)
