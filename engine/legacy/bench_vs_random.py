import sys,random,time
sys.path.insert(0, __import__('os').path.dirname(__file__)); from rules import *
random.seed(1); res=[0,0,0]; t=time.time()
for g in range(20):
    s=new(); eng=g%2
    while not over(s):
        m = search(s,4)[1] if s['p']==eng else random.choice(legal(s))
        s=play(s,m)
    k=s['k']; d=k[eng]-k[1-eng]; res[0 if d>0 else (1 if d==0 else 2)]+=1
print('depth4 hand-eval vs random W/D/L',res, 'secs',round(time.time()-t,1))
