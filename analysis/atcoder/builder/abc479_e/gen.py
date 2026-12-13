from genlib import KIND, SEED, R, tree, emit, SHAPES
if KIND == "small":
    n = R.choice([3, 5, 7, 9, 11])
elif KIND == "random":
    n = R.randrange(1001, 5000, 2)
elif KIND == "edge":
    n = [3, 199999, 199999, 199999][SEED % 4]
else:
    n = 199999
shape = {"edge": ["path", "star", "path", "caterpillar"][SEED % 4]}.get(KIND)
if KIND == "max":
    shape = ["path", "star", "random", "binary", "broom", "caterpillar"][SEED % 6]
emit(n, *tree(n, shape, sort_pair=True))
