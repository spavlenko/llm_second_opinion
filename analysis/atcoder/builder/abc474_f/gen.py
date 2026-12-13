from genlib import KIND, SEED, R, emit
def built(n, hi):   # apply random operations to an equal array, then hide it as the input
    x = [0] * (n + 1)
    for i in range(1, n + 1):
        if R.random() < 0.5: x[i] = R.randint(0, hi)
    y = [sum(x[i] for i in range(j, n + 1, j)) for j in range(1, n + 1)] if n <= 3000 else None
    if y is None:
        y = [0] * (n + 1)
        for i in range(1, n + 1):
            if x[i]:
                for j in range(1, int(i ** 0.5) + 1):
                    if i % j == 0:
                        y[j] += x[i]
                        if j * j != i: y[i // j] += x[i]
        y = y[1:]
    C = max(y) + R.randint(1, 3)
    return [C - v for v in y]
if KIND == "small": n = R.randint(1, 6); A = built(n, 3) if R.random() < 0.6 else [R.randint(1, 5) for _ in range(n)]
elif KIND == "random": n = R.randint(100, 20000); A = built(n, R.choice([1, 100, 10**4])) if R.random() < 0.8 else [R.randint(1, 10**9) for _ in range(n)]
elif KIND == "edge": n = [1, 200000, 200000, 2][SEED % 4]; A = [[7], [10**9] * 200000, built(200000, 1), [1, 10**9]][SEED % 4]
else: n = 200000; A = built(n, [10**3, 1, 10**3, 5000, 1, 100][SEED % 6]) if SEED % 6 != 4 else [R.randint(1, 10**9) for _ in range(n)]
emit(n, A)
