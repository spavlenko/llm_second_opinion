# The x0 values sum to A_1, so enumerate partitions of A_1 into positive parts.
import sys
d=sys.stdin.read().split(); T=int(d[0]); p=1; out=[]
for _ in range(T):
    n=int(d[p]); A=list(map(int,d[p+1:p+1+n])); p+=1+n
    best=-1
    if all(a==0 for a in A): best=0
    else:
        def rec(left,mx,parts):
            global best
            if left==0:
                v=[sum(x>>i for x in parts) for i in range(n)]
                if v==A and (best==-1 or len(parts)<best): best=len(parts)
                return
            for x in range(min(left,mx),0,-1): rec(left-x,x,parts+[x])
        rec(A[0],A[0],[])
    out.append(best)
print("\n".join(map(str,out)))
