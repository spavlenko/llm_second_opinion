from genlib import KIND, SEED, R, emit
def case(n, m, hc):
    pairs = set()
    while len(pairs) < m:
        u, v = sorted(R.sample(range(1, n + 1), 2)); pairs.add((u, v))
    return [(n, m)] + [(u, v, R.randint(1, hc)) for u, v in pairs]
cases = []
if KIND == "small":
    for _ in range(R.randint(1, 3)):
        n = R.randint(2, 5); m = R.randint(1, min(7, n * (n - 1) // 2)); cases.append(case(n, m, R.choice([1, 2, 3, 10**9])))
elif KIND == "random":
    for _ in range(R.randint(1, 5)):
        n = R.randint(2, 30000); m = R.randint(1, min(30000, n * (n - 1) // 2)); cases.append(case(n, m, R.choice([1, 5, 1000, 10**9])))
elif KIND == "edge":
    k = SEED % 4
    if k == 0: cases = [case(2, 1, 10**9) for _ in range(100000)]
    elif k == 1: cases = [case(200000, 199999, 1)]
    elif k == 2:   # path with increasing weights: answer near 2e14
        n = 200000; cases = [[(n, n - 1)] + [(i, i + 1, 10**9 - n + i) for i in range(1, n)]]
    else: cases = [case(633, 200000, 10**9)]
else:
    n, m = [(200000, 200000), (100000, 200000), (632, 199000), (200000, 200000), (1000, 200000), (200000, 199999)][SEED % 6]
    cases = [case(n, m, [10**9, 3, 10**9, 100, 10**9, 2][SEED % 6])]
emit(len(cases), *[x for c in cases for x in c])
