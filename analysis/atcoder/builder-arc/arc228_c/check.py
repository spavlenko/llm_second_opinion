import sys; d=list(map(int,sys.stdin.read().split())); n=d[0]; assert 2<=n<=2*10**5 and len(d)==1+n and sorted(d[1:])==list(range(1,n+1))
