import sys, numpy as np, trimesh
sys.path.insert(0,'scratch/harness'); import meshlib
s,B=meshlib.load('6219bab4d4534133-chord0.05')
names=[str(b['name'])+'@'+str(b.get('component','')) for b in B]
def occupied(p):
    out=[]
    for b,n in zip(B,names):
        m=b['mesh']
        if not (np.all(p>=m.bounds[0]-0.01) and np.all(p<=m.bounds[1]+0.01)): continue
        if m.contains([p])[0]: out.append(n)
    return out
pts=[(150,10,0),(150,10,-30),(170,10,30),(190,12,32),(190,12,-32),(170,12,-40),(147,42,-40),(160,30,-45),(180,15,-45),(120,42,-40),(104,30,0),(104,27,30),(104,100,-40)]
for p in pts: print(p, occupied(np.array(p,float)))
# list body names in front region
print(sorted(set(n.split('@')[0] for b,n in zip(B,names) if b['mesh'].bounds[1][0]>140 and b['mesh'].bounds[0][0]<200 and b['mesh'].bounds[0][1]<20)))
