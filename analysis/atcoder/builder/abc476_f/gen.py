from genlib import KIND, SEED, R, emit
if KIND == "small":
    n, m = R.randint(1, 7), R.choice([2, 3, 19, R.randint(2, 2 * 10**6)])
elif KIND == "random":
    n, m = R.randint(50, 800), R.randint(2, 2 * 10**6)
elif KIND == "edge":
    n, m = [(1, 2), (1500, 2), (1500, 2 * 10**6), (2, 2 * 10**6)][SEED % 4]
else:
    n, m = 1500, [2 * 10**6, 1999993, 1000, 2 * 10**6, 2, 65536][SEED % 6]
A = [R.randint(1, m - 1) for _ in range(n)]; B = [R.randint(1, m - 1) for _ in range(n)]
if KIND in ("edge", "max") and SEED % 2 == 0:
    A = [m - 1] * n; B = [m - 1] * n
emit((n, m), A, B)
