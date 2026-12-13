import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=10**5; p=1; s=0
for _ in range(T):
    n=d[p]; assert 2<=n<=2*10**5; s+=n; assert all(1<=a<=10**9 for a in d[p+1:p+1+n]); p+=1+n
assert p==len(d) and s<=2*10**5
