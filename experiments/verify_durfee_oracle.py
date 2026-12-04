from functools import cache
from math import comb
from pathlib import Path
import array,json,subprocess,sys,tempfile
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
def rank(s,h,w):
 d=sum(v>i for i,v in enumerate(s))
 a=sum(comb(s[i]-i-1,d-i) if s[i]-i-1>=d-i else 0 for i in range(d))
 b=sum(comb(sum(v>i for v in s)-i-1,d-i) if sum(v>i for v in s)-i-1>=d-i else 0 for i in range(d))
 return 1+sum(comb(h,k)*comb(w,k) for k in range(1,d))+a*comb(h,d)+b
binary=Path(sys.argv[1]).resolve();reports=[]
with tempfile.TemporaryDirectory() as temp:
 for h,w,D in [(6,7,6),(8,9,2),(8,9,3)]:
  out=Path(temp)/'report.json';bits=Path(temp)/'bits.bin'
  subprocess.run([str(binary),str(h),str(w),str(D),str(out),str(bits)],check=True,stdout=subprocess.DEVNULL)
  bitmap=bits.read_bytes();seen=set();count=0
  refkeys=None
  if len(sys.argv)>2:
   cat=Path(temp)/'reference.bin'
   subprocess.run([sys.argv[2],str(w),str(h),'1','1048576',str(cat)],check=True,stdout=subprocess.DEVNULL)
   keys=array.array('Q');keys.frombytes(cat.read_bytes());refkeys=set(keys);cat.unlink()
  for s in shapes(h,w):
   if sum(v>i for i,v in enumerate(s))>D:continue
   r=rank(s,h,w);assert r not in seen;seen.add(r)
   assert bool((bitmap[r//8]>>(r%8))&1)==(not win(s)),s
   if refkeys is not None:
    key=0;prev=0
    for width in reversed(s):
     delta=width-prev;key=((key<<delta)|((1<<delta)-1))<<1;prev=width
    assert (key in refkeys)==(not win(s)),s
   count+=1
  expected=sum(comb(h,k)*comb(w,k) for k in range(1,D+1));assert count==expected and seen==set(range(1,expected+1))
  reports.append({'height':h,'width':w,'max_durfee':D,'all_in_class_profiles_checked':count,'rank_bijection':True,'independent_PN_agreement':True,'chomp_fast_catalog_agreement':refkeys is not None})
print(json.dumps({'checks':reports,'independent_PN_cached_states':win.cache_info().currsize},indent=2))
