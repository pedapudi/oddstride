import sys
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments
import inspect
kin,refs,raw=installed_segments()
print('pitch src',inspect.getsourcefile(pitch.__wrapped__)); print(inspect.getsource(pitch.__wrapped__)[:1500])
print('port src',inspect.getsourcefile(getattr(port,"__wrapped__",port)))
for leg in ('FL','RL'):
    print(leg,'pitch0',[np.round(x,3) for x in pitch(leg)[0]])
    for w in ('lower','upper'):
        try:
            p,m=stock_port(leg+'Knee',w); print(' knee',w,m,np.round(p.mouth,2),np.round(p.outward,3),np.round(p.tangent,3),np.round(p.axial,3))
        except Exception as e: print('err',e)
    p,m=port(leg+'Knee'); print(' port()',m,np.round(p.mouth,2),np.round(p.outward,3))
    print(' outer',[np.round(x,2) for x in outer(leg)])
q={leg:(0.,30.,-60.) for leg in LEGS}
D=kin.deltas(q)
print({k:np.round(v,3).tolist() for k,v in list(D.items())[:3]})
print('J',kin.J['FL_hip'],kin.J['FL_roll'],kin.fixed)
print(PITCH_LIMITS, LEGS)
