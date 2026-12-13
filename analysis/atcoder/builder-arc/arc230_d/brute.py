# DP over rows: state (min of row maxima so far, column minima so far).
import sys, itertools
from collections import defaultdict
H,W,M=map(int,sys.stdin.read().split())
rows=list(itertools.product(range(1,M+1),repeat=W))
st={(M+1,tuple([M+1]*W)):1}
for _ in range(H):
    ns=defaultdict(int)
    for (rm,cm),c in st.items():
        for r in rows:
            ns[(min(rm,max(r)),tuple(min(a,b) for a,b in zip(cm,r)))]+=c
    st=ns
print(sum(c for (rm,cm),c in st.items() if rm==max(cm))%998244353)
