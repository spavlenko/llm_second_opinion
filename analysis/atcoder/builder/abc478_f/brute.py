import sys, heapq, itertools
d = list(map(int, sys.stdin.read().split())); n = d[0]; Q = d[1:1 + n]
def f(adj):
    P, S, inP = [], [1], set()
    while S:
        x = heapq.heappop(S)
        if x in inP: continue
        P.append(x); inP.add(x)
        for v in adj[x]:
            if v not in inP: heapq.heappush(S, v)
    return P
if n == 1: print(1); sys.exit()
cnt = 0
for pr in itertools.product(range(1, n + 1), repeat=n - 2):   # Pruefer sequences
    deg = [1] * (n + 1)
    for v in pr: deg[v] += 1
    adj = [[] for _ in range(n + 1)]
    for v in pr:
        leaf = min(u for u in range(1, n + 1) if deg[u] == 1)
        adj[leaf].append(v); adj[v].append(leaf); deg[leaf] -= 1; deg[v] -= 1
    u, w = [x for x in range(1, n + 1) if deg[x] == 1]
    adj[u].append(w); adj[w].append(u)
    cnt += f(adj) == Q
print(cnt % 998244353)
