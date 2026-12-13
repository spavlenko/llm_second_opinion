import sys
d = list(map(int, sys.stdin.read().split())); out = []
for k in range(d[0]):
    l, r = d[1 + 2 * k], d[2 + 2 * k]
    pc = [bin(i).count("1") for i in range(l, r + 1)]
    best = [1] * len(pc)   # longest non-increasing subsequence = min number of strictly increasing chains
    for i in range(len(pc)):
        for j in range(i):
            if pc[j] >= pc[i]: best[i] = max(best[i], best[j] + 1)
    out.append(max(best))
print(*out, sep="\n")
