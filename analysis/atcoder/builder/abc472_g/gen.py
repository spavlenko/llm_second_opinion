from genlib import KIND, SEED, R, emit
if KIND == "small":
    h, w = R.randint(1, 3), R.randint(1, 4)
elif KIND == "random":
    h, w = R.randint(5, 30), R.randint(5, 30)
elif KIND == "edge":
    h, w = [(1, 1), (30, 1), (1, 30), (30, 30)][SEED % 4]
else:
    h, w = 30, 30
p = R.choice([(1, 1, 1), (3, 3, 1), (1, 1, 0), (5, 1, 1), (1, 5, 1), (2, 2, 3)])
if KIND == "max" and SEED % 6 == 0: p = (1, 1, 0)
if KIND == "max" and SEED % 6 == 1: p = (1, 0, 0)
rows = ["".join(R.choices("+-#", weights=p, k=w)) for _ in range(h)]
emit((h, w), *rows)
