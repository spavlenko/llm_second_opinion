from genlib import KIND, SEED, R, emit
if KIND=="small": n=R.randint(2,9); hi=R.choice([2,3,8,20])
elif KIND=="medium": n=R.randint(13,15); hi=R.choice([3,10,500])
elif KIND=="edge": n,hi=[(2,1),(500,1),(500,500),(500,2)][SEED%4]
else: n,hi=500,[500,500,3,50,1,200][SEED%6]
w=[R.randint(1,hi) for _ in range(n)]
if KIND=="max" and SEED%6==5: w=[2**R.randint(0,8) for _ in range(n)]
if KIND=="edge" and SEED%4==2: w=[500]*n
emit(n,w)
