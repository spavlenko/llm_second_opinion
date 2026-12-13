import sys
d = list(map(int, sys.stdin.read().split())); t = d[0]; p = 1; out = []
def comps(total, parts):
    if parts == 0: yield (); return
    for x in range(total + 1):
        for rest in comps(total - x, parts - 1): yield (x,) + rest
for _ in range(t):
    n, m = d[p], d[p + 1]; p += 2
    vals = []
    for i in range(n): vals += [d[p + 2 * i]] * d[p + 2 * i + 1]
    p += 2 * n
    out.append(max(len({v + x for v, x in zip(vals, c)}) for c in comps(m, len(vals))))
print(*out, sep="\n")
