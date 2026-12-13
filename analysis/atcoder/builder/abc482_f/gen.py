from genlib import KIND, SEED, R, emit
if KIND == "small": n, m = R.choice([1, 2, 6, 12, R.randint(1, 60), 30, 64, 49]), R.randint(1, 40)
elif KIND == "random": n, m = R.randint(1, 10**14), R.randint(1, 4 * 10**5)
elif KIND == "edge": n, m = [(1, 1), (1, 400000), (2, 399989), (10**14, 400000)][SEED % 4]
else: n, m = [(2, 399989), (3 * 2**40, 400000), (97 * 89 * 83 * 79 * 73 * 71, 399999), (10**14 - 31, 397837), (614889782588491410 // 6148897 or 614889782588491, 400000), (99999999999973, 399989)][SEED % 6]
n = min(n, 10**14)
emit((n, m))
