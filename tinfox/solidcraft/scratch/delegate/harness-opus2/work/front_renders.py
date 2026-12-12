"""Explainer renders for the front roll crossing options (scratch). Shared leg solids at the pose, candidate
harness (FL pitch fold, RL rear roll fold) and the candidate front roll-fold lanes as arcs.
opt1: least-blocked above-axis placement (R 56, s 146/178, alpha 16..104) - thigh highlighted.
opt2: below-axis placement limited by the floor (R 68, s 178/206, alpha -180..-108) + the missing 10 deg in red."""
import sys, os, math, pathlib, json
sys.path.insert(0,'scratch/delegate/harness-opus2/work')
os.environ['OPUS2_REAR']='1'
import loop; loop.activate()
from loop import *
sys.path.insert(0,'build/chassis_d_service_route')
import render_access_route as draw
from verify import frame_id
from envelope import transform
from port_layout import cmd
OUT=pathlib.Path('scratch/delegate/harness-opus2/work/render'); draw.work=OUT
draw.env.update(TMPDIR=str(OUT),XDG_CACHE_HOME=str(OUT),TINFOX_ASM_TAG='opus2_render')
kin=draw.kin; refs=installed_segments()[1]
standing={l:(0.,30.,-60.) for l in LEGS}; tuck=dict(poses(kin,refs,False))['Tuck62']
red='#c8322b'; green='#2e9a46'; gray='#9aa6a5'
class S:  # minimal segment for draw.cable
    def __init__(s,name,d=7.22): s.name=name; s.envelope_diameter=d
def arc_pts(leg,s,a0,a1,R,T=np.eye(4),n=40):
    o,ax,u,v=roll_clock_axis(leg); t=np.radians(np.linspace(a0,a1,n))
    P=o+s*ax+R*(np.cos(t)[:,None]*u+np.sin(t)[:,None]*v); return P@T[:3,:3].T+T[:3,3]
def scene(q,opt):
    D=kin.deltas(q); ops=[]
    for leg in ('FL','RL'): ops+=draw.parts(leg,q)
    ops.append(cmd('appearance.assign',bodies=['ThighInner','ThighOuter','ThighForkPlate'],color=red if opt==1 else '#bbc7c6',opacity=.75 if opt==1 else .55))
    for leg in ('FL','RL'):
        for s in route.flex(kin,q,D):
            if s.leg==leg and not (leg=='FL' and s.frame=='roll'):
                draw.cable(ops,s,station_samples(s.sections),draw.teal if s.frame=='roll' else draw.blue)
        for s in route.static(kin):
            if s.leg==leg and (s.start in ('RollMoving','PitchMoving','HipFanout') or (leg=='RL' and s.end=='RollFixed')):
                draw.cable(ops,s,transform(station_samples(s.sections),D.get(frame_id(kin,leg,s.frame),np.eye(4))),draw.amber)
    Tc=D[frame_id(kin,'FL','carrier')]
    if opt==1: R,sF,sM,a0,a1,extra=56.,146.,178.,16.,104.,None
    else: R,sF,sM,a0,a1,extra=68.,178.,206.,-180.,-108.,(-108.,-98.)
    draw.cable(ops,S('CandFixedLane'),arc_pts('FL',sF,a0,a1,R),green)
    draw.cable(ops,S('CandMovingLane'),arc_pts('FL',sM,a0,a1,R,Tc),green)
    for k,a in enumerate((a0,(a0+a1)/2,a1)):
        P=np.vstack([arc_pts('FL',sF,a,a,R,n=2)[0],arc_pts('FL',sM,a,a,R,n=2)[0]])
        draw.cable(ops,S('CandRun%d'%k,3.),np.vstack([P[0],(P[0]+P[1])/2,P[1]]),green)
    if extra:
        draw.cable(ops,S('MissingArc'),arc_pts('FL',sF,extra[0],extra[1],R),red)
        draw.boxsolid(ops,'Floor',[120,0,0],[300,140,.6],np.eye(3),np.array([0,0,-69.06-.6]),'#d9a441',.45)
    return ops
VIEWS={'34':([120,70,10],620,-0.80,.30),'front':([200,68,0],470,-1.5708,.04)}
out={}
import sys as _s
ONLY=_s.argv[1:] 
for opt in (1,2):
    for pose,q in (('standing',standing),('tuck',tuck)):
        ops=scene(q,opt)
        for v,(t,dist,yaw,pitch) in VIEWS.items():
            if ONLY and f'{opt}_{v}_{pose}' not in ONLY: continue
            p=draw.snap(f'front_roll_opt{opt}_{v}_{pose}',ops,t,dist,yaw,pitch); out[(opt,v,pose)]=str(p); print(p,flush=True)
json.dump({'%d_%s_%s'%k:v for k,v in out.items()},open(OUT/'index.json','w'))
