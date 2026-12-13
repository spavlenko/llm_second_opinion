import sys; d=list(map(int,sys.stdin.read().split())); n=d[0]; assert 2<=n<=2*10**5 and len(d)==n and all(1<=c<=n for c in d[1:])
