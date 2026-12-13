import sys
d = list(map(int, sys.stdin.read().split())); n, m = d[0], d[1]
E = [(d[2 + 3 * i] - 1, d[3 + 3 * i] - 1, d[4 + 3 * i]) for i in range(m)]
best = [None] * n; best[0] = 0
for _ in range(n + 1):    # exact big-integer relaxation (scores only grow along edges)
    for a, b, c in E:
        if best[a] is not None:
            v = best[a] * 10 + c
            if b != 0 and (best[b] is None or v < best[b]): best[b] = v
print(*(best[v] % 998244353 for v in range(1, n)), sep="\n")
