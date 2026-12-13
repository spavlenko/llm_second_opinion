import sys
d = list(map(int, sys.stdin.read().split())); n, m, q = d[:3]; LR = [(d[3 + 2 * i], d[4 + 2 * i]) for i in range(n)]; p = 3 + 2 * n; out = []
for _ in range(q):
    a, b, c, e = d[p:p + 4]; p += 4
    out.append(sum(max(0, min(r, e) - max(l, c) + 1) for l, r in LR[a - 1:b]))
print(*out, sep="\n")
