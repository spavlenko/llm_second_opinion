import sys, itertools
d = list(map(int, sys.stdin.read().split())); t = d[0]; p = 1; out = []
for _ in range(t):
    n = d[p]; p += 1
    A, B = d[p:p + 2 * n:2], d[p + 1:p + 2 * n:2]; p += 2 * n
    opts = [(a, b) for a in range(n + 1) for b in (0, 1) if a + b]
    best = None
    for ch in itertools.product(opts, repeat=n):
        if sum(c[1] for c in ch) <= sum(c[0] for c in ch):
            cost = sum(c[0] * A[i] + c[1] * B[i] for i, c in enumerate(ch))
            best = cost if best is None else min(best, cost)
    out.append(best)
print(*out, sep="\n")
