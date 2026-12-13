# All vectors (A_i+c_i, B_i+d_i) must lie on one line through the origin. L1 distance from
# (a,b) to the line along (p,q) is |aq-bp|/max(|p|,|q|): piecewise linear and convex in the
# slope on each half, so the best line passes through a point or is a diagonal/axis.
import sys
from fractions import Fraction
d = list(map(int, sys.stdin.read().split())); n = d[0]; A = d[1:1 + n]; B = d[1 + n:1 + 2 * n]
cands = {(1, 1), (1, -1), (1, 0), (0, 1)} | {(a, b) for a, b in zip(A, B) if (a, b) != (0, 0)}
best = min(Fraction(sum(abs(a * q - b * p) for a, b in zip(A, B)), max(abs(p), abs(q)))
           for p, q in cands)
print(best.numerator, best.denominator)
