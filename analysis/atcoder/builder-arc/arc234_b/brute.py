# Reachable flips = GF(2) span of {a,b,c} for every path a-b-c; good iff the state is in the span.
import sys
d=sys.stdin.read().split(); n,m,q=int(d[0]),int(d[1]),int(d[2]); S=d[3]; p=4
adj=[set() for _ in range(n)]
for _ in range(m): u,v=int(d[p])-1,int(d[p+1])-1; p+=2; adj[u].add(v); adj[v].add(u)
basis={}
def reduce(x):
    while x:
        h=x.bit_length()-1
        if h not in basis: return x
        x^=basis[h]
    return 0
for b in range(n):
    for a in adj[b]:
        for c in adj[b]:
            if a<c:
                x=reduce((1<<a)|(1<<b)|(1<<c))
                if x: basis[x.bit_length()-1]=x
st=sum(1<<i for i in range(n) if S[i]=="1"); out=[]
for _ in range(q):
    st^=1<<(int(d[p])-1); p+=1; out.append("Yes" if reduce(st)==0 else "No")
print("\n".join(out))
