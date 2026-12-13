from genlib import KIND, SEED, R, emit
if KIND == "small":
    n, k = R.randint(1, 10), R.choice([1, 2, 3, 5, 10, R.randint(1, 20)])
elif KIND == "random":
    n, k = R.randint(1000, 20000), R.choice([7, 100, 10**9, R.randint(1, 10**9)])
elif KIND == "edge":
    n, k = [(1, 1), (200000, 1), (200000, 10**9), (200000, 2)][SEED % 4]
else:
    n, k = 200000, [10**9, 999999937, 3, 1000, 2, 123456789][SEED % 6]
mode = R.random()
if KIND == "edge" and SEED % 4 == 2:
    a = [0] * n
elif mode < 0.3:
    a = [R.randrange(k) for _ in range(n)]
elif mode < 0.6:
    a = [R.choice([0, 1 % k, k - 1]) for _ in range(n)]
else:
    a = [R.randrange(min(k, 3)) for _ in range(n)]
emit((n, k), a)
