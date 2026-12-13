from genlib import KIND, SEED, R, tree, emit
if KIND == "small": n = R.randint(2, 10); k = R.randint(1, n - 1); hc = R.choice([3, 10, 10**9])
elif KIND == "random": n = R.randint(1000, 50000); k = R.choice([1, 2, 3, R.randint(1, n - 1)]); hc = R.choice([10, 10**9])
elif KIND == "edge": n, k, hc = [(2, 1, 10**9), (200000, 1, 10**9), (200000, 199999, 10**9), (200000, 2, 1)][SEED % 4]
else: n = 200000; k = [1, 2, 3, 100, 7, 50000][SEED % 6]; hc = 10**9
shape = ["star", "path", "random", "caterpillar", "broom", "binary"][SEED % 6] if KIND in ("max", "edge") else None
emit((n, k), *tree(n, shape, sort_pair=True), [R.randint(1, hc) for _ in range(n)])
