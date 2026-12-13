import sys
d = list(map(int, sys.stdin.read().split())); n, q = d[0], d[1]; A = d[2:2 + n]; p = 2 + n; out = []
for _ in range(q):
    t, a, b = d[p:p + 3]; p += 3
    if t == 1: A[a - 1] = b
    else: out.append("Yes" if len({x for x in A[a - 1:b] if x != -1}) <= 1 else "No")
print(*out, sep="\n")
