import sys
d = sys.stdin.read().split(); h, w = int(d[0]), int(d[1]); g = "".join(d[2:2 + h])
def val(s): return s.count("+") - s.count("-")
def op(s, c):
    s = list(s); st = [c]; s_seen = {c}
    while st:
        x = st.pop(); i, j = divmod(x, w)
        for ni, nj in ((i, j - 1), (i, j + 1), (i + 1, j)):
            if 0 <= ni < h and 0 <= nj < w:
                y = ni * w + nj
                if y not in s_seen and s[y] != "#":
                    s_seen.add(y); st.append(y)
    for y in s_seen: s[y] = "#"
    return "".join(s)
seen = {g}; st = [g]; best = val(g)
while st:
    s = st.pop(); best = max(best, val(s))
    for c in range(h * w):
        if s[c] != "#":
            t = op(s, c)
            if t not in seen: seen.add(t); st.append(t)
print(best)
