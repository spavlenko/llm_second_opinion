import sys, itertools
S, X, Y = sys.stdin.read().split()
def fits(s, i, pat):
    return i + len(pat) <= len(s) and all(p == "?" or p == c for p, c in zip(pat, s[i:i + len(pat)]))
def good(s):
    # ok[i][last] : prefix s[:i] is a parse whose last block is y (last=1) or not (last=0)
    ok = [[False, False] for _ in range(len(s) + 1)]; ok[0][0] = True
    for i in range(len(s)):
        for last in (0, 1):
            if not ok[i][last]: continue
            if fits(s, i, X): ok[i + len(X)][0] = True
            if last == 0 and fits(s, i, Y): ok[i + len(Y)][1] = True
    return ok[len(s)][0] or ok[len(s)][1]
qs = [i for i, c in enumerate(S) if c == "?"]; cnt = 0
for bits in itertools.product("01", repeat=len(qs)):
    s = list(S)
    for i, b in zip(qs, bits): s[i] = b
    cnt += good("".join(s))
print(cnt % 998244353)
