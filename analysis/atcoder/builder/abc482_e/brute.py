import sys
from collections import deque
d = list(map(int, sys.stdin.read().split())); n = d[0]; adj = [[] for _ in range(n)]
for i in range(n - 1): u, v = d[1 + 2 * i] - 1, d[2 + 2 * i] - 1; adj[u].append(v); adj[v].append(u)
C = d[2 * n - 1:3 * n - 1]
D = [[-1] * n for _ in range(n)]
for s in range(n):
    D[s][s] = 0; q = deque([s])
    while q:
        v = q.popleft()
        for w in adj[v]:
            if D[s][w] < 0: D[s][w] = D[s][v] + 1; q.append(w)
dia = max(max(r) for r in D)
print(sum(1 for u in range(n) for v in range(u + 1, n) if C[u] == C[v] and D[u][v] == dia))
