import sys, itertools
d=sys.stdin.read().split(); n=int(d[0]); C=list(map(int,d[1:n])); cnt=0
for H in itertools.permutations(range(1,n+1)):
    ok=True
    for x in range(1,n):
        v=0; m=0
        for i in range(x-1,-1,-1):
            if H[i]>m: v+=1; m=H[i]
        m=0
        for i in range(x,n):
            if H[i]>m: v+=1; m=H[i]
        if v!=C[x-1]: ok=False; break
    cnt+=ok
print(cnt%998244353)
