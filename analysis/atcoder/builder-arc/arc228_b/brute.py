# Every tree with f(T)=P has root P_1 and each P_i's parent earlier in P (Q is a topological
# order), so enumerating those (N-1)! trees and simulating f covers all candidates.
import sys, heapq, itertools
d=sys.stdin.read().split(); n=int(d[0]); P=list(map(int,d[1:1+n])); A=list(map(int,d[1+n:1+2*n]))
best=None
for ch_idx in itertools.product(*[range(i) for i in range(1,n)]):
    ch=[[] for _ in range(n+1)]; deg=[0]*(n+1)
    for i,j in enumerate(ch_idx, start=1): ch[P[j]].append(P[i]); deg[P[j]]+=1
    c=sum(A[v-1]*deg[v]*deg[v] for v in range(1,n+1))
    if best is not None and c>=best: continue
    h=[P[0]]; Q=[]
    while h:
        x=heapq.heappop(h); Q.append(x)
        for y in ch[x]: heapq.heappush(h,y)
    if Q==P: best=c
print(best)
