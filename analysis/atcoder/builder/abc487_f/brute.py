import sys
d = list(map(int, sys.stdin.read().split())); n, k = d[0], d[1]
E = [(d[2 + 2 * i] - 1, d[3 + 2 * i] - 1) for i in range(n - 1)]; C = d[2 * n:3 * n]
best = None
for mask in range(1 << (n - 1)):
    cnt = [0] * n
    for i, (u, v) in enumerate(E): cnt[v if mask >> i & 1 else u] += 1
    cost = sum(C[v] * (-(-cnt[v] // k)) for v in range(n))
    best = cost if best is None else min(best, cost)
print(best)
