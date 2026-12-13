import sys
d = list(map(int, sys.stdin.read().split())); n = d[0]; A = d[1:1 + 2 * n:2]; B = d[2:2 + 2 * n:2]
slots = [i for i in range(n) for _ in range(B[i])]
def ok(L):
    owner = {}
    def aug(s, seen):
        for pos in range(A[slots[s]], L + 1, A[slots[s]]):
            if pos in seen: continue
            seen.add(pos)
            if pos not in owner or aug(owner[pos], seen): owner[pos] = s; return True
        return False
    return all(aug(s, set()) for s in range(len(slots)))
L = 1
while not ok(L): L += 1
print(L)
