# Cutting into pieces that are dealt to people: a group of c cakes shared by k people needs k-1
# cuts at least and at most, so cuts = M - (max number of groups), each group's sum a multiple
# of S/M. Enumerate every set partition of the cakes.
import sys
d = list(map(int, sys.stdin.read().split())); n, m = d[0], d[1]; A = d[2:2 + n]; t = sum(A) // m
best = 0
def rec(i, groups):
    global best
    if i == n:
        if all(s % t == 0 for s in groups): best = max(best, len(groups))
        return
    for g in range(len(groups)):
        groups[g] += A[i]; rec(i + 1, groups); groups[g] -= A[i]
    groups.append(A[i]); rec(i + 1, groups); groups.pop()
rec(0, [])
print(m - best)
