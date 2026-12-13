n = int(input()); c = 0
for a in range(1, n + 1):
    if a * (a + 1) * (a + 2) > n: break
    for d in range(1, n + 1):
        p = a * (a + d) * (a + 2 * d)
        if p > n: break
        c += 1; L = 3
        while True:
            p *= a + d * L; L += 1
            if p > n: break
            c += 1
print(c)
