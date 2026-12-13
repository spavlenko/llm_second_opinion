import sys; t=sys.stdin.read().split(); n,m,q=map(int,t[:3]); S=t[3]; assert 3<=n<=2*10**5 and n-1<=m<=2*10**5 and 1<=q<=2*10**5
assert len(S)==n and set(S)<={"0","1"}; d=list(map(int,t[4:])); assert len(d)==2*m+q
par=list(range(n+1)); es=set()
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for i in range(m):
    u,v=d[2*i],d[2*i+1]; assert 1<=u<=n and 1<=v<=n and u!=v; e=(min(u,v),max(u,v)); assert e not in es; es.add(e); par[f(u)]=f(v)
assert len({f(x) for x in range(1,n+1)})==1 and all(1<=x<=n for x in d[2*m:])
