import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=10**5 and len(d)==1+3*T; s=0
for i in range(T):
    N,n,m=d[1+3*i:4+3*i]; assert 1<=N<=10**18 and 0<=n<m<=N; s+=N//m
assert s<=10**6
