from genlib import KIND, SEED, R, emit
cases=[]
if KIND in ("small","medium"):
    for _ in range(R.randint(1,8)):
        K=R.randint(1,3); hi=R.choice([2,4]) if KIND=="small" else R.choice([5,7])
        if KIND=="medium" and K==3: hi=5
        cases.append((K,[R.randint(1,hi) for _ in range(K+1)]))
else:
    plan=["k1many","onebig","mixed","equal","pow2","mixed"][SEED%6] if KIND=="max" else ["k1many","onebig","equal","tiny"][SEED%4]
    if plan=="k1many": cases=[(1,[R.randint(1,10**9),R.randint(1,10**9)]) for _ in range(100000)]
    elif plan=="onebig": cases=[(200000,[R.randint(1,10**9) for _ in range(200001)])]
    elif plan=="equal":
        v=R.randint(1,10**9); cases=[(200000,[v]*200001)]
    elif plan=="pow2": cases=[(k,[R.choice([1,2,4,8,2**29]) for _ in range(k+1)]) for k in [1,2,4,8,16]*2000][:]
    elif plan=="tiny": cases=[(R.randint(1,3),[1]*R.randint(2,4)) for _ in range(5)]; cases=[(k,[1]*(k+1)) for k,_ in cases]
    else:
        left=200000
        while left>0:
            k=min(left,R.choice([1,2,3,10,1000])); left-=k
            cases.append((k,[R.randint(1,R.choice([3,10**9])) for _ in range(k+1)]))
lines=[len(cases)]
for k,a in cases: lines+= [k,a]
emit(*lines)
