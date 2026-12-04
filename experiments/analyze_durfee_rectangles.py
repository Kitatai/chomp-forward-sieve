"""Exact state counts; not timing measurements or large-board P/N enumeration."""
from itertools import combinations
from math import comb
import json

def count_by_formula(h,w,p,q):
 if p>q:h,w,p,q=w,h,q,p
 R=q-p;D=p-1
 return sum(comb(w-R,d)*comb(h+R,d+R) for d in range(min(D,h,w-R)+1))

def intersection_count(h,w,forbidden):
 prev=[1]*(w+1)
 for row in reversed(range(h)):
  cap=min([w]+[q-1 for p,q in forbidden if row>=p-1]);now=[0]*(w+1)
  for maximum in range(w+1):now[maximum]=sum(prev[:min(maximum,cap)+1])
  prev=now
 return prev[w]

def union_count(h,w,forbidden):
 return sum((-1)**(k+1)*intersection_count(h,w,list(sub)) for k in range(1,len(forbidden)+1) for sub in combinations(forbidden,k))

def profiles(h,w):
 def visit(s,cap):
  yield s
  if len(s)==h:return
  for j in range(1,cap+1):yield from visit(s+(j,),j)
 yield from visit((),w)
checks=0
for h,w in [(3,4),(5,6)]:
 all_shapes=list(profiles(h,w))
 for p in range(1,h+2):
  for q in range(1,w+2):
   brute=sum(len(s)<p or s[p-1]<q for s in all_shapes)
   assert brute==count_by_formula(h,w,p,q)==intersection_count(h,w,[(p,q)])
   checks+=1
families=[[(5,5)],[(4,6)],[(6,4)],[(5,5),(4,6),(6,4)],[(5,6)],[(6,5)],[(5,6),(6,5)],[(6,6)]]
rows=[]
for rectangles in families:
 rows.append({'forbidden_rectangle_families_union':rectangles,'nonempty_states':union_count(20,21,rectangles)-1})
print(json.dumps({'scope':'Exact combinatorial counts, not large-board winner enumeration or speed measurements','small_formula_DP_and_brute_agreement_cases':checks,'height':20,'width':21,'families':rows},indent=2))
