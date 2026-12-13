import sys; d=list(map(int,sys.stdin.read().split())); n=d[0]; assert 2<=n<=500 and len(d)==1+n and all(1<=w<=500 for w in d[1:])
