#!/usr/bin/env python3
"""Exact counterexamples to tempting four-row proof generalizations."""
from functools import cache
@cache
def F(t):
    if not t:return 1
    clipped=tuple(min(x,t[0]-1) for x in t if min(x,t[0]-1))
    prior=F(clipped)
    if prior<t[0]:return prior
    values=set()
    for i,w in enumerate(t):
        for col in range(w):values.add(F(t[:i]+tuple(min(x,col) for x in t[i:] if min(x,col))))
    value=1
    while value in values:value+=1
    return value
@cache
def win(t):
    for i,w in enumerate(t):
        for col in range(w):
            if i==col==0:continue
            child=t[:i]+tuple(min(x,col) for x in t[i:] if min(x,col))
            if not win(child):return True
    return False

def check(t,v,game=True):
    if F(t)!=v:raise RuntimeError((t,F(t),v))
    if game:
        for p in range(1,v+2):
            position=(p,)+tuple(min(x,p) for x in t)
            if win(position)!=(p!=v):raise RuntimeError(('game disagreement',position,v))

children=[(),(1,1),(2,2),(3,3),(4,),(4,1),(4,2)]
expected={7:[8,3,5,7,7,2,11],8:[9,3,5,7,7,2,10],9:[10,3,5,7,7,2,13]}
sets={}
for q,values in expected.items():
    for tail,v in zip(children,values):check((q,)+tail,v)
    sets[q]=set(values)
if not(10 not in sets[7] and 10 in sets[8] and 10 in sets[9] and 9 not in sets[7]):raise RuntimeError('Interval obstruction disappeared')
proper=[(r,s) for r in range(5) for s in range(min(r,2)+1) if (r,s)!=(4,2)]
sets={q:{F(tuple(x for x in (q,r,s) if x)) for r,s in proper} for q in range(5,10)}
if not(10 not in sets[5] and all(10 in sets[q] for q in range(6,10))):raise RuntimeError('Hereditary hole hypothesis failed')
check((5,4,2),8)
for q in range(5,10):
    for r,s in proper:
        tail=tuple(x for x in (q,r,s) if x);check(tail,F(tail))
check((45,45,45),100,False);check((45,44,44),103,False)
for tail in [(45,42,41),(45,43,42),(45,44,43)]:check(tail,100,False)
print('Counterexamples verified; interval cases also agree with independent P/N game recursion')
