# Enumerate connected vertex subsets; for each subtree search all deletion orders (memo on the
# set of remaining edges).
import sys
from functools import lru_cache
d=sys.stdin.read().split(); T=int(d[0]); p=1; out=[]
for _ in range(T):
    n=int(d[p]); p+=1; E=[]
    for _ in range(n-1): E.append((int(d[p])-1,int(d[p+1])-1)); p+=2
    tot=0
    for S in range(1,1<<n):
        es=[k for k,(u,v) in enumerate(E) if S>>u&1 and S>>v&1]
        if len(es)!=bin(S).count("1")-1: continue  # induced subgraph of a tree is connected iff edges = vertices-1
        @lru_cache(None)
        def ok(mask):
            if mask==0: return True
            deg={}
            for k in es:
                if mask>>k&1:
                    u,v=E[k]; deg[u]=deg.get(u,0)+1; deg[v]=deg.get(v,0)+1
            for k in es:
                if mask>>k&1 and deg[E[k][0]]==deg[E[k][1]] and ok(mask^(1<<k)): return True
            return False
        tot+=ok(sum(1<<k for k in es))
    out.append(tot%998244353)
print("\n".join(map(str,out)))
