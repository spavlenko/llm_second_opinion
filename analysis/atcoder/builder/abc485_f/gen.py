from genlib import KIND, SEED, R, emit
if KIND == "small": n, m, hv = R.randint(1, 8), R.randint(1, 12), R.choice([5, 10**9])
elif KIND == "random": n, m, hv = R.randint(10, 100), R.randint(100, 3000), R.choice([10, 10**9])
elif KIND == "edge": n, m, hv = [(1, 1, 10**9), (100, 10**4, 10**9), (100, 1, 10**9), (100, 10**4, 1)][SEED % 4]
else: n, m, hv = 100, 10**4, 10**9
st = R.randrange(3) if KIND != "max" else SEED % 3
if st == 0: It = [(R.randint(1, m), R.randint(1, hv)) for _ in range(n)]
elif st == 1: It = [(R.randint(max(1, m // 2), m), R.randint(1, hv)) for _ in range(n)]
else: It = [(R.randint(1, max(1, m // 10)), R.randint(1, hv)) for _ in range(n)]
if KIND == "edge" and SEED % 4 == 1: It = [(m, 10**9)] * n
emit((n, m), *It)
