import sys
from collections import Counter
d = list(map(int, sys.stdin.read().split())); n, q = d[0], d[1]; x = d[2:2 + n]; p = 2 + n
adj = [[] for _ in range(n)]
for _ in range(n - 1): u, v = d[p] - 1, d[p + 1] - 1; p += 2; adj[u].append(v); adj[v].append(u)
out = []
for _ in range(q):
    s, t, a, b = d[p] - 1, d[p + 1] - 1, d[p + 2], d[p + 3]; p += 4
    par = {s: -1}; st = [s]
    while st:
        v = st.pop()
        for w in adj[v]:
            if w not in par: par[w] = v; st.append(w)
    path = []; v = t
    while v != -1: path.append(v); v = par[v]
    out.append(sum(1 for c in Counter(x[v] for v in path).values() if a <= c <= b))
print(*out, sep="\n")
