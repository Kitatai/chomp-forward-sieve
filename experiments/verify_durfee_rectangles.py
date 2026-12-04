"""Independent P/N and optional chomp-fast checks of shifted Durfee classes."""
from functools import cache
from math import comb
from pathlib import Path
import array,json,subprocess,sys,tempfile

def C(n,k):return comb(n,k) if 0<=k<=n else 0
@cache
def win(s):
 for i,w in enumerate(s):
  for j in range(w):
   if i==j==0:continue
   t=s[:i]+tuple(min(x,j) for x in s[i:] if min(x,j))
   if not win(t):return True
 return False

def shapes(h,w):
 def visit(s,cap):
  if s:yield s
  if len(s)==h:return
  for j in range(1,cap+1):yield from visit(s+(j,),j)
 yield from visit((),w)

def rank(s,h,w,R):
 d=sum(v>i+R for i,v in enumerate(s))
 ar=sum(C(s[i]-i-R-1,d-i) for i in range(d))
 br=sum(C(R+sum(v>i for v in s)-i-1,d+R-i) for i in range(d+R))
 return sum(C(w-R,k)*C(h+R,k+R) for k in range(d))+ar*C(h+R,d+R)+br

binary=Path(sys.argv[1]).resolve();reports=[]
with tempfile.TemporaryDirectory() as temp:
 for h,w,D,R in [(6,7,3,0),(6,7,2,1),(6,7,2,2),(6,7,0,1),(6,7,0,7),(7,6,3,1),(7,6,4,0),(8,9,3,1)]:
  out=Path(temp)/'report.json';bits=Path(temp)/'bits.bin'
  subprocess.run([str(binary),str(h),str(w),str(D),str(R),str(out),str(bits)],check=True)
  data=json.loads(out.read_text());bitmap=bits.read_bytes();seen=set();count=0;Pcount=0;refkeys=None
  if len(sys.argv)>2:
   cat=Path(temp)/'reference.bin'
   subprocess.run([sys.argv[2],str(w),str(h),'1','1048576',str(cat)],check=True,stdout=subprocess.DEVNULL)
   keys=array.array('Q');keys.frombytes(cat.read_bytes());refkeys=set(keys);cat.unlink()
  for s in shapes(h,w):
   d=sum(v>i+R for i,v in enumerate(s))
   if d>D:continue
   r=rank(s,h,w,R);assert r not in seen;seen.add(r)
   is_P=not win(s);assert bool((bitmap[r//8]>>(r%8))&1)==is_P,s
   if refkeys is not None:
    key=0;prev=0
    for width in reversed(s):
     delta=width-prev;key=((key<<delta)|((1<<delta)-1))<<1;prev=width
    assert (key in refkeys)==is_P,s
   count+=1;Pcount+=is_P
  expected=sum(C(w-R,k)*C(h+R,k+R) for k in range(D+1))-1
  assert count==expected and seen==set(range(1,expected+1))
  assert data['nonempty_states']==expected and data['P_positions']==Pcount
  reports.append({**data,'independent_all_in_class_PN_agreement':True,'rank_bijection':True,'chomp_fast_agreement':refkeys is not None})
print(json.dumps({'checks':reports,'independent_PN_cached_states':win.cache_info().currsize},indent=2))
