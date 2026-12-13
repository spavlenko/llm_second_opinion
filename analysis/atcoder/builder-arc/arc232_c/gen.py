from genlib import KIND, SEED, R, emit
def case(n,V,feasible):
    A=[R.randint(-V,V) for _ in range(n)]
    if feasible:  # apply a random op sequence
        B=A[:]; 
        for _ in range(R.randint(0,2*n+3)):
            if R.random()<0.5: B=[x+1 for x in B]
            else: i=R.randrange(n); B[i]=-B[i]
        R.shuffle(B)
        B=[max(-10**9,min(10**9,x)) for x in B]
    else: B=[R.randint(-V,V) for _ in range(n)]
    return A,B
cs=[]
if KIND=="small": cs=[case(R.randint(1,4),R.choice([1,2,4]),R.random()<0.7) for _ in range(R.randint(1,8))]
elif KIND=="medium": cs=[case(R.randint(5,6),R.choice([3,6]),R.random()<0.7) for _ in range(R.randint(1,3))]
else:
    plan=(["one100","many1","manysmall","big"] if KIND=="edge" else ["one100","n10","mix","one100big","n5","one100"])[SEED%(4 if KIND=="edge" else 6)]
    if plan=="one100": cs=[case(100,R.choice([3,50,10**9]),True)]
    elif plan=="one100big":
        A=[R.choice([-10**9,10**9,0,1,-1]) for _ in range(100)]; B=[R.choice([-10**9,10**9,0,1,-1]) for _ in range(100)]; cs=[(A,B)]
    elif plan=="many1": cs=[case(1,10**9,R.random()<0.5) for _ in range(10000)]
    elif plan=="manysmall": cs=[case(4,R.choice([2,10**9]),R.random()<0.7) for _ in range(10000)]
    elif plan=="big": cs=[case(100,10**9,False)]
    elif plan=="n10": cs=[case(10,R.choice([5,10**9]),R.random()<0.7) for _ in range(1000)]
    elif plan=="n5": cs=[case(5,R.choice([5,10**9]),R.random()<0.7) for _ in range(8000)]
    else:
        left=10**6
        while True:
            n=R.choice([1,7,30,60])
            if n**3>left or len(cs)>=10**4: break
            left-=n**3; cs.append(case(n,R.choice([4,10**9]),R.random()<0.7))
lines=[len(cs)]
for A,B in cs: lines+=[len(A),A,B]
emit(*lines)
