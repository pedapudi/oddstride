"""For one placement, list what each blocked member hits: obstacle, alpha, s, radial overlap (mm)."""
import numpy as np, math, sys
sys.path.insert(0,'scratch/delegate/front-inboard')
from fold2 import *
dw,R,e,sF,g,B0=int(sys.argv[1]),*map(float,sys.argv[2:7]); g=int(g)
m,body=grids(dw); ab,sb,rb=m['ab'],m['sb'],m['rb']
jF=int(np.searchsorted(sb,sF)-1); jM=jF+int(math.ceil(e))
mb=members(R,e,B0,g); Rb=math.hypot(R,e)
print('members',{k:(round(a,1),round(b,1)) for k,(a,b) in mb.items()},'sF',sb[jF]+1,'sM',sb[jM]+1)
G={'car':rs['occ_car'],'legC':rs['occ_legC'],'legsFL':m['legs'],'legsFR':m['legsR']}
for n in m['names']: G[n]=m['b_'+n]
def report(member,alist,js,names,rlo,rhi,dil):
    c=cells(*alist)
    for n in names:
        O=G[n][c][:,max(0,js[0]-dil):js[-1]+dil+1]
        k=(rb[1:]>rlo)&(rb[:-1]<rhi); O=O[:,:,k]
        if O.any():
            I=np.argwhere(O); a=ab[np.array(c)[I[:,0]]]+2; r=rb[np.flatnonzero(k)[I[:,2]]]+1
            print(f'  {member} x {n}: alpha {a.min():.0f}..{a.max():.0f}, s {sb[max(0,js[0]-dil)+I[:,1].min()]:.0f}..{sb[max(0,js[0]-dil)+I[:,1].max()]:.0f}, r {r.min():.0f}..{r.max():.0f}  ({len(I)} cells)')
gp=h+CL+A; d3=3
body_names=list(m['names'])
report('F',mb['F'],[jF],body_names,R-h+.5,R+h+A,2); report('F',mb['F'],[jF],['legsFL','legsFR'],R-gp,R+gp,d3)
report('MC',mb['MC'],[jM],['car'],R-h+.5,R+h+A,2); report('MC',mb['MC'],[jM],['legC'],R-gp,R+gp,d3)
report('MW',mb['MW'],[jM],body_names+['legsFR'],R-gp,R+gp,d3)
report('BW',mb['B'],list(range(jF,jM+1)),body_names+['legsFR'],R-gp,Rb+gp,d3)
report('BC',mb['B'],list(range(jF,jM+1)),['car','legC'],R-gp,Rb+gp,d3)
ac=lambda a:(68+dw)+R*math.cos(math.radians(a))-h
print('  centre: fixed lane min y-D/2 %.1f; moving sweep min %.1f'%(min(ac(a) for a in np.arange(*sorted(mb['F']))),min(ac(a) for a in np.arange(*sorted(mb['MW'])))))
