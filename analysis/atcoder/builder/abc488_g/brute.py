import sys
from math import isqrt
d = list(map(int, sys.stdin.read().split())); T = d[0]
print(*(sum(isqrt(d[2 + 2 * t] * i * i) for i in range(1, d[1 + 2 * t] + 1)) % 998244353 for t in range(T)), sep="\n")
