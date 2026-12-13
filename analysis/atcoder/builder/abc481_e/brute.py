import sys
d = list(map(int, sys.stdin.read().split())); t = d[0]; p = 1; out = []
for _ in range(t):
    n = d[p]; P = [(d[p + 1 + 2 * i], d[p + 2 + 2 * i]) for i in range(n)]; p += 1 + 2 * n
    best = 1
    for sx, sy in P:   # rotate the line until it touches a star; that star joins either side
        left = sum(1 for x, y in P if sx * y - sy * x > 0)
        right = sum(1 for x, y in P if sx * y - sy * x < 0)
        best = max(best, left + 1, right + 1)
    out.append(best)
print(*out, sep="\n")
