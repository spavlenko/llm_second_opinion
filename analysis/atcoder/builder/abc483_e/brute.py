import sys
d = sys.stdin.read().split(); n = int(d[0]); S = d[2:2 + n]
print(sum(1 for i in range(n) for j in range(i + 1, n) if sum(a != b for a, b in zip(S[i], S[j])) <= 2))
