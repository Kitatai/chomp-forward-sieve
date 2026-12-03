#!/usr/bin/env python3
"""Independent game-recursion check of the two-layer boundary theorem."""
import json
from functools import cache
@cache
def win(s):
    for i,w in enumerate(s):
        for j in range(w):
            if i==j==0:continue
            if not win(cut(s,i,j)):return True
    return False

def cut(s,i,j):
    return tuple(x for x in s[:i]+tuple(min(v,j) for v in s[i:]) if x)
def profile(n,r,s):return tuple(x for x in (n,n,r,s) if x)
rows=[]
for n in range(2,25):
    holes=[]
    for s in range(n):
        low=profile(n,n-1,s)
        external_P=any(not win(cut(low,i,j)) for i in range(3) for j in range(low[i]) if i or j)
        if not external_P:holes.append(s)
    lower=[s for s in range(n) if not win(profile(n,n-1,s))]
    upper=[s for s in range(n) if not win(profile(n,n,s))]
    if lower!=holes[:1] or upper!=holes[1:2]:raise RuntimeError((n,holes,lower,upper))
    rows.append({'n':n,'holes':holes,'lower_P':lower,'upper_C_P':upper})
print(json.dumps({'theorem_characterization_verified':True,'max_n':24,'independent_cached_PN_states':win.cache_info().currsize,'rows':rows},indent=2))
