from genlib import KIND, SEED, R, emit
X = 500000
if KIND == "small": n, q, hb = R.randint(1, 8), R.randint(1, 8), R.choice([1, 3, 10, X])
elif KIND == "random": n, q, hb = R.randint(1000, 100000), R.randint(1000, 50000), R.choice([10, 1000, X])
elif KIND == "edge": n, q, hb = [(1, 1, 1), (500000, 200000, 1), (500000, 200000, X), (500000, 200000, 2)][SEED % 4]
else: n, q, hb = 500000, 200000, [X, 707, 1000, 300, 5000, X][SEED % 6]
P = []
for _ in range(n):
    b = R.randint(1, hb) if not (KIND == "max" and SEED % 6 in (1, 2)) else R.randint(hb, hb + 500)
    P.append((R.randrange(b), b))
xs = [R.randint(0, X) for _ in range(q)]
if KIND == "edge": xs[0] = X
emit(n, *P, q, *xs)
