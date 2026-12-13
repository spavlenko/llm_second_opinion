from genlib import KIND, SEED, R, emit
def a():
    s = R.randrange(4)
    if s == 0: return R.randint(1, 30)
    if s == 1: x = R.randint(1, 31622); return x * x + R.choice([0, 1, -1 if x > 1 else 0, 2 * x])   # near squares
    return R.randint(1, 10**9)
if KIND == "small": cases = [(R.randint(1, 2000), a()) for _ in range(R.randint(1, 5))]
elif KIND == "random": cases = [(R.randint(1, 10**R.randint(1, 9)), a()) for _ in range(R.randint(1, 20000))]
elif KIND == "edge": cases = [[(1, 1)], [(10**9, 10**9)] * 200000, [(10**9, 999950884)] * 1000 + [(10**9, 999950883)] * 1000, [(10**9, 2), (10**9, 3), (10**9, 999999999)]][SEED % 4]
else: cases = [(R.randint(10**8, 10**9) if SEED % 2 else 10**9, a()) for _ in range(200000)]
emit(len(cases), *cases)
