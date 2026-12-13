import sys
d = sys.stdin.read().split(); n, k = int(d[0]), int(d[1]); a = list(map(int, d[2:2 + n]))
best = 0
for mask in range(1 << (n - 1)):
    sc, s = 0, 0
    for i in range(n):
        s += a[i]
        if i == n - 1 or mask >> i & 1:
            sc += s % k == 0; s = 0
    best = max(best, sc)
print(best)
