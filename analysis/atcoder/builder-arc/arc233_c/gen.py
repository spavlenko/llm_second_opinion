from genlib import KIND, SEED, R, tree, emit
def case(n,shape=None): return [n]+tree(n,shape,sort_pair=True)
cs=[]
if KIND=="small": cs=[case(R.randint(2,8)) for _ in range(R.randint(1,5))]
elif KIND=="medium": cs=[case(R.randint(10,12)) for _ in range(R.randint(1,2))]
else:
    plan=(["many2","path","star","binary"] if KIND=="edge" else ["random","path","caterpillar","binary","mix","broom"])[SEED%(4 if KIND=="edge" else 6)]
    if plan=="many2": cs=[case(2) for _ in range(100000)]
    elif plan=="mix":
        left=300000
        while left>=2:
            n=min(left,R.choice([2,3,10,1000,50000])); left-=n; cs.append(case(n))
    else: cs=[case(300000,plan)]
lines=[len(cs)]
for c in cs: lines+=c
emit(*lines)
