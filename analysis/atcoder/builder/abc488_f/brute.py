import sys
from fractions import Fraction
d = list(map(int, sys.stdin.read().split())); n = d[0]; C = [(d[1 + 2 * i], d[2 + 2 * i]) for i in range(n)]
tot = 0
for mask in range(1 << n):
    x = len({C[i][mask >> i & 1] for i in range(n)}); tot += x * x
e = Fraction(tot, 1 << n); M = 998244353
print(e.numerator % M * pow(e.denominator, M - 2, M) % M)
