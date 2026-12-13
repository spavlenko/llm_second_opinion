# Try each final value C upward; solve operation counts from N down to 1 (x_j = C - A_j minus
# operations on multiples of j already fixed) and accept the first C where all are >= 0.
import sys
d = list(map(int, sys.stdin.read().split())); n = d[0]; A = [0] + d[1:1 + n]
for C in range(max(A[1:]), max(A[1:]) + 400):
    x = [0] * (n + 1); ok = True
    for j in range(n, 0, -1):
        x[j] = C - A[j] - sum(x[i] for i in range(2 * j, n + 1, j))
        if x[j] < 0: ok = False; break
    if ok: print(sum(x)); break
else: print(-1)
