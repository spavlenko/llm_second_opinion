import sys
d = sys.stdin.read().split(); n = int(d[0]); s = list(d[1]); q = int(d[2]); p = 3; out = []
def reach(L):
    cur = {""}; allx = {""}
    for _ in range(L):
        nxt = set()
        for w in cur:
            for i in range(len(w) + 1):
                for ins in ("A", "AB"):
                    x = w[:i] + ins + w[i:]
                    if len(x) <= L: nxt.add(x)
        cur = nxt - allx; allx |= cur
    return allx
R = reach(min(n, 10))
for _ in range(q):
    if d[p] == "1": s[int(d[p + 1]) - 1] = d[p + 2]
    else: out.append("Yes" if "".join(s[int(d[p + 1]) - 1:int(d[p + 2])]) in R else "No")
    p += 3
print(*out, sep="\n")
