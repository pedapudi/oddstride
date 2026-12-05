import json,sys,numpy as np
d=sys.argv[1]
z=np.load(d+'meshes.npz'); s=json.load(open(d+'scene.json'))
i=[k for k,b in enumerate(s['bodies']) if b['name']=='Enclosure'][0]
V=z[f'v{i}'].astype(float); F=z[f'f{i}']
T=V[F]  # (n,3,3)
def cast(o,dv):
    o=np.array(o,float); dv=np.array(dv,float)
    e1=T[:,1]-T[:,0]; e2=T[:,2]-T[:,0]
    p=np.cross(dv,e2); det=(e1*p).sum(1)
    ok=np.abs(det)>1e-12
    inv=np.where(ok,1/np.where(ok,det,1),0)
    t=o-T[:,0]; u=(t*p).sum(1)*inv
    q=np.cross(t,e1); v=(q*dv).sum(1)*inv
    tt=(e2*q).sum(1)*inv
    m=ok&(u>=0)&(v>=0)&(u+v<=1)&(tt>0)
    return np.sort(tt[m])
for pt in json.loads(sys.argv[2]):
    x,y=pt
    h=cast([x,y,60.0],[0,0,1])+60.0
    print('x',x,'y',y,'z hits',[round(v,2) for v in h])
# horizontal: inner wall X at several Z, y=-22.5, from X=0 toward +X (front) and -X (rear)
for zz in (100,120,130,140,146):
    hf=cast([0,-22.5,zz],[1,0,0]); hr=cast([0,-22.5,zz],[-1,0,0])
    print('z',zz,'front inner/outer X',[round(v,2) for v in hf],'rear',[round(-v,2) for v in hr])
print('profile z, front inner X, rear inner X (y=-22.5)')
prof=[]
for zz in range(116,141,1):
    hf=cast([0,-22.5,zz],[1,0,0]); hr=cast([0,-22.5,zz],[-1,0,0])
    prof.append((zz,float(hf[0]),-float(hr[0])))
for p in prof: print(p[0],round(p[1],2),round(p[2],2))
# required: new_inner(Zc)=old_inner(Zc-dH) (+shift): front ends X: need >= 110.2+1.5 with EXF shift -1.5 -> old >= 113.2 ; rear <= -143.2-1.5
Zc=146.1+1.0
import bisect
def solve(col,cond):
    for zz,f,r in prof:
        v=f if col=='f' else r
        if cond(v): return zz
fz=solve('f',lambda v: v<113.2)   # first z where front inner drops below 113.2 -> old Z that must be >= Zc-dH
rz=solve('r',lambda v: v>-144.7)
print('front old z limit',fz,'dH',Zc-(fz-1),'| rear old z limit',rz,'dH',Zc-(rz-1))
