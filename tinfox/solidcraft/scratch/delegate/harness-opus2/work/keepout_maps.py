"""Per-configuration occupancy of the FL leg about the FL roll axis (for a joint-space keep-out):
for each of the 701 configurations, the (alpha, s) cells the leg occupies in the gap band of a lane at radius R
(world/body frame) and the cells the thigh group occupies in the carrier frame. Saved as packed bits."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
import loop; loop.activate()
from loop import *
from verify import EYE
import trimesh
leg=sys.argv[1]
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
o,ax,u,v=roll_clock_axis(leg); sx,sy=LEGS[leg]
d=np.load(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.npz'); sb,ab=d['sb'],d['ab']
car={'FL':'Carrier','FR':'Carrier (2)','RL':'Carrier (3)','RR':'Carrier (4)'}[leg]; cid=w[car][0]
names=[n for n,(oid,V,F) in w.items() if oid!=0 and np.median(V[:,0])*sx>0 and np.median(V[:,1])*sy>0]
P0={}
for n in names:
    oid,V,F=w[n]; S,_=trimesh.sample.sample_surface(trimesh.Trimesh(V,F,process=False),3000); P0[n]=np.vstack([V[::max(1,len(V)//3000)],S])
RS=np.arange(56.,84.,4.); h=7.22/2; G=2.35
def cells(P):
    dd=P-o; S=dd@ax; Rr=np.hypot(dd@u,dd@v); A=np.degrees(np.arctan2(dd@v,dd@u))
    out=np.zeros((len(RS),len(ab)-1,len(sb)-1),bool)
    k0=(S>=sb[0])&(S<sb[-1])
    i=np.clip(np.digitize(A,ab)-1,0,len(ab)-2); j=np.clip(np.digitize(S,sb)-1,0,len(sb)-2)
    for m,R in enumerate(RS):
        k=k0&(Rr>R-h-G-2)&(Rr<R+h+G+2)
        out[m,i[k],j[k]]=True
    return out
labels=[];qs=[];W=[];C=[]
for lab,q in poses(kin,refs,True):
    D=kin.deltas(q); Tc=D.get(cid,EYE)
    Pw=[];Pc=[]
    for n in names:
        if w[n][0]==cid: continue          # the carrier itself is checked in its own frame (pose-independent)
        T=D.get(w[n][0],EYE); P=P0[n]@T[:3,:3].T+T[:3,3]; Pw.append(P)
        Pc.append((P-Tc[:3,3])@Tc[:3,:3])
    W.append(np.packbits(cells(np.vstack(Pw)))); C.append(np.packbits(cells(np.vstack(Pc))))
    labels.append(str(lab)); qs.append(q[leg])
np.savez_compressed(f'scratch/delegate/harness-opus2/work/keepout_{leg}.npz',W=np.array(W),C=np.array(C),labels=np.array(labels),q=np.array(qs),RS=RS,shape=np.array([len(RS),len(ab)-1,len(sb)-1]))
print('done',len(labels))
