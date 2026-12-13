import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=10; p=1; sn=sq=0
for _ in range(T):
    n=d[p]; p+=1; assert 1<=n<=150000; A=d[p:p+n]; B=d[p+n:p+2*n]; p+=2*n
    assert A[0]>=0 and A[-1]<=10**9 and all(A[i]<A[i+1] for i in range(n-1)) and all(0<=b<=10**9 for b in B)
    q=d[p]; p+=1; assert 1<=q<=150000
    for i in range(q): assert 1<=d[p]<=n and 0<=d[p+1]<=10**9; p+=2
    sn+=n; sq+=q
assert p==len(d) and sn<=2*10**5 and sq<=2*10**5
