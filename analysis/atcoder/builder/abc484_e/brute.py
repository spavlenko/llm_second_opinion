import sys
d = list(map(int, sys.stdin.read().split())); n, l, r = d[0], d[1], d[2]; A = d[3:3 + n]
c = 0
for i in range(n):
    s = 0
    for j in range(i, n):
        s += A[j]; c += l <= s <= r
print(c)
