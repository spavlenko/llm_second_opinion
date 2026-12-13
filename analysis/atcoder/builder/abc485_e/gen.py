from genlib import KIND, SEED, R, emit
if KIND == "small": n, m, hc = R.randint(2, 7), R.randint(1, 12), R.choice([1, 2, 3])
elif KIND == "random": n, m, hc = R.randint(1000, 50000), R.randint(1000, 100000), R.choice([1, 2, 3, 100])
elif KIND == "edge": n, m, hc = [(2, 1, 1), (200000, 200000, 1), (200000, 200000, 2), (2, 200000, 200000)][SEED % 4]
else: n, m, hc = 200000, 200000, [2, 3, 200000, 2, 5, 1][SEED % 6]
hc = min(hc, m)
E = []
if R.random() < 0.6 or KIND == "max":   # a long line 1 -> n with mostly equal colours, plus noise
    for i in range(1, n):
        if len(E) >= m: break
        E.append((i, i + 1, R.randint(1, min(hc, 2))))
while len(E) < m:
    u, v = R.randint(1, n), R.randint(1, n)
    if u != v: E.append((u, v, R.randint(1, hc)))
R.shuffle(E)
emit((n, len(E)), *E)
