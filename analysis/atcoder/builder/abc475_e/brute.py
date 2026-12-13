import sys
d = sys.stdin.read().split(); n, m, k = map(int, d[:3]); T = d[3]; S = [list(x) for x in d[4:4 + n]]
q = int(d[4 + n]); p = 5 + n; out = []
for _ in range(q):
    i, j = int(d[p]) - 1, int(d[p + 1]) - 1; p += 2
    S[i][j] = "x" if S[i][j] == "o" else "o"
    und = set(range(n)); qual = set()
    for c in range(k):
        cor = {u for u in und if S[u][c] == T[c]}
        if len(qual) + len(cor) <= m: qual |= cor; und -= cor
        else: und -= und - cor
    out.append("Yes" if i in qual else "No")
print(*out, sep="\n")
