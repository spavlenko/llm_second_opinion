from genlib import KIND, SEED, R, emit
if KIND == "small": n = R.randint(2, 7); m = R.randint(n - 1, n + 6); dg = R.choice([1, 2, 9])
elif KIND == "random": n = R.randint(1000, 50000); m = R.randint(n - 1, min(200000, 3 * n)); dg = R.choice([1, 2, 9])
elif KIND == "edge": n, m, dg = [(2, 1, 9), (200000, 199999, 9), (200000, 200000, 1), (1000, 200000, 2)][SEED % 4]
else: n = [200000, 100000, 2000, 200000, 50000, 200000][SEED % 6]; m = 200000; dg = [9, 2, 9, 1, 3, 9][SEED % 6]
order = list(range(2, n + 1)); R.shuffle(order); order = [1] + order
E = []
deep = R.random() < 0.5
for k in range(1, n):   # spanning arborescence from 1
    par = order[k - 1] if deep else order[R.randrange(k)]
    E.append((par, order[k], R.randint(1, dg)))
while len(E) < m:
    if R.random() < 0.5 and n > 2:   # same-layer-ish duplicates to force tie-breaking
        k = R.randrange(1, n); E.append((order[max(0, k - R.randint(1, 3))], order[k], R.randint(1, dg)))
    else: E.append((R.randint(1, n), R.randint(1, n), R.randint(1, dg)))
R.shuffle(E)
emit((n, len(E)), *E)
