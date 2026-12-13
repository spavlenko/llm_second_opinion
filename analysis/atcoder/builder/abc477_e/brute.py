import sys, heapq
d = list(map(int, sys.stdin.read().split())); n, q = d[0], d[1]; A = d[2:2 + n]; B = d[2 + n:2 + 2 * n]
adj = [[] for _ in range(n + 1)]
for i in range(n):
    j = (i + 1) % n; adj[i].append((j, A[i])); adj[j].append((i, A[i])); adj[i].append((n, B[i])); adj[n].append((i, B[i]))
out = []
for k in range(q):
    s, t = d[2 + 2 * n + 2 * k] - 1, d[3 + 2 * n + 2 * k] - 1
    dist = {s: 0}; pq = [(0, s)]
    while pq:
        w, v = heapq.heappop(pq)
        if w > dist[v]: continue
        for u, c in adj[v]:
            if w + c < dist.get(u, 1 << 62): dist[u] = w + c; heapq.heappush(pq, (w + c, u))
    out.append(dist[t])
print(*out, sep="\n")
