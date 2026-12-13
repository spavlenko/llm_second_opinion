from genlib import KIND, SEED, R, emit
if KIND == "small": n, q, h = R.randint(3, 7), R.randint(1, 8), R.choice([3, 10, 10**9])
elif KIND == "random": n, q, h = R.randint(1000, 50000), R.randint(1000, 50000), R.choice([10, 10**9])
elif KIND == "edge": n, q, h = [(3, 1, 10**9), (200000, 200000, 10**9), (200000, 200000, 1), (200000, 200000, 10**9)][SEED % 4]
else: n, q, h = 200000, 200000, 10**9
A = [R.randint(1, h) for _ in range(n)]; B = [R.randint(1, h) for _ in range(n)]
if KIND == "edge" and SEED % 4 == 3: A = [10**9] * n; B = [10**9] * n
if R.random() < 0.3: B = [R.randint(max(1, h - 10), h) for _ in range(n)]; B[R.randrange(n)] = 1
Q = []
for _ in range(q):
    s = R.randint(1, n); t = R.randint(s + 1, n + 1) if R.random() < 0.8 else n + 1
    if s == n + 1: s = n
    Q.append((s, t))
emit((n, q), A, B, *Q)
