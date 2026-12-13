from genlib import KIND, SEED, R, tree, emit
if KIND == "small": n, hc = R.randint(2, 10), R.choice([1, 2, 3])
elif KIND == "random": n, hc = R.randint(1000, 50000), R.choice([1, 2, 5, 10**9])
elif KIND == "edge": n, hc = [(2, 1), (200000, 1), (200000, 200000), (3, 1)][SEED % 4]
else: n, hc = 200000, [1, 2, 3, 200000, 1, 2][SEED % 6]
hc = min(hc, n)
shape = ["star", "path", "binary", "broom", "caterpillar", "random"][SEED % 6] if KIND in ("max", "edge") else None
if KIND == "edge" and SEED % 4 in (1, 2): shape = "star"
emit(n, *tree(n, shape), [R.randint(1, hc) for _ in range(n)])
