from genlib import KIND, SEED, R, emit
def make(n, m, hi):
    while True:
        if R.random() < 0.5:                      # built from parts so groups exist
            t = R.randint(1, max(1, hi // max(1, (m // n) + 1)))
            sizes = [R.randint(1, 3) for _ in range(m)]
            A = []
            parts = [R.randint(1, max(1, t * k - 1)) for k in sizes]
            while len(A) < n:
                A.append(R.randint(1, hi))
            tot = sum(A); r = (-tot) % m
            A[-1] += r
            if A[-1] <= 10**9: return A
        else:
            A = [R.randint(1, hi) for _ in range(n)]; tot = sum(A)
            A[-1] += (-tot) % m
            if A[-1] <= 10**9: return A
def grouped(n, m):
    t = R.randint(1, 10**9 // 4)
    A = []
    k = m
    while len(A) < n - 1 and k > 1:
        A.append(t * R.randint(1, min(2, k - 1))); k -= A[-1] // t
    rest = t * k; c = n - len(A)
    cuts = sorted(R.sample(range(1, rest), c - 1)) if c > 1 and rest > c else []
    if len(cuts) != c - 1: return None
    A += [b - a for a, b in zip([0] + cuts, cuts + [rest])]
    R.shuffle(A); return A if all(1 <= x <= 10**9 for x in A) else None
if KIND == "small": n, m, hi = R.randint(1, 7), R.randint(1, 8), R.choice([5, 30, 10**9])
elif KIND == "random": n, m, hi = R.randint(8, 20), R.randint(1, 100), R.choice([100, 10**9])
elif KIND == "edge": n, m, hi = [(1, 1, 10**9), (20, 100, 10**9), (20, 1, 10**9), (1, 100, 10**9)][SEED % 4]
else: n, m, hi = 20, R.choice([100, 60, 97, 20]), 10**9
A = None
if R.random() < 0.6 and n > 1 and m > 1:
    A = grouped(n, m)
if A is None: A = make(n, m, hi)
emit((n, m), A)
