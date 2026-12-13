import sys
from functools import lru_cache
d = list(map(int, sys.stdin.read().split())); n = d[0]; A = d[1:1 + n]
@lru_cache(None)
def f(i):   # best for A[i:], every piece of length >= 2
    if i == n: return 0
    best = None
    for j in range(i + 2, n + 1):
        if j == n - 1: continue
        r = f(j)
        if r is None: continue
        v = max(A[i:j]) - min(A[i:j]) + r
        best = v if best is None else min(best, v)
    return best
print(f(0))
