import sys
from collections import Counter
d=sys.stdin.read().split(); T=int(d[0]); qs=[tuple(map(int,d[1+3*i:4+3*i])) for i in range(T)]
cache={}
def table(N):
    if N not in cache:
        c=Counter()
        for i in range(N+1):
            for j in range(i,N+1):
                a,b=i,j
                while True:
                    c[(a,b)]+=1
                    if a==0: break
                    a,b=b%a,a
        cache[N]=c
    return cache[N]
print("\n".join(str(table(N)[(n,m)]%998244353) for N,n,m in qs))
