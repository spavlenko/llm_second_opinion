import sys
from fractions import Fraction
d = list(map(int, sys.stdin.read().split())); n, k = d[0], d[1]; A = d[2:2 + n]
v = sorted(Fraction(sum(A[l:r + 1]), r - l + 1) for l in range(n) for r in range(l, n))
x = v[k - 1]; print(x.numerator // x.denominator)
