import sys
d = list(map(int, sys.stdin.read().split())); n, m = d[0], d[1]; p = d[2:2 + n]
for i in range(m):
    l, r = d[2 + n + 2 * i] - 1, d[3 + n + 2 * i]
    seg = p[l:r]; a = l + seg.index(min(seg)); b = l + seg.index(max(seg))
    p[a], p[b] = p[b], p[a]
print(*p)
