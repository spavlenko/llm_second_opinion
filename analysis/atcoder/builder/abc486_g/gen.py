from genlib import KIND, SEED, R, emit
def case(n, style):
    if style == 0: A = [R.randint(1, n) for _ in range(n)]; B = [R.randint(1, n) for _ in range(n)]
    elif style == 1:      # strongly connected: a-edges form a cycle
        perm = list(range(1, n + 1)); R.shuffle(perm); A = [0] * n
        for i in range(n): A[perm[i] - 1] = perm[(i + 1) % n]
        B = [R.randint(1, n) for _ in range(n)]
    else:                 # one-way chain plus local loops
        A = [min(n, i + 2) for i in range(n)]; B = [R.randint(max(1, i - 1), min(n, i + 3)) for i in range(n)]
    return [n] + list(zip(A, B))
if KIND == "small": ns = [R.randint(1, 4) for _ in range(R.randint(1, 5))]
elif KIND == "random": ns = [R.randint(1, 60) for _ in range(R.randint(5, 60))]
elif KIND == "edge": ns = [[1], [1] * 2000, [2000], [2] * 1000][SEED % 4]
else: ns = [[2000], [2000], [2000], [100] * 20, [10] * 200, [2000]][SEED % 6]
lines = [len(ns)]
for i, n in enumerate(ns):
    st = (SEED + i) % 3 if KIND in ("max", "edge") else R.randrange(3)
    lines.extend(case(n, st))
emit(*lines)
