from genlib import KIND, SEED, R, emit
cs=[]
if KIND in ("small","medium"):
    Ns=[R.randint(1,40 if KIND=="small" else 700) for _ in range(R.randint(1,2 if KIND=="medium" else 3))]
    for N in Ns:
        for _ in range(R.randint(1,6)):
            m=R.randint(1,N); n=R.choice([0,R.randrange(m),m-1,m//2,R.randrange(m)]); cs.append((N,n,m))
else:
    plan=(["big","small_m","one","mixed"] if KIND=="edge" else ["big","small_m","mixed","budget","big","budget"])[SEED%(4 if KIND=="edge" else 6)]
    if plan=="big":
        for _ in range(100000):
            N=R.randint(10**17,10**18); m=R.randint(max(1,N//10),N); cs.append((N,R.randrange(m),m))
    elif plan=="small_m": cs=[(10**6,0,1)] if SEED%2 else [(10**18,R.randrange(10**12),10**12)]
    elif plan=="one": cs=[(10**18,0,10**12)]
    elif plan=="budget":
        left=10**6
        while len(cs)<10**5:
            m=R.randint(1,10**12); k=R.randint(1,max(1,min(left,10))) ; left-=k
            if left<0: break
            cs.append((m*k+R.randrange(m),R.randrange(m),m))
    else:
        left=10**6
        while len(cs)<10**5 and left>0:
            m=R.choice([1,2,3,R.randint(1,10**9),R.randint(1,10**18)])
            k=R.randint(1,min(left,R.choice([1,5,10000]),10**18//m))
            N=min(10**18,m*k+R.randrange(m)); left-=N//m
            cs.append((N,R.randrange(m),m))
emit(len(cs),*cs)
