from genlib import KIND, SEED, R, emit
if KIND=="small": N,K=R.randint(2,7),R.choice([2,3,4,R.randint(2,998244352)])
elif KIND=="medium": N,K=R.randint(9,11),R.choice([2,3,10**8+7,998244352,R.randint(2,998244352)])
elif KIND=="edge": N,K=[(2,2),(100,2),(100,998244352),(2,998244352)][SEED%4]
else: N,K=[(100,998244352),(100,3),(99,10**8+7),(100,998244351),(100,R.randint(2,998244352)),(97,2)][SEED%6]
emit((N,K))
