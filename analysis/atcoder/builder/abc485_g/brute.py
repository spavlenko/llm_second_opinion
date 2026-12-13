import sys
d = list(map(int, sys.stdin.read().split())); n = d[0]; A = [0] + d[1:1 + n]; c = 0
for L in range(1, n // 2 + 1):
    for a in range(0, n - 2 * L + 1):
        if sum(A[a + i] != A[a + L + i] for i in range(1, L + 1)) == 1: c += 1
print(c)
