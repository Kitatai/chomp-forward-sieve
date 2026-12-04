import argparse,array,hashlib,json,math,os,re,signal,statistics,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description='Construction-inclusive recursive Durfee benchmark with full-catalog reference comparison')
for name in ['recursive','forward','reference','reference-source','opening-checker','work-dir']:
 p.add_argument('--'+name,required=True,type=Path)
p.add_argument('--repetitions',type=int,default=3)
p.add_argument('--cache-mib',type=int,default=1024)
a=p.parse_args()
if a.repetitions<1:p.error('repetitions must be positive')
D=a.work_dir.resolve();D.mkdir(parents=True,exist_ok=True)
affinity=sorted(os.sched_getaffinity(0));cpu=2 if 2 in affinity else affinity[0]
variants={'recursive_off':a.recursive.resolve(),'recursive_4':a.recursive.resolve(),'forward':a.forward.resolve(),'chomp_fast':a.reference.resolve()}
source_sha=hashlib.sha256(a.reference_source.read_bytes()).hexdigest()
if source_sha!='bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6':raise ValueError('Unexpected reference source')
report={'date_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'cpu':'Intel Core i7-13700K','logical_cpu':cpu,'workers':1,'repetitions':a.repetitions,'background_survey':'stopped; STOP persists','scope':'process launch-to-exit including fresh memo allocation, Durfee construction, query counters and output; validation excluded','build':'GCC 13.3 -O3 -DNDEBUG -march=native LTO; recursive and forward C++20, pinned reference C++17','recursive_grid':[16,18],'recursive_cache_mib':a.cache_mib,'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892','reference_source_sha256':source_sha,'binary_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in variants.items()},'scope_difference':'Recursive variants produce all winning openings only. Forward and chomp-fast produce complete P catalogs; only these two have matched enumeration scope. Reference initial openings extracted after timing.','boards':[]}
for h,w in [(13,15),(14,15)]:
 board={'height':h,'width':w,'states':math.comb(h+w,h),'samples':{k:[] for k in variants}}
 expected_moves=None;expected_catalog=None
 for rep in range(a.repetitions):
  names=list(variants);names=names[rep%len(names):]+names[:rep%len(names)]
  for name in names:
   cat=D/f'catalog-{h}-{w}-{name}.bin';rss=D/'time.txt';cat.unlink(missing_ok=True)
   if name.startswith('recursive_'):
    args=['--yes','--board',str(h),str(w),'--cache-mib',str(a.cache_mib)]
    if name=='recursive_off':args+=['--no-durfee']
    else:args+=['--durfee','4']
   elif name=='forward':args=['--board',str(h),str(w),'--bitmap-mib','256','--catalog',str(cat)]
   else:args=[str(w),str(h),'1',str(256*1024**2),str(cat)]
   cmd=['taskset','-c',str(cpu),'/usr/bin/time','-f','%M %U %S','-o',str(rss),str(variants[name]),*args]
   began=time.perf_counter();proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
   try:
    stdout,stderr=proc.communicate(timeout=180)
   except subprocess.TimeoutExpired:
    os.killpg(proc.pid,signal.SIGKILL);proc.communicate();raise
   wall=time.perf_counter()-began
   if proc.returncode:raise RuntimeError(stderr)
   mx,us,sy=map(float,rss.read_text().split());sample={'seconds':wall,'max_rss_kib':int(mx),'user_seconds':us,'system_seconds':sy}
   for label,key in [('Durfee build seconds: ','durfee_build_seconds'),('Durfee table bytes: ','durfee_table_bytes'),('Durfee hits: ','durfee_hits'),('Durfee D: ','durfee_depth')]:
    for line in stdout.splitlines():
     if line.startswith(label):sample[key]=float(line[len(label):]) if key.endswith('seconds') else int(line[len(label):])
   if name=='chomp_fast':
    check=json.loads(subprocess.check_output([str(a.opening_checker.resolve()),str(h),str(w),str(cat)],text=True));moves=check['moves'];board['p_positions']=check['p_positions']
   else:
    line=next(x for x in stdout.splitlines() if x.startswith(f'n={h}, m={w}:'))
    moves=[list(map(int,m)) for m in re.findall(r'\((\d+),\s*(\d+)\)',line)]
   moves=sorted(moves)
   if expected_moves is None:expected_moves=moves
   assert moves==expected_moves,(h,w,name,moves,expected_moves)
   if name in ['forward','chomp_fast']:
    keys=array.array('Q');keys.frombytes(cat.read_bytes());digest=hashlib.sha256(array.array('Q',sorted(keys)).tobytes()).hexdigest()
    if expected_catalog is None:expected_catalog=digest
    assert digest==expected_catalog,(h,w,name,'catalog mismatch')
    sample['sorted_catalog_sha256']=digest;cat.unlink()
   board['samples'][name].append(sample)
  print('finished',h,w,'repeat',rep+1,flush=True)
 board['moves']=expected_moves
 board['summary']={name:{'median_seconds':statistics.median(x['seconds'] for x in samples),'min_seconds':min(x['seconds'] for x in samples),'max_seconds':max(x['seconds'] for x in samples),'median_max_rss_kib':statistics.median(x['max_rss_kib'] for x in samples),**({'median_durfee_build_seconds':statistics.median(x['durfee_build_seconds'] for x in samples),'durfee_table_bytes':samples[0]['durfee_table_bytes'],'durfee_hits':samples[0]['durfee_hits']} if 'durfee_hits' in samples[0] else {})} for name,samples in board['samples'].items()}
 report['boards'].append(board);(D/'results.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'board':[h,w],**board['summary']}),flush=True)
