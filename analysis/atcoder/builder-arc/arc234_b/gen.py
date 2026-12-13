from genlib import KIND, SEED, R, tree, emit
def graph(n,m,shape=None):
    es=set(tuple(sorted(e)) for e in tree(n,shape))
    while len(es)<m:
        u,v=R.sample(range(1,n+1),2); es.add((min(u,v),max(u,v)))
    es=list(es); R.shuffle(es); return es
if KIND=="small": n=R.randint(3,7); m=R.randint(n-1,min(n*(n-1)//2,n+3)); q=R.randint(1,10); shape=None
elif KIND in ("random","medium"): n=R.randint(50,3000); m=R.randint(n-1,min(n*(n-1)//2,2*n)); q=R.randint(100,3000); shape=None
elif KIND=="edge": n,m,q,shape=[(3,2,1,"path"),(200000,199999,200000,"path"),(200000,199999,200000,"star"),(3,3,5,None)][SEED%4]
else: n,m,q,shape=[(200000,200000,200000,None),(200000,199999,200000,"path"),(200000,199999,200000,"binary"),(1000,200000,200000,None),(200000,200000,200000,"caterpillar"),(5000,199999,200000,None)][SEED%6]
if KIND=="small" and R.random()<0.3: shape="path"; m=n-1
es=graph(n,m,shape)
emit((n,m,q),"".join(R.choice("01") for _ in range(n)),*es,*[R.randint(1,n) for _ in range(q)])
