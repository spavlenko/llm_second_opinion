from genlib import KIND, SEED, R, emit
if KIND == "small":
    n, m = R.randint(2, 8), R.randint(1, 8)
elif KIND == "random":
    n, m = R.randint(1000, 20000), R.randint(1000, 20000)
elif KIND == "edge":
    n, m = [(2, 1), (200000, 200000), (200000, 200000), (200000, 200000)][SEED % 4]
else:
    n, m = 200000, 200000
p = list(range(1, n + 1))
style = SEED % 6 if KIND in ("max", "edge") else R.randrange(6)
if style == 1: p.reverse()
elif style != 2: R.shuffle(p)
q = []
for _ in range(m):
    if style == 2 or (KIND == "edge" and SEED % 4 == 1): l, r = 1, n
    elif style == 3: l = R.randint(1, n - 1); r = min(n, l + R.randint(1, 3))
    else:
        l, r = sorted(R.sample(range(1, n + 1), 2))
    q.append((l, r))
emit((n, m), p, *q)
