from genlib import KIND, SEED, R, emit
if KIND == "small": n = R.randint(2, 14)
elif KIND == "random": n = R.randint(1000, 200000)
elif KIND == "edge": n = [2, 200000, 200000, 3][SEED % 4]
else: n = 200000
st = R.randrange(5) if KIND != "max" else SEED % 5
if KIND == "edge": st = [0, 1, 4, 1][SEED % 4]
if st == 0: A = [R.randint(1, R.choice([2, 3, 10**9])) for _ in range(n)]
elif st == 1: A = [1] * n   # all equal: no mismatches anywhere
else:   # periodic with sparse noise: many near-matches
    per = [R.randint(1, 3) for _ in range(R.randint(1, 6 if st != 4 else 2))]
    A = [per[i % len(per)] for i in range(n)]
    for _ in range(R.randint(1, max(1, n // [50, 5, 1000][st - 2]))): A[R.randrange(n)] = R.randint(1, 10**9 if st == 3 else 4)
emit(n, A)
