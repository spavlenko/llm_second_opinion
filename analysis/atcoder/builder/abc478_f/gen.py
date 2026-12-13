from genlib import KIND, SEED, R, emit
if KIND == "small": n = R.randint(1, 7)
elif KIND == "random": n = R.randint(1000, 50000)
elif KIND == "edge": n = [1, 2, 200000, 200000][SEED % 4]
else: n = 200000
rest = list(range(2, n + 1)); style = R.randrange(4) if KIND != "edge" else SEED % 4
if KIND == "max": style = SEED % 4
if style == 0: R.shuffle(rest)
elif style == 1: pass                       # identity
elif style == 2: rest.reverse()
else:                                        # nearly sorted
    for _ in range(max(1, n // 20)):
        if len(rest) > 1:
            i = R.randrange(len(rest) - 1); rest[i], rest[i + 1] = rest[i + 1], rest[i]
emit(n, [1] + rest)
