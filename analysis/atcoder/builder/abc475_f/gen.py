from genlib import KIND, SEED, R, emit
if KIND == "small": h, w = R.randint(1, 4), R.randint(1, 4)
elif KIND == "random": h = R.randint(1, 300); w = R.randint(1, 200000 // h)
elif KIND == "edge": h, w = [(1, 1), (1, 200000), (200000, 1), (447, 447)][SEED % 4]
else: h, w = [(447, 447), (400, 500), (200, 1000), (1000, 200), (2, 100000), (447, 447)][SEED % 6]
pw = R.choice([0.02, 0.1, 0.5, 0.9, 1.0]) if KIND != "max" else [0.5, 0.05, 0.9, 0.01, 0.5, 1.0][SEED % 6]
emit((h, w), *["".join("." if R.random() < pw else "#" for _ in range(w)) for _ in range(h)])
