from genlib import KIND, SEED, R, emit
def pair(hi, span=None):
    l = R.randint(1, hi)
    r = min(hi, l + R.randint(0, span)) if span else R.randint(l, hi)
    if R.random() < 0.2: l = 1 << R.randint(0, hi.bit_length() - 1)
    if R.random() < 0.2: r = max(l, (1 << R.randint(0, hi.bit_length())) - 1)
    l, r = min(l, r), max(l, r)
    return l, min(r, hi)
if KIND == "small":
    cases = [pair(300, R.choice([5, 50, 300])) for _ in range(R.randint(1, 5))]
elif KIND == "random":
    hi = 10**R.randint(3, 18); cases = [pair(hi) for _ in range(R.randint(100, 10**4))]
elif KIND == "edge":
    cases = [[(1, 1)], [(10**18, 10**18)], [(1, 10**18)] * 10**4, [((1 << 59) - 1, 1 << 59)]][SEED % 4]
else:
    cases = [pair(10**18, R.choice([None, 10, 1000])) for _ in range(10**4)]
emit(len(cases), *cases)
