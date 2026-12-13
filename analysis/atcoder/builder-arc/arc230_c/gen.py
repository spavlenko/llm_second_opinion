from genlib import KIND, SEED, R, emit
if KIND=="small": n=R.randint(2,8)
elif KIND=="medium": n=9
elif KIND=="edge": n=[2,200000,200000,200000][SEED%4]
else: n=200000
H=list(range(1,n+1)); mode=R.choice(["rand"]*6+["inc","dec","mount","valley"])
if KIND=="edge": mode=["rand","inc","dec","mount"][SEED%4]
if KIND=="max": mode=["rand","inc","dec","mount","valley","rand"][SEED%6]
if mode=="rand": R.shuffle(H)
elif mode=="dec": H.reverse()
elif mode=="mount": H=sorted(H[0::2])+sorted(H[1::2],reverse=True)
elif mode=="valley": H=sorted(H[0::2],reverse=True)+sorted(H[1::2])
def counts(H):
    n=len(H); L=[0]*n; st=[]
    for i in range(n):  # suffix maxima count of H[0..i]
        while st and st[-1]<H[i]: st.pop()
        st.append(H[i]); L[i]=len(st)
    Rr=[0]*n; st=[]
    for i in range(n-1,-1,-1):
        while st and st[-1]<H[i]: st.pop()
        st.append(H[i]); Rr[i]=len(st)
    return [L[x]+Rr[x+1] for x in range(n-1)]
C=counts(H)
if R.random()<0.25 and KIND!="max":
    i=R.randrange(n-1); C[i]=max(1,min(n,C[i]+R.choice([-1,1])))
emit(n,C)
