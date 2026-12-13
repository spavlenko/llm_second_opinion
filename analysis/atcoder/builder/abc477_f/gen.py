from genlib import KIND, SEED, R, emit
if KIND == "small": n, m, q = R.randint(1, 6), R.randint(1, 8), R.randint(1, 8)
elif KIND == "random": n, m, q = R.randint(1000, 50000), R.randint(1, 200000), R.randint(1000, 50000)
elif KIND == "edge": n, m, q = [(1, 1, 1), (200000, 1, 200000), (200000, 200000, 200000), (1, 200000, 200000)][SEED % 4]
else: n, m, q = 200000, 200000, 200000
rows = []
for _ in range(n):
    if KIND == "edge" and SEED % 4 == 2: rows.append((1, m)); continue
    l, r = sorted((R.randint(1, m), R.randint(1, m))); rows.append((l, r))
Q = []
for _ in range(q):
    a, b = sorted((R.randint(1, n), R.randint(1, n))); c, e = sorted((R.randint(1, m), R.randint(1, m)))
    if R.random() < 0.2: a, b, c, e = 1, n, 1, m
    Q.append((a, b, c, e))
emit((n, m, q), *rows, *Q)
