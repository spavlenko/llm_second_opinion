import sys
d = list(map(int, sys.stdin.read().split())); n, m = d[0], d[1]; It = [(d[2 + 2 * i], d[3 + 2 * i]) for i in range(n)]
out = []
for j in range(m + 1):
    best = 0
    for mask in range(1 << n):
        cost = sum(max(It[i][0] - j, 0) for i in range(n) if mask >> i & 1)
        if cost <= m: best = max(best, sum(It[i][1] for i in range(n) if mask >> i & 1))
    out.append(best)
print(*out, sep="\n")
