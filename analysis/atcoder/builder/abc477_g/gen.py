from genlib import KIND, SEED, R, tree, emit
if KIND == "small": n, q, hx = R.randint(2, 9), R.randint(1, 8), R.choice([1, 2, 3, 9])
elif KIND == "random": n, q, hx = R.randint(1000, 30000), R.randint(1000, 30000), R.choice([3, 50, 10**9])
elif KIND == "edge": n, q, hx = [(2, 1, 1), (200000, 200000, 1), (200000, 200000, 2), (200000, 200000, 200000)][SEED % 4]
else: n, q, hx = 200000, 200000, [3, 1000, 200000, 20, 2, 450][SEED % 6]
hx = min(hx, n)
xs = [R.randint(1, hx) for _ in range(n)]
shape = ["path", "random", "caterpillar", "binary", "broom", "path"][SEED % 6] if KIND in ("max", "edge") else None
Q = []
for _ in range(q):
    s, t = sorted(R.sample(range(1, n + 1), 2)); a = R.randint(1, min(n, R.choice([1, 3, n]))); b = R.randint(a, min(n, a + R.choice([0, 2, n])))
    Q.append((s, t, a, b))
emit((n, q), xs, *tree(n, shape, sort_pair=True), *Q)
