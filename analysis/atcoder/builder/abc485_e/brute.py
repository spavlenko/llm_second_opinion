import sys
from collections import deque
d = list(map(int, sys.stdin.read().split())); n, m = d[0], d[1]
E = [(d[2 + 3 * i] - 1, d[3 + 3 * i] - 1, d[4 + 3 * i]) for i in range(m)]
dist = {(0, 0): 0}; q = deque([(0, 0)]); ans = -1
while q:
    v, c = q.popleft()
    if v == n - 1: ans = dist[(v, c)]; break
    for a, b, cc in E:
        if a == v and cc != c and (b, cc) not in dist: dist[(b, cc)] = dist[(v, c)] + 1; q.append((b, cc))
print(ans)
