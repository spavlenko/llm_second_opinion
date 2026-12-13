from genlib import KIND, SEED, R, emit
def case(n,q,span):
    A=sorted(R.sample(range(0,span+1),n))
    stars=sorted(R.sample(range(-span//4,span+span//4+1),R.randint(1,max(1,min(n,5) if KIND in("small","medium") else n//3+1))))
    import bisect
    def dist(x):
        k=bisect.bisect_left(stars,x); return min(abs(x-stars[j]) for j in (k-1,k) if 0<=j<len(stars))
    B=[dist(x) for x in A]; B=[max(0,b+R.choice([0,0,0,0,1,-1])) if R.random()<0.2 else b for b in B]
    Q=[]
    for _ in range(q):
        i=R.randrange(n); t=dist(A[i]); s=max(0,t+R.choice([0,0,0,1,-1,2,-2,R.randint(-span,span)]))
        Q.append((i+1,min(s,10**9)))
    B=[min(b,10**9) for b in B]
    return n,A,B,Q
cs=[]
if KIND=="small": cs=[case(R.randint(1,5),R.randint(1,6),R.choice([6,12,20])) for _ in range(R.randint(1,4))]
elif KIND=="medium": cs=[case(R.randint(20,120),R.randint(50,150),R.choice([300,10**4,10**9])) for _ in range(R.randint(1,3))]
elif KIND=="edge":
    cs=[[case(1,1,0)],[case(150000,150000,10**9)],[case(150000,150000,150000-1)],[case(20000,20000,10**9) for _ in range(10)]][SEED%4]
else:
    cs=[[case(150000,150000,10**9),case(50000,50000,10**9)],[case(150000,150000,200000)],[case(20000,20000,10**9) for _ in range(10)],
        [case(150000,150000,10**9)],[case(100000,100000,10**6),case(100000,100000,10**9)],[case(150000,150000,10**9)]][SEED%6]
lines=[len(cs)]
for n,A,B,Q in cs: lines+=[n,A,B,len(Q),*Q]
emit(*lines)
