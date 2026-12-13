import sys
d = sys.stdin.read().split(); n = int(d[0])
E = [(int(d[1 + 2 * i]) - 1, int(d[2 + 2 * i]) - 1) for i in range(n - 1)]
x = [0] * n
for i, (a, b) in enumerate(E):
    adj = [[] for _ in range(n)]
    for j, (u, v) in enumerate(E):
        if j != i:
            adj[u].append(v); adj[v].append(u)
    seen = {a}; st = [a]
    while st:
        u = st.pop()
        for w in adj[u]:
            if w not in seen:
                seen.add(w); st.append(w)
    big = seen if len(seen) * 2 > n else set(range(n)) - seen
    for v in big:
        x[v] += i + 1
print(*x)
