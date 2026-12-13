from genlib import KIND, SEED, R, emit
if KIND == "small": n, q, vals = R.randint(1, 8), R.randint(1, 10), R.choice([1, 2, 3])
elif KIND == "random": n, q, vals = R.randint(1000, 30000), R.randint(1000, 30000), R.choice([2, 3, 10**6])
elif KIND == "edge": n, q, vals = [(1, 1, 1), (300000, 300000, 1), (300000, 300000, 2), (300000, 300000, 10**6)][SEED % 4]
else: n, q, vals = 300000, 300000, [2, 3, 10**6, 1, 2, 5][SEED % 6]
pm = R.choice([0.1, 0.5, 0.9, 0.0, 1.0]) if KIND != "max" else [0.5, 0.9, 0.1, 0.99, 0.5, 0.7][SEED % 6]
base = R.randint(1, 10**6)
def val(): return -1 if R.random() < pm else (base if vals == 1 else R.choice([base, base + 1, R.randint(1, 10**6)][:vals] if vals <= 3 else [R.randint(1, 10**6)]))
A = [val() for _ in range(n)]
Q = []
for _ in range(q):
    if R.random() < 0.5: Q.append((1, R.randint(1, n), val()))
    else:
        if R.random() < 0.3 and n > 1:
            l = R.randint(1, n); r = min(n, l + R.randint(0, 5))
        else: l, r = sorted((R.randint(1, n), R.randint(1, n)))
        Q.append((2, l, r))
if not any(t == 2 for t, _, _ in Q): Q[-1] = (2, 1, n)
emit((n, q), A, *Q)
