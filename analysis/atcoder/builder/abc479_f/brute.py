import sys
from collections import deque
d = list(map(int, sys.stdin.read().split())); n = d[0]; S = tuple(d[1:1 + n]); T = tuple(d[1 + n:1 + 2 * n])
lo, hi = min(S + T) - 2, max(S + T) + 2
dist = {S: 0}; q = deque([S])
while q:
    s = q.popleft()
    if s == T: print(dist[s]); break
    pos = {v: i for i, v in enumerate(s)}
    for i in range(n):
        for dx in (-1, 1):
            y = s[i] + dx
            if not lo <= y <= hi: continue
            t = list(s); t[i] = y
            if y in pos: t[pos[y]] = s[i]
            t = tuple(t)
            if t not in dist: dist[t] = dist[s] + 1; q.append(t)
