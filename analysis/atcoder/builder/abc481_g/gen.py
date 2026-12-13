from genlib import KIND, SEED, R, emit
MOD = 998244353
if KIND == "small": n, hi = R.randint(1, 10), R.choice([5, 30, MOD - 1])
elif KIND == "random": n, hi = R.randint(1000, 30000), R.choice([1000, MOD - 1])
elif KIND == "edge": n, hi = [(1, MOD - 1), (120000, 3), (120000, MOD - 1), (2, 2)][SEED % 4]
else: n, hi = 120000, [MOD - 1, MOD - 1, 10**6, 200000, MOD - 1, 50][SEED % 6]
rows = []
for _ in range(n):
    a = R.randint(1, hi - 1) if hi > 2 else 1; b = R.randint(a + 1, hi)
    rows.append((a, b))
emit(n, *rows)
