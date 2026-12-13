from genlib import KIND, SEED, R, emit
from math import gcd
def case(n, hi):
    seen, pts = set(), []
    style = R.randrange(3)
    while len(pts) < n:
        if style == 0: x, y = R.randint(-hi, hi), R.randint(-hi, hi)
        elif style == 1: x, y = R.randint(1, hi), R.randint(-hi, hi)     # right half-plane
        else: x, y = R.choice([-1, 1]) * R.randint(1, hi), R.randint(-3, 3)
        if (x, y) == (0, 0): continue
        g = gcd(x, y); k = (x // g, y // g); k2 = (-k[0], -k[1])
        if k in seen or k2 in seen: continue
        seen.add(k); pts.append((x, y))
    return pts
if KIND == "small": ns, hi = [R.randint(1, 7) for _ in range(R.randint(1, 4))], R.choice([3, 10, 10**9])
elif KIND == "random": ns, hi = [R.randint(1, 100) for _ in range(R.randint(50, 500))], 10**9
elif KIND == "edge": ns, hi = [([1] * 100000, 10**9), ([200000], 10**9), ([2] * 100000, 10**9), ([1], 1)][SEED % 4]
else: ns, hi = [[200000], [200000], [1000] * 200, [3] * 66666, [200000], [100000, 100000]][SEED % 6], 10**9
lines = [len(ns)]
for n in ns:
    lines.append(n); lines.extend(case(n, hi))
emit(*lines)
