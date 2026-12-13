import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=125000; p=1; s=0
for _ in range(T):
    n=d[p]; p+=1; assert 2<=n<=250000; s+=n
    for i in range(n): a,b=d[p],d[p+1]; p+=2; assert 1<=a<=2*n and 1<=b<=2*n and a!=b
assert p==len(d) and s<=250000
