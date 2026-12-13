from genlib import KIND, SEED, R, emit
if KIND == "small": n, q = R.randint(1, 10), R.randint(1, 10)
elif KIND == "random": n, q = R.randint(1000, 50000), R.randint(1000, 30000)
elif KIND == "edge": n, q = [(1, 1), (500000, 200000), (500000, 200000), (500000, 200000)][SEED % 4]
else: n, q = 500000, 200000
pa = R.choice([0.5, 0.6, 0.7, 0.9]) if KIND != "max" else [0.5, 0.55, 0.6, 0.75, 0.5, 0.9][SEED % 6]
if KIND == "edge" and SEED % 4 == 2: pa = 1.0
s = "".join("A" if R.random() < pa else "B" for _ in range(n))
Q = []
for _ in range(q):
    if R.random() < 0.4: Q.append((1, R.randint(1, n), "A" if R.random() < pa else "B"))
    else:
        if R.random() < 0.5: l = R.randint(1, n); r = min(n, l + R.randint(0, 20))
        else: l, r = sorted((R.randint(1, n), R.randint(1, n)))
        Q.append((2, l, r))
if not any(x[0] == 2 for x in Q): Q[-1] = (2, 1, n)
emit(n, s, q, *Q)
