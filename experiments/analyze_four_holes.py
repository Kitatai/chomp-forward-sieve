import collections,hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'results/research/four-row-holes-1000.json';x=json.loads(p.read_text());z=x['boards'];stats=collections.Counter();terminal=[];bholes=[];single=[];noninterval=[]
for a in z:
 n=a['n'];h=a['holes'];lp=[s for r,s in a['matching'] if r==n-1]
 assert lp==h[:1],('first-hole',n,lp,h)
 assert a['C']==h[1:2],('second-hole',n,a['C'],h)
 if h and h[-1]!=n-1:terminal.append(n)
 if a['B'] and h:bholes.append(n)
 if len(h)==1:single.append(n)
 if h and h!=list(range(h[0],h[-1]+1)):noninterval.append(n)
 stats['nonempty' if h else 'empty']+=1
 stats['first_second_verified']+=1
 # E(n-1) is exactly A or B with diagonal <=n-2 (root's proved endpoint lemma).
 endpointE=(n-1 not in h)
 endpointR=bool(a['A']) or bool(a['B'] and a['B'][0]<=n-2)
 if n>=2:assert endpointE==endpointR,('endpoint',n,h,a['A'],a['B'])
assert not terminal and not bholes and not single
assert z[18]['holes']==[14,16,17,18],z[18]
report={'scope':'Finite exhaustive verification n=1..1000; terminal-hole and B-empty are not unbounded proofs',
 'raw_path':str(p),'raw_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
 'cpp_path':'experiments/four_row_holes.cpp','cpp_sha256':hashlib.sha256((Path(__file__).resolve().parent/'four_row_holes.cpp').read_bytes()).hexdigest(),
 'first_hole_equals_LP':True,'second_hole_equals_C':True,'checked_boards':1000,
 'holes_empty':stats['empty'],'holes_nonempty':stats['nonempty'],
 'terminal_hole_failures':terminal,'B_with_nonempty_holes_failures':bholes,'B_boards_checked':sum(bool(a['B']) for a in z),
 'singleton_hole_cases':single,'noninterval_hole_cases_count':len(noninterval),'first_noninterval_n':noninterval[0] if noninterval else None,
 'n19_holes':z[18]['holes'],'endpoint_lemma_checked_boards':999,
 'note':'First/second-hole and endpoint equalities are machine checks of parent-proved reductions. No terminal-hole propagation proof is asserted.'}
# Print report; callers choose an output destination.
print(json.dumps(report,indent=2))
