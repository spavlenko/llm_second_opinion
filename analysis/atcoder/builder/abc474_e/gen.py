from genlib import KIND, SEED, R, emit

def case(n, hi):
    rows = []
    for _ in range(n):
        a = R.randint(2, hi); rows.append((a, R.randint(1, a - 1)))
    if R.random() < 0.3:
        rows = [(a, R.choice([1, a - 1])) for a, _ in rows]
    return rows

if KIND == "small":
    ns = [R.randint(1, 4) for _ in range(R.randint(1, 4))]; hi = R.choice([3, 10, 100])
elif KIND == "random":
    ns = [R.randint(1, 50) for _ in range(R.randint(100, 2000))]; hi = 10**9
elif KIND == "edge":
    ns, hi = [([1] * 200000, 10**9), ([200000], 10**9), ([200000], 2), ([2] * 100000, 10**9)][SEED % 4]
else:
    ns = [[200000], [1] * 200000, [1000] * 200, [100000, 100000], [200000], [7] * 28571][SEED % 6]
    hi = 10**9
lines = [len(ns)]
for n in ns:
    lines.append(n); lines.extend(case(n, hi))
emit(*lines)
