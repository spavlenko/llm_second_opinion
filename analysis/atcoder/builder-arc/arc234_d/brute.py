# Simulate every initial state; the state is the multiset of weights on the red plate (which
# equal-weight stone moves does not matter), and a repeated state means the process never ends.
import sys
d=sys.stdin.read().split(); n=int(d[0]); W=list(map(int,d[1:1+n])); tot=sum(W); cnt=0
for mask in range(1<<n):
    red=sorted(W[i] for i in range(n) if mask>>i&1); blue=sorted(W[i] for i in range(n) if not mask>>i&1)
    seen=set(); fin=True
    while 2*sum(red)!=tot:
        key=tuple(red)
        if key in seen: fin=False; break
        seen.add(key)
        if sum(red)>sum(blue): x=red.pop(0); blue.append(x); blue.sort()
        else: x=blue.pop(0); red.append(x); red.sort()
    cnt+=fin
print(cnt%998244353)
