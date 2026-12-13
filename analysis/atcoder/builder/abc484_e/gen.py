from genlib import KIND, SEED, R, emit
if KIND == "small": n, hi = R.randint(1, 12), R.choice([3, 10, 10**12])
elif KIND == "random": n, hi = R.randint(1000, 50000), R.choice([10, 10**6, 10**12])
elif KIND == "edge": n, hi = [(1, 10**12), (300000, 10**12), (300000, 0), (300000, 10**12)][SEED % 4]
else: n, hi = 300000, [10**12, 10**12, 1, 1000, 10**12, 10**9][SEED % 6]
A = [R.randint(-hi, hi) for _ in range(n)]
if KIND == "edge" and SEED % 4 == 3: A = [10**12] * n
tot = n * hi
mode = R.randrange(4)
if KIND == "edge" and SEED % 4 == 1: l, r = -10**18, 10**18
elif mode == 0: l, r = sorted((R.randint(-tot, tot), R.randint(-tot, tot)))
elif mode == 1: x = R.randint(-3 * hi, 3 * hi); l, r = x, x + R.randint(0, 2 * hi)
elif mode == 2: l = r = R.randint(-hi, hi)
else: l, r = -10**18, R.randint(-hi, hi)
emit((n, l, r), A)
