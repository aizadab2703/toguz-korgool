import sys, random, csv
sys.path.insert(0, __import__('os').path.dirname(__file__)); from rules import *
random.seed(7); rows=[]
for g in range(3):
    s=new(); ply=0
    while not over(s) and ply<60:
        if ply in (10,24,40) : 
            assert sum(s['b'])+sum(s['k'])==162; v,m=search(s,5); h=hand_eval(s)
            rows.append([g,ply,'P'+str(s['p']+1),' '.join(map(str,s['b'][:9])),' '.join(map(str,s['b'][9:])),s['k'][0],s['k'][1],s['t'][0],s['t'][1],h,round(v,1),m+1])
        ms=legal(s); assert sum(s['b'])+sum(s['k'])==162; s=play(s, random.choice(ms) if random.random()<0.3 else search(s,2)[1]); ply+=1
w=csv.writer(sys.stdout); w.writerow(['game','ply','to_move','P1 holes 1-9','P2 holes 1-9','kazan P1','kazan P2','tuz P1','tuz P2','hand_eval','search_d5_value','best_move'])
for r in rows: w.writerow(r)
