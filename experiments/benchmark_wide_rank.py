#!/usr/bin/env python3
"""Validate wide rank-only forward runs against recorded exact recursive results."""
import argparse,array,hashlib,json,os,re,statistics,subprocess,tempfile,time
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--forward',type=Path,required=True)
p.add_argument('--records',type=Path,required=True)
p.add_argument('--measurements',type=Path,required=True)
p.add_argument('--reference',type=Path,required=True)
p.add_argument('--reference-source',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--repetitions',type=int,default=3)
a=p.parse_args()
raw=a.records.read_bytes();records=json.loads(raw)
expected={(b['height'],b['width']):b['moves'] for b in records['boards']}
measurements=json.loads(a.measurements.read_text())
affinity=sorted(os.sched_getaffinity(0));cpu=12 if 12 in affinity else affinity[0]
reference_hash=hashlib.sha256(a.reference_source.read_bytes()).hexdigest()
assert reference_hash=='bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6'
report={'purpose':'Wide rank-only correctness and resource screening; historical recursive runs are not paired benchmarks.',
        'workers':1,'logical_cpu':cpu,'repetitions':a.repetitions,'background':'Existing 9×60 recursive survey continues separately; no parallel research benchmark overlaps this block.',
        'build':'GCC13.3 Release -O3 -DNDEBUG -march=native LTO C++20; reference C++17 native LTO',
        'timing':'process launch-to-exit wall, including all opening output; initialization included; validation excluded',
        'records_sha256':hashlib.sha256(raw).hexdigest(),'binary_sha256':hashlib.sha256(a.forward.read_bytes()).hexdigest(),
        'source_files_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for pattern in ('src/*.cpp','include/*.hpp','experiments/forward_main.cpp','CMakeLists.txt') for p in Path('.').glob(pattern)},
        'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892','reference_source_sha256':reference_hash,
        'reference_binary_sha256':hashlib.sha256(a.reference.read_bytes()).hexdigest(),'boards':[]}

def sample(cmd,folder,name):
    rss=folder/(name+'.rss');out=folder/(name+'.stdout')
    with out.open('w') as stream:
        began=time.perf_counter()
        subprocess.run(['taskset','-c',str(cpu),'/usr/bin/time','-f','%M %U %S','-o',str(rss),*cmd],stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=300)
        elapsed=time.perf_counter()-began
    mx,user,system=rss.read_text().split()
    return {'wall_seconds':elapsed,'max_rss_kib':int(mx),'user_seconds':float(user),'system_seconds':float(system)},out

def save():
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+'\n')

with tempfile.TemporaryDirectory(prefix='chomp-wide-rank-',dir='/tmp') as temporary:
    d=Path(temporary);supported={}
    for name in ['forward','chomp_fast']:
        cat=d/(name+'.bin')
        cmd=([str(a.forward.resolve()),'--board','8','32','--bitmap-mib','256','--catalog',str(cat)] if name=='forward' else
             [str(a.reference.resolve()),'32','8','1',str(256*1024**2),str(cat)])
        metric,out=sample(cmd,d,name)
        keys=array.array('Q');keys.frombytes(cat.read_bytes());keys=array.array('Q',sorted(keys))
        metric.update(P_positions=len(keys),sorted_catalog_sha256=hashlib.sha256(keys.tobytes()).hexdigest())
        supported[name]=metric
    assert supported['forward']['sorted_catalog_sha256']==supported['chomp_fast']['sorted_catalog_sha256']
    report['supported_reference_check']={'board':[8,32],'repetitions':1,'scope':'Both export complete P catalogs; forward also prints the root openings, reference does not. Not a rigorously matched opening-output speed claim.',**supported}
    save()
    for h,w in [(6,60),(7,60),(8,60)]:
        board={'height':h,'width':w,'output':'all H×W subrectangle opening lists; no P catalog',
               'chomp_fast':'unsupported: pinned reference rejects height + width > 63','samples':[]}
        historical=next((r for r in measurements.get('additional_runs',[]) if (r['height'],r['width'])==(h,w)),None)
        board['historical_recursive_run']=historical
        for rep in range(a.repetitions):
            metric,out=sample([str(a.forward.resolve()),'--max',str(h),str(w),'--bitmap-mib','4096'],d,f'{h}-{rep}')
            found={}
            for line in out.read_text().splitlines():
                m=re.fullmatch(r'n=(\d+), m=(\d+):\s*(.*)',line)
                if not m:continue
                key=(int(m[1]),int(m[2]));moves=sorted([list(map(int,x)) for x in re.findall(r'\((\d+),\s*(\d+)\)',m[3])])
                assert key not in found and moves==expected[key],(key,moves,expected.get(key))
                found[key]=moves
            assert set(found)=={(i,j) for i in range(1,h+1) for j in range(1,w+1)}
            metric['validated_opening_lists']=len(found);board['samples'].append(metric)
            print(json.dumps({'board':[h,w],'rep':rep+1,**metric}),flush=True)
        board['median_wall_seconds']=statistics.median(r['wall_seconds'] for r in board['samples'])
        board['median_peak_rss_kib']=statistics.median(r['max_rss_kib'] for r in board['samples'])
        report['boards'].append(board);save()
