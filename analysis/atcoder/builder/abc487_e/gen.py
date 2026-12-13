from genlib import KIND, SEED, R, emit
if KIND == "small": a, b, k = R.randint(2, 40), R.randint(2, 40), R.randint(1, 6)
elif KIND == "random": a, b, k = R.randint(2, 10**6), R.randint(2, 10**6), R.randint(1, 10**12)
elif KIND == "edge": a, b, k = [(2, 2, 1), (3, 9, 10**12), (999983, 999979, 10**12), (10**6, 10**6, 1)][SEED % 4]
else: a, b, k = R.choice([999983, 999999, 3 * 7 * 11 * 13 * 37, 10**6 - 17, 333667, 998001]), R.randint(2, 10**6), R.choice([10**12, R.randint(1, 10**12)])
if R.random() < 0.3: b = a * R.randint(1, max(1, 10**6 // a))
emit((a, b, k))
