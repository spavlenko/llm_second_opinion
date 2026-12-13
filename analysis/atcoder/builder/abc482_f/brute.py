import sys, itertools
n, m = map(int, sys.stdin.read().split())
pf = []; x = n; p = 2
while p * p <= x:
    if x % p == 0:
        e = 0
        while x % p == 0: x //= p; e += 1
        pf.append((p, e))
    p += 1
if x > 1: pf.append((x, 1))
ans = [-1] * m; prev = None
for t in range(1, 10 * m + 50):
    res = set()
    for ex in itertools.product(*[range(e * t + 1) for _, e in pf]):
        v = 1
        for (p, _), a in zip(pf, ex): v = v * pow(p, a, m) % m
        res.add(v % m)
    for r in res:
        if ans[r] < 0: ans[r] = t
    if res == prev: break   # stable: further t give the same divisor residues
    prev = res
print(*ans, sep="\n")
