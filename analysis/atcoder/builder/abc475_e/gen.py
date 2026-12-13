from genlib import KIND, SEED, R, emit
if KIND == "small": n, k, q = R.randint(1, 8), R.randint(1, 5), R.randint(1, 8)
elif KIND == "random": n, k, q = R.randint(100, 5000), R.randint(5, 200), R.randint(100, 10000)
elif KIND == "edge": n, k, q = [(1, 1, 1), (30000, 200, 50000), (30000, 1, 50000), (30000, 200, 50000)][SEED % 4]
else: n, k, q = 30000, 200, 50000
m = R.randint(1, n)
if KIND == "edge" and SEED % 4 == 3: m = n
T = "".join(R.choice("ox") for _ in range(k))
pc = R.choice([0.5, 0.8, 0.95])
base = [c if R.random() < pc else ("x" if c == "o" else "o") for c in T]
S = []
for _ in range(n):   # similar participants, so the trie path is long and contested
    S.append("".join(c if R.random() < R.choice([0.9, 0.97]) else ("x" if c == "o" else "o") for c in base))
Qs = [(R.randint(1, n), R.randint(1, min(k, R.choice([k, 3])))) for _ in range(q)]
emit((n, m, k), T, *S, q, *Qs)
