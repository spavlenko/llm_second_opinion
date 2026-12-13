import sys
a, b, k = map(int, sys.stdin.read().split()); MOD = 998244353
ra = rb = 0; rm = 0; c = 0
for L in range(1, 2 * a * b + 10):   # (n mod a, n mod b) cycles within a*b steps
    ra, rb, rm = (10 * ra + 9) % a, (10 * rb + 9) % b, (10 * rm + 9) % MOD
    if ra == 0 and rb != 0:
        c += 1
        if c == k: print(rm); break
else: print(-1)
