from genlib import KIND, SEED, R, emit
if KIND == "small": n, hi = R.randint(2, 7), R.choice([1, 3, 10, 10**6])
elif KIND == "random": n, hi = R.randint(1000, 50000), R.choice([10, 1000, 10**6])
elif KIND == "edge": n, hi = [(2, 0), (200000, 10**6), (200000, 1), (2, 10**6)][SEED % 4]
else: n, hi = 200000, 10**6
A = [R.randint(-hi, hi) for _ in range(n)]; B = [R.randint(-hi, hi) for _ in range(n)]
if R.random() < 0.3 or (KIND == "max" and SEED % 3 == 0):   # mostly on a line, some noise
    p, q = R.randint(-5, 5) or 1, R.randint(-5, 5)
    for i in range(n):
        t = R.randint(-hi // 5 - 1, hi // 5 + 1); A[i], B[i] = p * t, q * t
        if R.random() < 0.3: A[i] += R.randint(-3, 3); B[i] += R.randint(-3, 3)
    A = [max(-10**6, min(10**6, x)) for x in A]; B = [max(-10**6, min(10**6, x)) for x in B]
if KIND == "edge" and SEED % 4 == 3: A, B = [10**6, -10**6], [-10**6, 10**6]
emit(n, A, B)
