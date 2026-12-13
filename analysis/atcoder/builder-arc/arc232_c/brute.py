# With t "+1" operations in total, an element a can end at:
#   a + t (no flips), -a + c (one flip), a + c (two flips), |c| <= t, c = t mod 2;
# more flips give nothing new. So try every t up to a safe bound and take a min-cost matching.
import sys, itertools
d=sys.stdin.read().split(); T=int(d[0]); p=1; out=[]
def cost(a,b,t):
    if b==a+t: return 0
    c=b+a
    if abs(c)<=t and (c-t)%2==0: return 1
    c=b-a
    if abs(c)<=t and (c-t)%2==0: return 2
    return None
for _ in range(T):
    n=int(d[p]); A=list(map(int,d[p+1:p+1+n])); B=list(map(int,d[p+1+n:p+1+2*n])); p+=1+2*n
    V=max(abs(x) for x in A+B); best=None
    for t in range(0,2*V+4):
        if best is not None and t>=best: break
        M=[[cost(a,b,t) for b in B] for a in A]
        for perm in itertools.permutations(range(n)):
            s=t
            for i in range(n):
                c=M[i][perm[i]]
                if c is None: s=None; break
                s+=c
            if s is not None and (best is None or s<best): best=s
    out.append(-1 if best is None else best)
print("\n".join(map(str,out)))
