import sys
d = list(map(int, sys.stdin.read().split())); n = d[0]; P = [(d[1 + 2 * i], d[2 + 2 * i]) for i in range(n)]; q = d[1 + 2 * n]
print(*(sum((x + a) % b for a, b in P) for x in d[2 + 2 * n:2 + 2 * n + q]), sep="\n")
