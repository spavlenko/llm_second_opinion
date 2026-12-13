import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=10**4; p=1; s=0
for _ in range(T):
    n=d[p]; assert 1<=n<=100; s+=n**3; assert all(-10**9<=a<=10**9 for a in d[p+1:p+1+2*n]); p+=1+2*n
assert p==len(d) and s<=10**6
