"""Exact catalog and every rectangular opening check for experimental C++ segmentation."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from verify_checkpoint_segments import oracle, shapes, boundary_bytes


def openings(text):
    answer = {}
    for line in text.splitlines():
        m = re.match(r'n=(\d+),\s*m=(\d+)', line)
        if m:
            answer[tuple(map(int,m.groups()))] = sorted(tuple(map(int,p)) for p in re.findall(r'\((\d+),\s*(\d+)\)',line))
    return answer


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--rank-replay',action='store_true')
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--segmented',required=True,type=Path)
    p.add_argument('--solver',required=True,type=Path)
    p.add_argument('--reference',type=Path)
    p.add_argument('--reference-source',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args(); checks=[]; references=[]
    if a.reference:
        if not a.reference_source: p.error('--reference-source is required with --reference')
        assert hashlib.sha256(a.reference_source.read_bytes()).hexdigest()=='bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6'

    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        for h,w in [(1,5),(2,6),(3,6),(4,5),(5,5),(6,4),(6,7),(7,8),(1,62),(2,61),(61,2)]:
            expected=root/'expected.bin'
            stdout=subprocess.check_output([str(a.solver.resolve()),'--max',str(h),str(w),'--catalog',str(expected)],text=True)
            raw=expected.read_bytes(); expected.unlink(); answers=openings(stdout)
            assert len(answers)==h*w
            if h<=7 and w<=8:
                # Independent recursive oracle, separate from the forward engine.
                digest,count=oracle(h,w)
                assert len(raw)==8*count
                profiles={boundary_bytes(s):bytes(s) for s in shapes(h,w) if s[0]}
                ordered=b''.join(profiles[raw[i:i+8]] for i in range(0,len(raw),8))
                assert hashlib.sha256(ordered).hexdigest()==digest
            if a.reference and h<=32:
                ref=root/'reference.bin'
                subprocess.run([str(a.reference.resolve()),str(w),str(h),'1','1048576',str(ref)],check=True,stdout=subprocess.PIPE)
                assert ref.read_bytes()==raw
                ref.unlink();references.append([h,w])
            configurations=[(c,b) for c in range(1,w) for b in [1,7,64]] if w<=6 else [(1,7),(w-1,1),(w-1,63),(w-1,64),(w-1,65),(w-1,None)]
            for c,b in configurations:
                catalog=root/'segmented.bin'
                cmd=[str(a.segmented.resolve()),'--max',str(h),str(w),'--checkpoint',str(c),'--scratch-dir',str(root),'--catalog',str(catalog)]
                if a.rank_replay:cmd+=['--rank-replay']
                if a.workers!=1:cmd+=['--workers',str(a.workers),'--replay-batch-keys','1']
                if b is not None:cmd+=['--chunk-bits',str(b)]
                # A chunk can use padding bits of the checkpoint work allocation.
                import math
                capacity=((math.comb(h-1+c,h-1)+63)//64)*64
                if b and b>capacity:continue
                result=subprocess.run(cmd,check=True,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                assert catalog.read_bytes()==raw,(h,w,c,b,'catalog')
                assert openings(result.stdout)==answers,(h,w,c,b,'openings')
                arena=int(re.search(r'Peak bitmap arena bytes: (\d+)',result.stdout)[1])
                assert arena==2*(capacity//8)
                catalog.unlink()
                assert not list(root.glob('chomp-replay-*'))
                checks.append(dict(workers=a.workers,replay_batch_keys=1 if a.workers!=1 else None,height=h,width=w,checkpoint=c,chunk_bits=b,arena_bytes=arena,catalog_sha256=hashlib.sha256(raw).hexdigest(),all_openings_match=True))
        if a.rank_replay:
            for h,w,c in [(2,63,60),(3,62,60),(62,2,1)]:
                expected=openings(subprocess.check_output([str(a.solver.resolve()),'--max',str(h),str(w)],text=True))
                for chunk in [1,7,63,64]:
                    out=subprocess.run([str(a.segmented.resolve()),'--max',str(h),str(w),'--checkpoint',str(c),'--chunk-bits',str(chunk),'--rank-replay'],check=True,capture_output=True,text=True)
                    assert openings(out.stdout)==expected,(h,w,c,chunk)
                    checks.append(dict(height=h,width=w,checkpoint=c,chunk_bits=chunk,all_openings_match=True,wide=True))
            refused=root/'wide.bin'
            out=subprocess.run([str(a.segmented.resolve()),'--max','3','62','--checkpoint','60','--catalog',str(refused)],capture_output=True)
            assert out.returncode!=0 and not refused.exists()
            out=subprocess.run([str(a.segmented.resolve()),'--max','40','40','--checkpoint','1'],capture_output=True)
            assert out.returncode!=0
        for args in [['--memory-bytes','1'],['--scratch-dir',str(root/'missing')]]:
            failed=subprocess.run([str(a.segmented.resolve()),'--max','3','4','--checkpoint','2',*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            assert failed.returncode!=0
    # Force a real replay-file write failure without filling a filesystem.
    import resource, signal
    def limit_file():
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE,(8,8))
    failed=subprocess.run([str(a.segmented.resolve()),'--max','6','7','--checkpoint','1'],
                          preexec_fn=limit_file,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    assert failed.returncode!=0 and b'Replay' in failed.stderr
    assert not openings(failed.stdout.decode())
    result={'purpose' :'correctness and allocation checks, not performance measurements',
            'rank_replay':a.rank_replay,'cpp_checks':checks,'chomp_fast_catalog_boards':references,
            'reference_commit':'5441d3ca283c250b4334b74b203be42690ac7892' if a.reference else None,
            'reference_binary_sha256':hashlib.sha256(a.reference.read_bytes()).hexdigest() if a.reference else None,
            'reference_height_over_32':'unsupported, 61x2 uses repository solver',
            'failure_checks':['insufficient memory budget','scratch creation failure','replay write/flush failure, no final openings']}
    text=json.dumps(result,indent=2)+'\n'
    if a.output:a.output.write_text(text)
    else:print(text,end='')

if __name__=='__main__': main()
