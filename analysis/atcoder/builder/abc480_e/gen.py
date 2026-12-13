from genlib import KIND, SEED, R, emit
if KIND == "small": n = R.choice([R.randint(1, 100), R.randint(1, 5000), R.randint(5000, 30000)])
elif KIND == "random": n = R.randint(1, 10 ** R.randint(5, 18))
elif KIND == "edge": n = [1, 6, 10**18, 5] [SEED % 4]
else: n = [10**18, 10**18 - 1, 999999999999999989, 6 * 10**17, 2**59, 10**18 - 12345][SEED % 6]
emit(n)
