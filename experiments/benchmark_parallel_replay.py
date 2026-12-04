"""Serial, rotated-order full-catalog benchmark; validation is outside timing."""
import argparse,hashlib,json,re,statistics,subprocess,tempfile,time
from pathlib import Path


def equal(a,b):
    with a.open('rb') as x,b.open('rb') as y:
        while True:
            u=x.read(1024*1024);v=y.read(1024*1024)
            if u!=v:return False
            if not u:return True


def main():
    p=argparse.ArgumentParser();p.add_argument('--solver',type=Path,required=True)
    p.add_argument('--previous',type=Path,required=True);p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--reference-source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--board',action='append',default=[]);p.add_argument('--repeats',type=int,default=3)
    a=p.parse_args();assert hashlib.sha256(a.reference_source.read_bytes()).hexdigest()=='bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6'
    rows=[]
    report={'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892',
        'source_sha256':hashlib.sha256(a.reference_source.read_bytes()).hexdigest(),
        'binary_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in [('solver',a.solver),('previous',a.previous),('reference',a.reference)]},
        'build':'GCC13.3 -O3 -DNDEBUG -march=native LTO; ours C++20, reference C++17 pthread',
        'scope':'process start to exit, full P catalog output; ours additionally all subrectangle openings; validation outside timing',
        'repetitions':a.repeats,'order':'rotated serial execution; background survey SIGSTOP, no concurrent builds',
        'affinity':{'1':[2],'4':[2,4,6,8],'8':[0,2,4,6,8,10,12,14]},'runs':rows}
    modes=[('previous',1),('ours',1),('ours',4),('ours',8),('reference-full',1),('reference-segmented',1),('reference-segmented',4),('reference-segmented',8)]
    with tempfile.TemporaryDirectory(prefix='chomp-parallel-benchmark-') as temp:
        root=Path(temp)
        for board in (a.board or ['14x15','16x17']):
            h,w=map(int,board.split('x'));c=w-2;gold=root/'gold.bin';gold.unlink(missing_ok=True);opening=None
            for rep in range(a.repeats):
                order=modes[rep:]+modes[:rep]
                for mode,workers in order:
                    cat=root/'catalog.bin';cat.unlink(missing_ok=True);out=root/'stdout';err=root/'stderr';metric=root/'metric'
                    cpus=report['affinity'][str(workers)]
                    if mode.startswith('reference'):
                        # Single segment where possible, bounded to reference's 1 GiB cap.
                        size=min(1024**3,8*((__import__('math').comb(h+w,h)+63)//64)) if mode=='reference-full' else 8*((__import__('math').comb(h-1+c,h-1)+63)//64)
                        cmd=[str(a.reference.resolve()),str(w),str(h),str(workers),str(size),str(cat)]
                    else:
                        binary=a.previous if mode=='previous' else a.solver
                        cmd=[str(binary.resolve()),'--max',str(h),str(w),'--checkpoint',str(c),'--catalog',str(cat)]
                        if mode=='ours':cmd+=['--workers',str(workers)]
                    cmd=['taskset','-c',','.join(map(str,cpus)),'/usr/bin/time','-f','%M %U %S','-o',str(metric),*cmd]
                    start=time.perf_counter()
                    with out.open('w') as stdout,err.open('w') as stderr:
                        subprocess.run(cmd,check=True,stdout=stdout,stderr=stderr)
                    elapsed=time.perf_counter()-start
                    rss,user,system=map(float,metric.read_text().split());text=out.read_text()
                    if not gold.exists():cat.replace(gold)
                    else:assert equal(cat,gold),(board,mode,workers,'catalog mismatch')
                    initial=[line for line in text.splitlines() if line.startswith('n=')]
                    if not mode.startswith('reference'):
                        assert len(initial)==h*w
                        if opening is None:opening=initial
                        assert initial==opening,(board,mode,workers,'opening mismatch')
                    phase=re.search(r'Timing: prefix=(\S+) seed=(\S+) replay=(\S+) discovery=(\S+) workers=(\d+)',text)
                    row=dict(board=board,checkpoint=c,mode=mode,workers=workers,repetition=rep,
                             wall_seconds=elapsed,max_rss_kib=int(rss),user_seconds=user,system_seconds=system,
                             catalog_bytes=gold.stat().st_size,catalog_verified_byte_for_byte=True,all_openings_match=not mode.startswith('reference'))
                    if phase:row['phases_seconds']=dict(zip(['prefix','seed','replay','discovery'],map(float,phase.groups()[:4])))
                    rows.append(row);a.output.write_text(json.dumps(report,indent=2)+'\n')
                    print(board,mode,workers,'rep',rep,'wall',round(elapsed,4),'RSS KiB',int(rss),row.get('phases_seconds',''),flush=True)
    medians=[]
    for board in sorted(set(r['board'] for r in rows)):
        for mode,workers in modes:
            group=[r for r in rows if (r['board'],r['mode'],r['workers'])==(board,mode,workers)]
            if not group:continue
            m=dict(board=board,mode=mode,workers=workers,wall_seconds=statistics.median(r['wall_seconds'] for r in group),max_rss_kib=statistics.median(r['max_rss_kib'] for r in group))
            if 'phases_seconds' in group[0]:m['phases_seconds']={key:statistics.median(r['phases_seconds'][key] for r in group) for key in group[0]['phases_seconds']}
            medians.append(m)
    report['medians']=medians;a.output.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
