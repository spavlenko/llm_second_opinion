import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=10**4; p=1
for _ in range(T):
    n=d[p]; assert 1<=n<=30; assert all(0<=a<=10**9 for a in d[p+1:p+1+n]); p+=1+n
assert p==len(d)
