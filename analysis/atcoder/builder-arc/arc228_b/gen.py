from genlib import KIND, SEED, R, emit
if KIND=="small": n=R.randint(1,7); amax=R.choice([1,3,10])
elif KIND=="medium": n=R.randint(8,9); amax=R.choice([2,10,10**6])
elif KIND=="edge": n=[1,200000,200000,200000][SEED%4]; amax=[1,1,10**6,10**6][SEED%4]
else: n=200000; amax=[10**6,1,10**6,3,10**6,10**6][SEED%6]
modes=["rand","inc","dec","zig","blocks"]
mode=R.choice(modes)
if KIND=="edge": mode=["rand","inc","dec","zig"][SEED%4]
if KIND=="max": mode=["rand","inc","dec","zig","blocks","blocks"][SEED%6]
p=list(range(1,n+1))
if mode=="rand": R.shuffle(p)
elif mode=="dec": p.reverse()
elif mode=="zig":
    lo,hi,p=1,n,[]
    while lo<=hi:
        p.append(hi); hi-=1
        if lo<=hi: p.append(lo); lo+=1
elif mode=="blocks":
    b=R.choice([2,3,10,500]); p=[]
    for s in range(1,n+1,b):
        blk=list(range(s,min(n,s+b-1)+1))
        if R.random()<0.5: R.shuffle(blk)
        else: blk.reverse()
        p+=blk
    if R.random()<0.5: p.reverse()
emit(n,p,[R.randint(1,amax) for _ in range(n)])
