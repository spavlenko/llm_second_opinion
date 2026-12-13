from genlib import KIND, SEED, R, emit
def feasible(n,k,hi):
    xs=[R.randint(1,hi) for _ in range(k)]; return [sum(x>>i for x in xs) for i in range(n)]
def case(n,hi,k):
    r=R.random()
    if r<0.6: A=feasible(n,k,hi)
    elif r<0.85:
        A=feasible(n,k,hi); i=R.randrange(n); A[i]=max(0,A[i]+R.choice([-1,1]))
    else: A=[R.randint(0,hi) for _ in range(n)]
    return [min(a,10**9) for a in A]
cs=[]
if KIND=="small": cs=[case(R.randint(1,5),R.choice([3,8,16]),R.randint(1,3)) for _ in range(R.randint(1,10))]
elif KIND in ("random","medium"): cs=[case(R.randint(1,30),R.choice([100,10**4,10**8]),R.randint(1,60)) for _ in range(R.randint(10,500))]
else:
    plan=(["zeros","big","n1","maxed"] if KIND=="edge" else ["big","big","n1","maxed","mixed","mixed"])[SEED%(4 if KIND=="edge" else 6)]
    for _ in range(10000):
        if plan=="zeros": cs.append([0]*30 if R.random()<0.5 else [0]*29+[1])
        elif plan=="big": cs.append(case(30,10**9//40,R.randint(1,40)))
        elif plan=="n1": cs.append([R.randint(0,10**9)])
        elif plan=="maxed": cs.append([10**9]+[R.randint(0,10**9) for _ in range(29)] if R.random()<0.3 else feasible(30,1,10**9))
        else: cs.append(case(R.randint(1,30),R.choice([10,10**9//60]),R.randint(1,60)))
lines=[len(cs)]
for A in cs: lines+=[len(A),A]
emit(*lines)
