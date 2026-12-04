from functools import cache
import json,collections
@cache
def win(s):
 for i,w in enumerate(s):
  for j in range(w):
   if i==j==0:continue
   t=s[:i]+tuple(min(v,j) for v in s[i:] if min(v,j))
   if not win(t):return True
 return False

def shapes(h,w):
 def rec(t,last):
  if t:yield t
  if len(t)==h:return
  for v in range(1,last+1):yield from rec(t+(v,),v)
 yield from rec((),w)


def trans(s):return tuple(sum(v>c for v in s) for c in range(s[0]))
def f(a,b):return b+3*(a+1)//2 if b%2==0 else b+1+min(a//2,(b-1)//2)
def old(s):
 c=trans(s);h=len(s);w=s[0]
 if h==1 or w==1 or h==w:return True
 if w-s[1]==1 or h-c[1]==1:return True
 if s[-1]==w or c[s[-1]]==0:return True
 if s[1]<=2:return True
 if h>=3 and s[1]==s[2]==3 and all(v==1 for v in s[3:]):return True
 if sum(s[1:])<=w-1:return True
 return False
def cert(s):
 h=len(s);w=s[0]
 if h<2 or w<2:return False
 k=sum(v>=2 for v in s)
 if s[1]>2 and w==f(k-1,h-k):return True
 t=trans(s);k2=sum(v>=2 for v in t)
 return t[1]>2 and h==f(k2-1,w-k2)
added=[];total=0;certified=0
for original in shapes(8,9):
 total+=1
 s=original if len(original)<=original[0] else trans(original)
 if cert(s):
  certified+=1
  assert win(original),original
  if not old(s):added.append(original)
print(json.dumps({'scope':'All nonempty profiles fitting height 8, width 9; independent full P/N recursion',
 'profiles_checked':total,'certified_N':certified,'additional_early_N_over_previous_tests':len(added),
 'additional_near_square_N_abs_gap_at_most_2':sum(abs(s[0]-len(s))<=2 for s in added),
 'examples':added[:15], 'novelty':'Derived one-move certificate using the published two-column completion formula; no priority claim',
 'performance':'Logical coverage only; no runtime or memory improvement asserted, no chomp-fast benchmark'},indent=2))
