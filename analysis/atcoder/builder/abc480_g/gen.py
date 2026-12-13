from genlib import KIND, SEED, R, emit
if KIND == "small": n, h = R.randint(2, 10), R.choice([2, 5, 20, 10**9])
elif KIND == "random": n, h = R.randint(1000, 50000), R.choice([10, 10**9])
elif KIND == "edge": n, h = [(2, 10**9), (200000, 1), (200000, 10**9), (3, 10**9)][SEED % 4]
else: n, h = 200000, 10**9
st = R.randrange(4) if KIND != "max" else SEED % 4
if st == 0: A = [R.randint(1, h) for _ in range(n)]
elif st == 1: A = sorted(R.randint(1, h) for _ in range(n))
elif st == 2: A = [R.choice([1, h]) for _ in range(n)]
else:
    A = [R.randint(1, h)]
    for _ in range(n - 1): A.append(min(h, max(1, A[-1] + R.randint(-h // 50 - 1, h // 50 + 1))))
emit(n, A)
