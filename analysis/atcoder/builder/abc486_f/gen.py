from genlib import KIND, SEED, R, emit
def case(n, ha, hb, hm):
    A = R.sample(range(1, ha + 1), n)
    return [(n, R.randint(0, hm))] + [(a, R.randint(1, hb)) for a in A]
if KIND == "small":
    cs = []
    for _ in range(R.randint(1, 4)):
        n = R.randint(1, 3); bs = [R.randint(1, 3) for _ in range(n)]
        while sum(bs) > 6: bs[bs.index(max(bs))] -= 1
        A = R.sample(range(1, 8), n); cs.append([(n, R.randint(0, 6))] + list(zip(A, bs)))
elif KIND == "random":
    cs = [case(k, 10**9, R.choice([3, 10**9]), R.choice([10, 10**12, 10**18])) for k in [R.randint(1, 50) for _ in range(R.randint(10, 1000))]]
elif KIND == "edge":
    cs = [[[(1, 0), (10**9, 10**9)]], [[(1, 10**18), (1, 10**9)]] * 1000,
          [case(200000, 10**9, 10**9, 10**18)], [case(200000, 200000, 1, 10**18)]][SEED % 4]
else:
    hb, hm = [(10**9, 10**18), (5, 10**18), (10**9, 10**9), (2, 10**5), (10**9, 10**15), (10**9, 0)][SEED % 6]
    cs = [case(200000, 10**9, hb, hm)] if SEED % 2 == 0 else [case(100, 10**9, hb, hm) for _ in range(2000)]
lines = [len(cs)]
for c in cs: lines.extend(c)
emit(*lines)
