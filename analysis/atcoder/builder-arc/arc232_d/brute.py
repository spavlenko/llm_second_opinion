# Sum over equality patterns (restricted growth strings) with weight K(K-1)...(K-c+1).
import sys
N,K=map(int,sys.stdin.read().split()); MOD=998244353
def f(S):
    t=0
    while len(set(S))>1:
        S=[S[0]]+[S[i] for i in range(1,len(S)) if S[i-1]==S[i]]; t+=1
    return t
tot=0
def rec(S,c):
    global tot
    if len(S)==N:
        w=1
        for i in range(c): w=w*(K-i)%MOD
        tot=(tot+w*f(S))%MOD; return
    for v in range(min(c+1,K)):
        rec(S+[v], c+(v==c))
rec([0],1)
print(tot)
