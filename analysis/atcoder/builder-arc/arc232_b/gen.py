from genlib import KIND, SEED, R, emit
def case(n,vals):
    c=[]
    for _ in range(n):
        a=R.randint(1,vals); b=R.randint(1,vals)
        while b==a: b=R.randint(1,vals)
        c.append((a,b))
    return c
def chain(n):  # long paths of equal values to make long answers
    perm=list(range(1,2*n+1)); R.shuffle(perm); c=[]
    for i in range(n): c.append((perm[i],perm[i+1]))
    R.shuffle(c); return c
cs=[]
if KIND=="small": cs=[case(n,R.choice([2,3,4,2*n])) if R.random()<0.7 else chain(n) for n in [R.randint(2,7) for _ in range(R.randint(1,6))]]
elif KIND=="medium": cs=[case(n,R.choice([3,4,5,n])) if R.random()<0.7 else chain(n) for n in [R.randint(9,14) for _ in range(R.randint(1,3))]]
else:
    plan=(["many2","one","chain","dense"] if KIND=="edge" else ["one","chain","dense","many2","mix","few"])[SEED%(4 if KIND=="edge" else 6)]
    if plan=="many2": cs=[case(2,R.choice([2,3,4])) for _ in range(125000)]
    elif plan=="one": cs=[case(250000,500000)]
    elif plan=="chain": cs=[chain(250000)]
    elif plan=="dense": cs=[case(250000,R.choice([3,10,1000]))]
    elif plan=="few": cs=[case(250000,2)]
    else:
        left=250000
        while left>=2:
            n=min(left,R.choice([2,5,100,5000])); left-=n; cs.append(case(n,min(2*n,R.choice([3,2*n]))) if R.random()<0.6 else chain(n))
lines=[len(cs)]
for c in cs: lines+=[len(c),*c]
emit(*lines)
