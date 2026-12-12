"""Studio scenes of the inboard front roll fold (scratch geometry only). Base: the current N2b assembly recipe
(scratch/sensor_bay/n2b/body_group.json + tinfox.json leg inserts). Legs posed with the checker kinematics;
widening d moves each front leg group and roll stack +-d in Y and uses the end frame rebuilt at roll_y 68 + d
(housing ears are only shifted in the render, so their inner tips show a 2d gap). Fold pipes in orange."""
import sys, json, math, os, subprocess
sys.path.insert(0,'scratch/delegate/harness-opus2/work'); sys.path.insert(0,'scratch/delegate/front-inboard')
from loop import *
activate()
from foldgeo import arcs
import numpy as np
W=os.path.abspath('scratch/delegate/front-inboard'); SC='bin/sc'
ENV={**os.environ,'SOLIDCRAFT_GPU':'software','RAYON_NUM_THREADS':'2','MESA_SHADER_CACHE_DISABLE':'true','TMPDIR':W,'XDG_CACHE_HOME':W}
def run(*a,timeout=600):
    p=subprocess.run([SC,*map(str,a)],env=ENV,capture_output=True,text=True,timeout=timeout)
    if p.returncode: raise RuntimeError(p.stderr[-2000:]+p.stdout[-1000:])
    return p.stdout
def cmd(c,**p): return dict(command=c,params=p)
kin,refs,raw=installed_segments()
POSES={lab:q for lab,q in poses(kin,refs,True) if lab in ('Stand0','Tuck62')}
occ={n.split(':')[0]:o for o,n in kin.occ.items()}
def endframe(dw):
    if dw==0: return None
    out=f'{W}/EndFrame_{68+dw}.sc'
    if not os.path.exists(out): run('run','build/chassis_d_end_frame.sc','--param',f'roll_y={68+dw} mm','--save',out,'--quiet')
    return out
def pipe(name,arcl,color,D=7.22):
    c=[cmd('sketch.create3d',name='Path'+name)]
    for (s,cn,e,hw,r,a) in arcl: c.append(cmd('sketch.arc3d',start=list(map(float,s)),through=list(map(float,hw)),end=list(map(float,e))))
    c+= [cmd('sketch.finish'),cmd('solid.pipe',path_sketch='Path'+name,path=[f'w{i+1}' for i in range(len(arcl))],diameter=D,body_name=name),
         cmd('appearance.assign',bodies=[name],color=color)]
    return c
def scene(tag,dw,P,pose,marks=()):
    q=POSES[pose]; Dl=kin.deltas(q)
    body=json.load(open('scratch/sensor_bay/n2b/body_group.json'))['commands']
    ef=endframe(dw)
    for c in body:
        if c['params'].get('name')=='EndFrameFront' and ef: c['params']['path']=ef
    legs=[c for c in json.load(open('scratch/sensor_bay/n2b/tinfox.json'))['commands'] if c['command']=='component.insert_design' and c['params']['name']!='Body']
    for c in legs:
        n=c['params']['name']; M=np.vstack([np.array(c['params']['matrix'],float).reshape(3,4),[0,0,0,1]])
        T=Dl.get(occ[n],np.eye(4))@M
        if n[:2] in ('FL','FR'): T[1,3]+=dw*(1 if n[:2]=='FL' else -1)
        c['params']['matrix']=T[:3].ravel().tolist()
    cmds=body+legs
    if P:
        for leg,sd in (('FL',1),('FR',-1)):
            Tc=Dl.get(occ[leg+'_carrier'],np.eye(4)); u=np.array([0,sd,0.]); r=Tc[:3,:3]@u; phi=math.degrees(math.atan2(r[2],r@u))
            cmds+=pipe('Fold'+leg,arcs(P,phi,dw,sd),'#d4148c')
    for i,(p,rad) in enumerate(marks):
        cmds+=[cmd('solid.sphere',radius=rad,center=list(map(float,p)),body_name=f'Mark{i}',operation='new'),cmd('appearance.assign',bodies=[f'Mark{i}'],color='#e0002a')]
    path=f'{W}/scene_{tag}.json'; json.dump(dict(commands=cmds),open(path,'w'))
    return path
CAMS={'q3':dict(target=[190,0,25],distance=640,yaw=-0.75,pitch=0.42,fov=.45),
      'front':dict(target=[190,0,25],distance=700,yaw=-1.5708,pitch=0.22,fov=.42)}
GHOST=['RoundedShell','NoseLid','SensorBracket','Camera','Fascia','LensLeft','LensRight','ColorLens','Projector']
def shot(path,cam,out,w=1100,h=800):
    run('snapshot',path,'--out',out,'--width',w,'--height',h,'--no-grid','--no-axes','--quality','normal','--camera',json.dumps(CAMS[cam]),*sum([['--body',f'{b}:opacity=0.25'] for b in GHOST],[]))
if __name__=='__main__':
    spec=json.loads(sys.argv[1])
    path=scene(spec['tag'],spec['d'],spec.get('P'),spec['pose'],[tuple(m) for m in spec.get('marks',[])])
    shot(path,spec['cam'],spec['out'])
    print('ok',spec['out'])
