import sys
d = list(map(int, sys.stdin.read().split())); n = d[0]; P = [(d[1 + 2 * i], d[2 + 2 * i]) for i in range(n)]
s = [0] * n
for mask in range(1 << n):
    v = sorted(P[i][mask >> i & 1] for i in range(n))
    for k in range(n): s[k] += v[k]
print(*(x % 998244353 for x in s), sep="\n")
