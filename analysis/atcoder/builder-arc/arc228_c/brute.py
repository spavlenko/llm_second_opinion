import sys
d=sys.stdin.read().split(); n=int(d[0]); P=list(map(int,d[1:1+n])); t=0
for mask in range(1<<n):
    idx=[i for i in range(n) if mask>>i&1]; Q=P[:]; vals=sorted(Q[i] for i in idx)
    for i,v in zip(idx,vals): Q[i]=v
    t+=sum(1 for i in range(n) for j in range(i+1,n) if Q[i]>Q[j])
print(t%998244353)
