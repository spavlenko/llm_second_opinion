import sys; d=list(map(int,sys.stdin.read().split())); T=d[0]; assert 1<=T<=2*10**5; p=1; s=0
for _ in range(T):
    k=d[p]; assert 1<=k<=2*10**5; s+=k; assert all(1<=a<=10**9 for a in d[p+1:p+2+k]); p+=2+k
assert p==len(d) and s<=2*10**5
