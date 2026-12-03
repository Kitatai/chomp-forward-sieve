#!/usr/bin/env python3
"""Certify additive periodicity for every subcore of a fixed Chomp core."""
import argparse,json
from functools import cache

@cache
def completion(t):
    if not t:return 1
    s=t[0]
    clipped=tuple(min(x,s-1) for x in t if min(x,s-1))
    v=completion(clipped)
    if v<s:return v
    values=set()
    for i,w in enumerate(t):
        for j in range(w):
            values.add(completion(t[:i]+tuple(min(x,j) for x in t[i:] if min(x,j))))
    v=1
    while v in values:v+=1
    return v

def subcores(top):
    out=[()]
    def visit(a):
        if len(a)==len(top):return
        for x in range(2,min(top[len(a)],a[-1] if a else top[0])+1):
            b=a+(x,);out.append(b);visit(b)
    visit(())
    return sorted(out,key=lambda a:(sum(x-1 for x in a),a))

def positive_children(a):
    out=set()
    for i,w in enumerate(a):
        for j in range(1,w):
            b=a[:i]+tuple(min(x,j) for x in a[i:] if min(x,j)>=2)
            out.add(b)
    return out

def certify(top,limit):
    cores=subcores(top);R=len(top);D=sum(x-1 for x in top)
    start=R+2*D+2
    children={a:positive_children(a) for a in cores}
    deficits={a:sum(x-1 for x in a) for a in cores}
    state={}
    for a in cores:
        d=deficits[a]
        state[a]=frozenset(completion(a+(1,)*(j-len(a)))-start
                           for j in range(len(a),start)
                           if 1-d<=completion(a+(1,)*(j-len(a)))-start<=d)
    seen={};history={}
    for h in range(start,limit+1):
        signature=tuple(tuple(sorted(state[a])) for a in cores)
        if signature in seen:
            onset=seen[signature];period=h-onset
            for check_h in range(h,h+2*period+10):
                earlier=onset+(check_h-onset)%period
                for a in cores:
                    if completion(a+(1,)*(check_h-len(a)))-check_h!=history[earlier][a]: raise RuntimeError("Post-period mismatch")
            return {'top':top,'core_count':len(cores),'height_onset':onset,
                    'period':period,'repeated_height':h,'state':signature,
                    'root_offsets':[history[j][top] for j in range(onset,h)],
                    'core_offsets':[{'rows':a,'offsets':[history[j][a] for j in range(onset,h)]} for a in cores],
                    'checked_heights':h-start,'start':start}
        seen[signature]=h;delta={}
        for a in cores:
            d=deficits[a]
            forbidden=set(state[a])|{delta[b] for b in children[a]}
            value=next(x for x in range(1-d,2+d) if x not in forbidden)
            delta[a]=value
            # Independent full-child recurrence checks the finite trajectory.
            if completion(a+(1,)*(h-len(a)))!=h+value: raise RuntimeError((a,h,value))
        history[h]=delta
        state={a:frozenset(x-1 for x in set(state[a])|{delta[a]}
                           if 1-deficits[a]<=x-1<=deficits[a]) for a in cores}
    raise RuntimeError('No repeated joint state within requested height limit')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--core',required=True,help='nonincreasing row lengths >=2, comma-separated')
    p.add_argument('--limit',type=int,default=200)
    p.add_argument('--ones',type=int,default=10**12)
    p.add_argument('--json')
    args=p.parse_args();top=tuple(map(int,args.core.split(',')))
    if not top or any(x<2 for x in top) or tuple(sorted(top,reverse=True))!=top:p.error('invalid core')
    if args.ones<0:p.error('ones must be nonnegative')
    result=certify(top,args.limit)
    h=len(top)+args.ones
    if h<result['height_onset']:answer=completion(top+(1,)*args.ones)
    else:answer=h+result['root_offsets'][(h-result['height_onset'])%result['period']]
    result['query']={'ones':args.ones,'completion':answer}
    print(json.dumps(result,indent=2))
    if args.json:
        with open(args.json,'w') as f:json.dump(result,f,indent=2);f.write('\n')
if __name__=='__main__':main()
