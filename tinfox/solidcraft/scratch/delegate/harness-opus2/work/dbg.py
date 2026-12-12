import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
for leg in ('FL','RL'):
    p,m,end=plug(leg); a0=polar(leg,end)[0]
    print(leg,m,'end',np.round(end,2),'a0',round(math.degrees(a0),1),'out',np.round(p.outward,3))
    for da in range(10,100,10):
        a=a0+math.radians(da); Q=point(leg,a,S_T); t=tangent(leg,a)
        A=np.array([p.outward,t]).T; mu,lam=np.linalg.lstsq(A,Q-end,rcond=None)[0][:2]
        turn=math.degrees(math.acos(np.clip(p.outward@t,-1,1)))
        print(da,round(mu,1),round(lam,1),round(turn,1),round(13.35*math.tan(math.radians(turn)/2),1))
