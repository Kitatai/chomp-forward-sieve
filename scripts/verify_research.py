"""Independent all-child clipped-completion checks; no solver binary required."""
from functools import cache

@cache
def completion(t):
    if not t:
        return 1
    clipped = tuple(min(x, t[0]-1) for x in t if min(x, t[0]-1))
    c = completion(clipped)
    if c < t[0]:
        return c
    options = set()
    for i, width in enumerate(t):
        for col in range(width):
            child = t[:i] + tuple(min(x,col) for x in t[i:] if min(x,col))
            options.add(completion(child))
    c = 1
    while c in options:
        c += 1
    return c

for c in range(201):
    expected = (6,2,7,3)[c] if c < 4 else c+1+4*(c%4 in (1,2))
    assert completion((3,3)+(1,)*c) == expected
print("Period-four formula: c=0..200 passed")

count = 0
def visit(t):
    global count
    family = (len(t)<=1 or t[0]==1 or
              (t[0]==2 and all(x==1 for x in t[1:]) and len(t)%2==1))
    assert (completion(t)==sum(t)+1) == family, t
    count += 1
    if len(t) < 7:
        for x in range(1,(t[-1] if t else 8)+1):
            visit(t+(x,))
visit(())
print(f"Equality classification: {count} tails fitting 7x8 passed")
