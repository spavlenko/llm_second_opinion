from genlib import KIND, SEED, R, emit
if KIND=="small": n=R.randint(2,9)
elif KIND=="medium": n=R.randint(13,15)
elif KIND=="edge": n=[2,200000,200000,200000][SEED%4]
else: n=200000
p=list(range(1,n+1)); mode=R.choice(["rand","rand","inc","dec","near"])
if KIND=="edge": mode=["dec","inc","dec","near"][SEED%4]
if KIND=="max": mode=["rand","dec","near","rand","inc","rand"][SEED%6]
if mode=="rand": R.shuffle(p)
elif mode=="dec": p.reverse()
elif mode=="near":
    for _ in range(max(1,n//50)):
        i=R.randrange(n); j=min(n-1,i+R.randint(1,5)); p[i],p[j]=p[j],p[i]
emit(n,p)
