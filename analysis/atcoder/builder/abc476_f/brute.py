import sys
d = list(map(int, sys.stdin.read().split())); n, m = d[0], d[1]; A = d[2:2 + n]; B = d[2 + n:2 + 2 * n]
x = 0
for i in range(n):
    for j in range(n):
        f = sum((A[s] * B[t] % m) * max(abs(s - i), abs(t - j)) for s in range(n) for t in range(n))
        x ^= f + i * n + j
print(x)
