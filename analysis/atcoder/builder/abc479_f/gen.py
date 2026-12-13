from genlib import KIND, SEED, R, emit
if KIND == "small": n, h = R.randint(1, 4), R.choice([4, 6, 7])
elif KIND == "random": n, h = R.randint(1000, 50000), R.choice([10**5, 10**9])
elif KIND == "edge": n, h = [(1, 10**9), (200000, 10**9), (200000, 199999), (2, 1)][SEED % 4]
else: n, h = 200000, [10**9, 199999, 400000, 10**9, 250000, 10**9][SEED % 6]
S = R.sample(range(0, h + 1), n); T = R.sample(range(0, h + 1), n)
if KIND == "edge" and SEED % 4 == 2: S = list(range(n)); T = list(range(n))[::-1]
if KIND == "max" and SEED % 3 == 1: T = sorted(T, reverse=True); S.sort()
if KIND == "random" and SEED % 2: T = [s + R.randint(-3, 3) for s in S]; T = list(dict.fromkeys(min(h, max(0, t)) for t in T)); S = S[:len(T)]; n = len(S)
emit(n, S, T)
