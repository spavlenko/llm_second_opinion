from genlib import KIND, SEED, R, emit
cs=[]
if KIND=="small": cs=[[R.randint(1,R.choice([2,3,6,10**9])) for _ in range(R.randint(2,7))] for _ in range(R.randint(1,10))]
elif KIND in ("random","medium"): cs=[[R.randint(1,R.choice([2,5,10**9])) for _ in range(R.randint(2,2000))] for _ in range(R.randint(1,50))]
else:
    plan=(["many2","one","ones","parity"] if KIND=="edge" else ["one","many2","mix","parity","one","ones"])[SEED%(4 if KIND=="edge" else 6)]
    if plan=="many2": cs=[[R.randint(1,10**9),R.randint(1,10**9)] for _ in range(100000)]
    elif plan=="one": cs=[[R.randint(1,10**9) for _ in range(200000)]]
    elif plan=="ones": cs=[[R.choice([1,10**9]) for _ in range(200000)]]
    elif plan=="parity": cs=[[2*R.randint(1,5*10**8)-R.choice([0,1]) for _ in range(200000)]]
    else:
        left=200000
        while left>=2:
            n=min(left,R.choice([2,3,10,1000])); left-=n; cs.append([R.randint(1,R.choice([4,10**9])) for _ in range(n)])
lines=[len(cs)]
for A in cs: lines+=[len(A),A]
emit(*lines)
