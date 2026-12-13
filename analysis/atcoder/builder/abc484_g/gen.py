from genlib import KIND, SEED, R, emit
def pat(k, pq): return "".join(R.choices("01?", weights=(1, 1, pq), k=k))
if KIND == "small": n, lx, ly, pq = R.randint(1, 12), R.randint(1, 3), R.randint(1, 3), R.choice([0, 1, 3])
elif KIND == "random": n, lx, ly, pq = R.randint(100, 2000), R.randint(1, 8), R.randint(1, 8), R.choice([0, 1, 3])
elif KIND == "edge": n, lx, ly, pq = [(1, 1, 1, 9), (2000, 1, 1, 9), (2000, 8, 8, 9), (2000, 8, 1, 0)][SEED % 4]
else: n, lx, ly, pq = 2000, R.randint(1, 8), R.randint(1, 8), [9, 1, 3, 9, 0.3, 30][SEED % 6]
X, Y = pat(lx, pq), pat(ly, pq)
if R.random() < 0.7:     # S built from blocks, then partly masked, so answers are rarely 0
    s, last = "", "x"
    while len(s) < n:
        b = "x" if last == "y" or R.random() < 0.5 else "y"; last = b
        s += "".join(c if c != "?" else R.choice("01") for c in (X if b == "x" else Y))
    s = s[:n] if R.random() < 0.3 else s
    S = "".join("?" if R.random() < pq / (pq + 2) else c for c in s)[:2000]
else:
    S = pat(n, pq)
emit(S, X, Y)
