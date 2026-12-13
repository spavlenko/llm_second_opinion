# Any valid arrangement only needs stars at candidates x_i +- d_i; the set of all candidates that
# violate nobody (|c - x_j| >= d_j for all j) is valid iff each person has a candidate at d_i.
import sys
d=sys.stdin.read().split(); p=0
def rd():
    global p; p+=1; return int(d[p-1])
T=rd(); out=[]
for _ in range(T):
    n=rd(); A=[rd() for _ in range(n)]; B=[rd() for _ in range(n)]; q=rd()
    for _ in range(q):
        i=rd()-1; B[i]=rd()
        good=set()
        for k in range(n):
            for c in (A[k]-B[k],A[k]+B[k]):
                if all(abs(c-A[j])>=B[j] for j in range(n)): good.add(c)
        out.append("Yes" if all((A[k]-B[k] in good) or (A[k]+B[k] in good) for k in range(n)) else "No")
print("\n".join(out))
