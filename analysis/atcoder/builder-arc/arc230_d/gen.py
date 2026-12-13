from genlib import KIND, SEED, R, emit
if KIND=="small": H,W,M=R.randint(1,4),R.randint(1,3),R.randint(1,4)
elif KIND=="medium": H,W,M=R.choice([(R.randint(5,12),R.randint(1,3),R.randint(3,6)),(R.randint(5,30),R.randint(1,2),R.randint(5,15)),(R.randint(3,6),4,R.randint(2,4))])
elif KIND=="edge": H,W,M=[(1,1,1),(200,200,1),(1,200,10**8),(200,1,10**8)][SEED%4]
else: H,W,M=[(200,200,10**8),(200,200,998244352//10+7),(200,199,99999989),(137,200,2),(200,200,3),(200,73,10**8)][SEED%6]
emit((H,W,min(M,10**8)))
