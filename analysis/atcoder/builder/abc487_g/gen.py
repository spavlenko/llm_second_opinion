from genlib import KIND, SEED, R, emit
if KIND == "small": n, ha, hb = R.randint(1, 4), R.choice([6, 12, 30]), R.randint(1, 4)
elif KIND == "random": n, ha, hb = R.randint(5, 18), R.choice([100, 6 * 10**5]), R.choice([10, 10**9])
elif KIND == "edge": n, ha, hb = [(1, 1, 1), (18, 18, 10**9), (18, 6 * 10**5, 10**9), (1, 6 * 10**5, 10**9)][SEED % 4]
else: n, ha, hb = 18, [6 * 10**5, 100, 36, 6 * 10**5, 1000, 6 * 10**5][SEED % 6], 10**9
if KIND == "edge" and SEED % 4 == 1: A = list(range(1, 19))
elif KIND == "max" and SEED % 3 == 0: A = sorted(R.sample([2**i * 3**j for i in range(20) for j in range(13) if 2**i * 3**j <= ha], n))
else: A = sorted(R.sample(range(1, ha + 1), min(n, ha)))
emit(len(A), *[(a, R.randint(1, hb)) for a in A])
