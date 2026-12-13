import sys, itertools
d=sys.stdin.read().split(); T=int(d[0]); p=1; out=[]
for _ in range(T):
    n=int(d[p]); A=list(map(int,d[p+1:p+1+n])); p+=1+n
    out.append(min(sum((q[i]+q[i+1])//2 for i in range(n-1)) for q in itertools.permutations(A)))
print("\n".join(map(str,out)))
