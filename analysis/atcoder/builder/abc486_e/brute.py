import sys
sys.setrecursionlimit(10000)
d = list(map(int, sys.stdin.read().split())); p = 1; T = d[0]; out = []
for _ in range(T):
    n, m = d[p], d[p + 1]; p += 2; E = []
    for i in range(m): E.append((d[p] - 1, d[p + 1] - 1, d[p + 2])); p += 3
    best = 0
    def go(v, last, tot):
        global best
        best = max(best, tot)
        for a, b, c in E:
            if c > last and (a == v or b == v): go(b if a == v else a, c, tot + c)
    for v in range(n): go(v, 0, 0)
    out.append(best)
print(*out, sep="\n")
