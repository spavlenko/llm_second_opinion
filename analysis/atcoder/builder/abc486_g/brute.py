import sys
from collections import deque
d = list(map(int, sys.stdin.read().split())); t = d[0]; p = 1; out = []
for _ in range(t):
    n = d[p]; A = [x - 1 for x in d[p + 1:p + 1 + 2 * n:2]]; B = [x - 1 for x in d[p + 2:p + 2 + 2 * n:2]]; p += 1 + 2 * n
    full = (1 << 2 * n) - 1; dist = {(0, 0): 0}; q = deque([(0, 0)]); ans = -1
    while q:
        v, m = q.popleft()
        if m == full: ans = dist[(v, m)]; break
        for w, e in ((A[v], 2 * v), (B[v], 2 * v + 1)):
            s = (w, m | 1 << e)
            if s not in dist: dist[s] = dist[(v, m)] + 1; q.append(s)
    out.append(ans)
print(*out, sep="\n")
