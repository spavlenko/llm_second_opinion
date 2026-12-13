from genlib import KIND, SEED, R, emit
if KIND == "small": n = R.randint(1, 7); k = R.randint(n, 2 * n + 1)
elif KIND == "random": n = R.randint(1000, 500000); k = R.choice([R.randint(n, 2 * n), R.randint(2 * n - 20, 2 * n), n + R.randint(0, 20)])
elif KIND == "edge": n, k = [(1, 1), (500000, 10**9), (500000, 999999), (500000, 500000)][SEED % 4]
else: n = 500000; k = [500001, 999999, 750000, 2 * n - 13, n + 13, 987654][SEED % 6]
emit((n, k))
