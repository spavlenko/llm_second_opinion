from genlib import KIND, SEED, R, emit
if KIND == "small": n = R.randint(1, 10); h = R.choice([1, 2, 3, 2 * n])
elif KIND == "random": n = R.randint(1000, 200000); h = R.choice([2, 10, 1000, 2 * n])
elif KIND == "edge": n = [1, 200000, 200000, 200000][SEED % 4]; h = [2, 1, 2 * 200000, 2][SEED % 4]
else: n = 200000; h = [400000, 400000, 50, 2, 400000, 1000][SEED % 6]
h = min(h, 2 * n)
C = [(R.randint(1, h), R.randint(1, h)) for _ in range(n)]
if KIND == "max" and SEED % 6 == 1: C = [(i % (2 * n) + 1, i % (2 * n) + 1) if R.random() < 0.3 else (R.randint(1, h), R.randint(1, h)) for i in range(n)]
if KIND == "max" and SEED % 6 == 4: C = [(1 + i % 7, 1 + (i * 3 + 1) % 7) for i in range(n)]   # few repeated pairs
emit(n, *C)
