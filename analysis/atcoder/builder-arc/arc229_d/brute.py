# Game search. A turn removes r_i >= 0 stones from pile i with sum r >= K split into exactly K
# removals of >= 1 stone each: possible iff #{i: r_i > 0} <= K <= sum r.
import sys, itertools
from functools import lru_cache
d=sys.stdin.read().split(); T=int(d[0]); p=1; out=[]
for _ in range(T):
    K=int(d[p]); A=tuple(sorted(int(x) for x in d[p+1:p+K+2])); p+=K+2
    @lru_cache(None)
    def win(s):
        for B in itertools.product(*[range(a+1) for a in s]):
            r=[a-b for a,b in zip(s,B)]
            if sum(1 for x in r if x)<=K<=sum(r) and not win(tuple(sorted(B))): return True
        return False
    out.append("Alice" if win(A) else "Bob")
print("\n".join(out))
