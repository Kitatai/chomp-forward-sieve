#!/usr/bin/env python3
"""Matched full-catalog comparison of reference, default and grouped-core modes."""
import argparse,hashlib,json,math,platform,statistics,subprocess,tempfile,time
from pathlib import Path
from compare_forward import REFERENCE_COMMIT,REFERENCE_SOURCE_SHA256,equal_catalogs

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['reference','reference-source','forward','core','report']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--board',action='append',required=True)
    p.add_argument('--repeats',type=int,default=3)
    p.add_argument('--build-description',required=True)
    args=p.parse_args()
    if args.repeats<1:p.error('repeats must be positive')
    if hashlib.sha256(args.reference_source.read_bytes()).hexdigest()!=REFERENCE_SOURCE_SHA256:p.error('Reference source mismatch')
    report={'reference_commit':REFERENCE_COMMIT,'reference_source_sha256':REFERENCE_SOURCE_SHA256,'build_description':args.build_description,'workers':1,'platform':platform.platform(),'scope':'launch through exit including identical complete canonical raw P catalog; validation excluded','boards':[],'binary_sha256':{r:hashlib.sha256(getattr(args,r).read_bytes()).hexdigest() for r in ['reference','forward','core']}}
    if Path('/proc/cpuinfo').exists():report['cpu']=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
    with tempfile.TemporaryDirectory(prefix='chomp-core-compare-') as tmp:
        root=Path(tmp)
        for board in args.board:
            h,w=map(int,board.lower().split('x'))
            if min(h,w)<1 or h+w>63:p.error('bad board')
            states=math.comb(h+w,h);tailstates=math.comb(h+w-1,h-1);bits=8*((states+63)//64)
            entry={'height':h,'width':w,'states':states,'tail_states':tailstates,'samples':[]}
            roles=['reference','forward','core','core_no_periods']
            for repeat in range(args.repeats):
                paths={r:root/f'{board}-{repeat}-{r}.bin' for r in roles}
                commands={'reference':[str(args.reference.resolve()),str(w),str(h),'1',str(bits),str(paths['reference'])],
                          'forward':[str(args.forward.resolve()),'--board',str(h),str(w),'--bitmap-mib',str(max(1,(bits+1048575)//1048576)),'--catalog',str(paths['forward'])]}
                for role in ['core','core_no_periods']:
                    commands[role]=[str(args.core.resolve()),'--board',str(h),str(w),'--completion-mib',str(max(1,(tailstates+1048575)//1048576)),'--catalog',str(paths[role])]
                    if role=='core_no_periods':commands[role].append('--no-periods')
                sample={};order=roles[repeat%4:]+roles[:repeat%4]
                for role in order:
                    metric=root/'rss';start=time.perf_counter()
                    result=subprocess.run(['/usr/bin/time','-f','%M','-o',str(metric),*commands[role]],capture_output=True,text=True,check=True)
                    sample[role]={'seconds':time.perf_counter()-start,'rss_kib':int(metric.read_text()),'stdout':result.stdout}
                for role in roles[1:]:sample['catalog_sha256']=equal_catalogs(paths['reference'],paths[role])
                answer=lambda s:next(x for x in s.splitlines() if x.startswith('n='))
                for role in ['core','core_no_periods']:assert answer(sample['forward']['stdout'])==answer(sample[role]['stdout'])
                sample['p_positions']=paths['reference'].stat().st_size//8
                for path in paths.values():path.unlink()
                entry['samples'].append(sample)
                print(board,repeat+1,' '.join(f'{r}={sample[r]["seconds"]:.4f}' for r in roles),'all catalogs identical',flush=True)
            entry['medians']={r:{k:statistics.median(s[r][k] for s in entry['samples']) for k in ['seconds','rss_kib']} for r in roles}
            report['boards'].append(entry)
            args.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
