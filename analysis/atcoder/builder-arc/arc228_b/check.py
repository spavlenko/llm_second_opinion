import sys; d=list(map(int,sys.stdin.read().split())); n=d[0]; assert 1<=n<=2*10**5 and len(d)==1+2*n
assert sorted(d[1:1+n])==list(range(1,n+1)) and all(1<=a<=10**6 for a in d[1+n:])
