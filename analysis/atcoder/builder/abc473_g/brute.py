# Plays the game for every arrangement with the flip-known-else-flip-leftmost-unknown strategy.
import sys, itertools
from fractions import Fraction
n, k = map(int, sys.stdin.read().split()); MOD = 998244353
hit = tot = 0
for perm in itertools.permutations(range(1, n + 1)):
    known = {}; nxt = 0; ops = 0; x = 1
    while x <= n:
        ops += 1
        if x in known: x += 1; continue
        v = perm[nxt]; nxt += 1
        if v == x: x += 1
        else: known[v] = 1
    tot += 1; hit += ops == k
fr = Fraction(hit, tot); print(fr.numerator * pow(fr.denominator, MOD - 2, MOD) % MOD)
