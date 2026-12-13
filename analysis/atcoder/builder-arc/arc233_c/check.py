import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=10**5; p=1; s=0
for _ in range(T):
    n=d[p]; p+=1; assert 2<=n<=3*10**5; s+=n; par=list(range(n+1))
    def f(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for i in range(n-1):
        u,v=d[p],d[p+1]; p+=2; assert 1<=u<v<=n; a,b=f(u),f(v); assert a!=b; par[a]=b
assert p==len(d) and s<=3*10**5
