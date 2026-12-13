from genlib import KIND, SEED, R, emit
if KIND == "small": n, m, k = R.randint(2, 30), R.randint(2, 6), R.choice([1, 2, 3, 26])
elif KIND == "random": n, m, k = R.randint(1000, 50000), R.randint(2, 6), R.choice([2, 3, 5, 26])
elif KIND == "edge": n, m, k = [(2, 2, 1), (200000, 2, 26), (200000, 6, 1), (200000, 6, 2)][SEED % 4]
else: n, m, k = 200000, [6, 6, 5, 3, 6, 4][SEED % 6], [26, 3, 4, 26, 2, 26][SEED % 6]
al = "abcdefghijklmnopqrstuvwxyz"[:k]
if R.random() < 0.4:   # clustered around a few centres, so many pairs are close
    cs = ["".join(R.choices(al, k=m)) for _ in range(R.randint(1, 20))]
    S = []
    for _ in range(n):
        s = list(R.choice(cs))
        for _ in range(R.randint(0, 3)): s[R.randrange(m)] = R.choice(al)
        S.append("".join(s))
else:
    S = ["".join(R.choices(al, k=m)) for _ in range(n)]
emit((n, m), *S)
