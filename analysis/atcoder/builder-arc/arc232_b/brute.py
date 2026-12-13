import sys
from collections import deque
d=sys.stdin.read().split(); T=int(d[0]); p=1; out=[]
for _ in range(T):
    n=int(d[p]); p+=1; A=[];B=[]
    for i in range(n): A.append(int(d[p])); B.append(int(d[p+1])); p+=2
    goal=3; dist={0:0}; q=deque([0]); ans=-1
    while q:
        s=q.popleft()
        if s==goal: ans=dist[s]; break
        up=[B[i] if s>>i&1 else A[i] for i in range(n)]
        for i in range(n):
            for j in range(i+1,n):
                if up[i]==up[j]:
                    t=s^(1<<i)^(1<<j)
                    if t not in dist: dist[t]=dist[s]+1; q.append(t)
    out.append(ans)
print("\n".join(map(str,out)))
