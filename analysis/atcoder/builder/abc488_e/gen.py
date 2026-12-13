from genlib import KIND, SEED, R, emit
if KIND == "small": n, h = R.randint(1, 8), R.choice([1, 3, 10, 10**9])
elif KIND == "random": n, h = R.randint(100, 100000), R.choice([10, 1000, 10**9])
elif KIND == "edge": n, h = [(1, 10**9), (100000, 1), (100000, 10**9), (100000, 2)][SEED % 4]
else: n, h = 100000, [10**9, 10**9, 3, 10**9, 1000, 10**9][SEED % 6]
A = [R.randint(1, h) for _ in range(n)]
if KIND in ("edge", "max") and SEED % 2 == 0: A = sorted(A)
tot = n * (n + 1) // 2
k = R.choice([1, tot, R.randint(1, tot), tot // 2 + 1, max(1, tot - 1)])
if KIND == "edge": k = [1, tot // 2, tot, 1][SEED % 4]
emit((n, k), A)
