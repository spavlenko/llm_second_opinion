import sys
d = sys.stdin.read().split(); h, w = int(d[0]), int(d[1]); g = d[2:2 + h]
states = {tuple(g)}
for a in range(h):
    for b in range(a, h):
        for c in range(w):
            for e in range(c, w):
                states.add(tuple("".join("#" if a <= i <= b and c <= j <= e else g[i][j] for j in range(w)) for i in range(h)))
print(len(states))
