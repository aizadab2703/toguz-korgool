"""Minimal Toguz Korgool engine (standard rules as published; Kyrgyz variants to verify)."""
import random, math
N=9
def new():  # board[0..8] player0 holes, [9..17] player1; kazan; tuz[p]=index of opp hole owned by p or -1
    return {'b':[9]*18,'k':[0,0],'t':[-1,-1],'p':0}
def copy(s): return {'b':s['b'][:],'k':s['k'][:],'t':s['t'][:],'p':s['p']}
def legal(s):
    p=s['p']; o=p*9
    return [i for i in range(9) if s['b'][o+i]>0 and s['t'][1-p]!=o+i]
def play(s,m):
    s=copy(s); b=s['b']; p=s['p']; i=p*9+m; n=b[i]; b[i]=0
    if n==1: pos=(i+1)%18; b[pos]+=1
    else:
        pos=i
        for _ in range(n):
            b[pos]+=1; last=pos; pos=(pos+1)%18
        pos=last
    # tuz holes: stones landing there go to owner
    for q in (0,1):
        if s['t'][q]>=0 and b[s['t'][q]]>0: s['k'][q]+=b[s['t'][q]]; b[s['t'][q]]=0
    if pos//9!=p:  # landed on opponent side
        if b[pos]%2==0 and b[pos]>0: s['k'][p]+=b[pos]; b[pos]=0
        elif b[pos]==3 and s['t'][p]<0 and pos%9!=8 and not (s['t'][1-p]>=0 and s['t'][1-p]%9==pos%9):
            s['t'][p]=pos; s['k'][p]+=3; b[pos]=0
    s['p']=1-p
    if not legal(s):  # side to move cannot move: opponent takes remaining stones
        q=s['p']; s['k'][1-q]+=sum(b); b[:]=[0]*18
    return s
def over(s): return s['k'][0]>81 or s['k'][1]>81 or sum(s['b'])==0
def hand_eval(s):  # baseline: kazan margin + tuz bonus, from side-to-move view
    p=s['p']; v=s['k'][p]-s['k'][1-p]+ 6*((s['t'][p]>=0)-(s['t'][1-p]>=0))
    return v
def search(s,d,a=-1e9,bb=1e9,ev=hand_eval):
    if over(s):
        p=s['p']; return 1000*(s['k'][p]-s['k'][1-p]),None
    if d==0: return ev(s),None
    best=-1e9; bm=None
    for m in legal(s):
        v=-search(play(s,m),d-1,-bb,-a,ev)[0]
        if v>best: best,bm=v,m
        a=max(a,v)
        if a>=bb: break
    return best,bm
