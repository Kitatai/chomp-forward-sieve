import argparse,array,hashlib,json,math,os,re,statistics,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description="Serial before/after projection benchmark with pinned reference comparison")
for name in ['before','after','forward','reference','reference-source','opening-checker','work-dir']:
 p.add_argument('--'+name,required=True,type=Path)
p.add_argument('--repetitions',type=int,default=7)
a=p.parse_args()
if a.repetitions<1:p.error('repetitions must be positive')
D=a.work_dir.resolve();D.mkdir(parents=True,exist_ok=True)
affinity=sorted(os.sched_getaffinity(0));cpu=2 if 2 in affinity else affinity[0]
variants={'before':a.before.resolve(),'after':a.after.resolve(),'forward':a.forward.resolve(),'chomp_fast':a.reference.resolve()}
report={'date_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'cpu':'Intel Core i7-13700K','logical_cpu':cpu,'workers':1,'repetitions':a.repetitions,'background_survey':'stopped; STOP persists','scope':'wall process launch-to-exit including initialization and output; no disk persistence, fresh process each sample; validation excluded','build':'GCC 13.3 -O3 -DNDEBUG -march=native LTO; recursive and forward C++20, pinned reference C++17','recursive_grid':[14,16],'recursive_cache_mib':64,'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892','reference_source_sha256':hashlib.sha256(a.reference_source.read_bytes()).hexdigest(),'binary_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in variants.items()},'scope_difference':'recursive before/after: all winning openings only; forward/chomp-fast: complete P catalog plus initial openings (reference openings extracted after timing). Only forward vs chomp-fast has matched enumeration scope.','boards':[]}
for h,w in [(11,12),(12,13),(13,14)]:
 board={'height':h,'width':w,'states':math.comb(h+w,h),'samples':{k:[] for k in variants}}
 expected_moves=None;expected_catalog=None
 for rep in range(a.repetitions):
  names=list(variants)
  names=names[rep%4:]+names[:rep%4]
  for name in names:
   cat=D/f'catalog-{h}-{w}-{name}.bin';rss=D/'time.txt'
   if cat.exists():cat.unlink()
   if name in ['before','after']:args=['--yes','--board',str(h),str(w),'--cache-mib','64']
   elif name=='forward':args=['--board',str(h),str(w),'--bitmap-mib','256','--catalog',str(cat)]
   else:args=[str(w),str(h),'1',str(256*1024**2),str(cat)]
   cmd=['taskset','-c',str(cpu),'/usr/bin/time','-f','%M %U %S','-o',str(rss),str(variants[name]),*args]
   began=time.perf_counter();p=subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=120);wall=time.perf_counter()-began
   mx,us,sy=map(float,rss.read_text().split());sample={'seconds':wall,'max_rss_kib':int(mx),'user_seconds':us,'system_seconds':sy}
   if name=='chomp_fast':
    check=json.loads(subprocess.check_output([str(a.opening_checker.resolve()),str(h),str(w),str(cat)],text=True));moves=check['moves'];board['p_positions']=check['p_positions']
   else:
    line=next(x for x in p.stdout.splitlines() if x.startswith(f'n={h}, m={w}:'))
    moves=[list(map(int,m)) for m in re.findall(r'\((\d+),\s*(\d+)\)',line)]
   moves=sorted(moves)
   if expected_moves is None:expected_moves=moves
   assert moves==expected_moves,(h,w,name,moves,expected_moves)
   if name in ['forward','chomp_fast']:
    a=array.array('Q');a.frombytes(cat.read_bytes());keys=sorted(a)
    digest=hashlib.sha256(array.array('Q',keys).tobytes()).hexdigest()
    if expected_catalog is None:expected_catalog=digest
    assert digest==expected_catalog,(h,w,name,'catalog mismatch')
    sample['sorted_catalog_sha256']=digest
    cat.unlink()
   board['samples'][name].append(sample)
  print('finished',h,w,'repeat',rep+1,flush=True)
 board['moves']=expected_moves
 board['summary']={name:{'median_seconds':statistics.median(x['seconds'] for x in samples),'min_seconds':min(x['seconds'] for x in samples),'max_seconds':max(x['seconds'] for x in samples),'median_max_rss_kib':statistics.median(x['max_rss_kib'] for x in samples)} for name,samples in board['samples'].items()}
 board['before_over_after']=board['summary']['before']['median_seconds']/board['summary']['after']['median_seconds']
 board['reference_over_forward']=board['summary']['chomp_fast']['median_seconds']/board['summary']['forward']['median_seconds']
 report['boards'].append(board)
 (D/'results.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'board':[h,w],**board['summary'],'before_over_after':board['before_over_after']}),flush=True)
