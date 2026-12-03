from functools import cache
from itertools import combinations
@cache
def win(s):return any(not win(t) for _,t in moves(s))
def cut(s,move):
 i,j=move;t=s[:i]+tuple(min(x,j) for x in s[i:]);return tuple(x for x in t if x)
def moves(s):return [((i,j),cut(s,(i,j))) for i,w in enumerate(s) for j in range(w) if i or j]
def comparable(a,b):return (a[0]<=b[0] and a[1]<=b[1]) or (b[0]<=a[0] and b[1]<=a[1])
checked=0;tight=None;tight_interior=None

def visit(s):
 global checked,tight,tight_interior
 if s:
  winners=[m for m,t in moves(s) if not win(t) and m[1]>0]
  for a,b in combinations(winners,2):
   d=cut(cut(s,a),b);replies=[m for m,t in moves(d) if not win(t)]
   if not(1<=len(replies)<=len(s)-2):raise RuntimeError((s,a,b,d,replies))
   if any(comparable(g,a) or comparable(g,b) for g in replies):raise RuntimeError('Forbidden reply')
   checked+=1
   if len(s)==4 and len(replies)==2 and tight is None:tight=(s,a,b,d,replies)
   if len(s)==4 and len(replies)==2 and a[0]>0 and b[0]>0 and tight_interior is None:tight_interior=(s,a,b,d,replies)
 if len(s)<4:
  for x in range(1,(s[-1] if s else 20)+1):visit(s+(x,))
visit(())
print('checked pairs',checked,'tight four-row example',tight,'interior example',tight_interior)
