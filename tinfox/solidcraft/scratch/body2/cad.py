import math,json,subprocess,os,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
ROOT=D.parents[1]; B=ROOT/'scratch/belly'; L=ROOT/'scratch/layout2'; SC=ROOT/'bin/sc'
ENV={**os.environ,'TINFOX_ASM_TAG':'body2','SOLIDCRAFT_GPU':'software','RAYON_NUM_THREADS':'2','MESA_SHADER_CACHE_DISABLE':'true'}
W=117.25; NW=52.; SHEET=2.; FLOOR=-63.; DECK=52.425; SPLIT=63.; DX=26.; M=124.; FRAME=171.45
A=-FRAME; BEND=98.; NECK=206.; TIP=290.; WALL=2.0
def C(command,**params):return dict(command=command,params=params)
def read(p):return json.loads(p.read_text())['commands']
def save(name,arr):p=D/(name+'.json');p.write_text(json.dumps({'commands':arr},indent=1));return p
def cli(n,args,timeout=95):
    with (D/(n+'.log')).open('w') as f:
        q=subprocess.run([str(SC),*map(str,args)],cwd=ROOT,env=ENV,stdout=f,stderr=f,timeout=timeout)
    if q.returncode:raise RuntimeError(n+' '+(D/(n+'.log')).read_text()[-1250:])
def build(n,c,source=None):
    args=['run',save(n,c),'--save',D/(n+'.sc'),'--quiet','--json-out',D/(n+'_measure.json')]
    if source:args+=['--in',source]
    cli(n,args)
def par_source(n):
    j=json.loads((ROOT/'params.json').read_text())
    return [C('parameters.add',name=k,expression=v) for k,v in j.items() if not k.startswith('_')]+read(ROOT/f'parts/{n}.json')
def shape(n,b,op,**p):
    p.update(body_name=b) if op=='new' else p.update(targets=[b])
    return C(n,operation=op,**p)
def box(b,n,lo,hi,op='new'):
    return shape('solid.box',b,op,name=n,corner=lo,length=hi[0]-lo[0],width=hi[1]-lo[1],height=hi[2]-lo[2])
def cylinder(b,n,p,d,h,axis='Z',op='cut'):
    return shape('solid.cylinder',b,op,name=n,base=p,diameter=d,height=h,axis=axis)
def color(b,metal=False,code=None):
    return [C('material.assign',bodies=[b],material='Aluminum' if metal else 'PLA'),C('appearance.assign',bodies=[b],color=code or ('#9a9b98' if metal else '#e9e2d0'))]
def mtx(x=0,y=0,z=0,angle=0):
    s,c=math.sin(math.radians(angle)),math.cos(math.radians(angle));return [c,-s,0,x,s,c,0,y,0,0,1,z]
def insert(p,n,tf=None):return C('component.insert_design',path=str(p),name=n,**({'matrix':tf} if tf else {}))
def sk(n,plane,offset):return C('sketch.create',name=n,plane=plane,offset=offset)
def end():return C('sketch.finish')
def ext(n,b,dist,op='new',**kw):return shape('solid.extrude',b,op,name=n,distance=dist,**kw)
def rr(b,n,x0,y0,x1,y1,z,dist,r,op='new'):
    return [sk(n+'Sketch','XY',z),C('sketch.rectangle.rounded',p0=[x0,y0],p1=[x1,y1],radius=r),end(),ext(n,b,dist,op)]
def nt(a,b):
    x,y,r=a; u,v,s=b; t=math.atan2(v-y,u-x)-math.acos((r-s)/math.hypot(u-x,v-y));return (math.cos(t),math.sin(t))
def pt(c,n,t=0): return [round(c[0]+(c[2]-t)*n[0],8),round(c[1]+(c[2]-t)*n[1],8)]
def section(w,t):
    # Support radii of the housing, full-height case and crown. The two
    # internal tangencies to the R820 roof close the two shoulder arcs.
    r=49.25 if w==W else 22; shoulder=20; cr=820; cz=113-cr
    sy=w-shoulder; sz=cz+math.sqrt((cr-shoulder)**2-sy**2)
    k=(w-r)/68
    discs=[(-(w-r),0,r),(-48.92*k,-61,4.5),(98.4*w/W,-61,4.5),(w-r,0,r),(sy,sz,shoulder),(-sy,sz,shoulder)]
    ns=[nt(discs[i],discs[(i+1)%6]) if i!=4 else (sy/(cr-shoulder),(sz-cz)/(cr-shoulder)) for i in range(6)]
    c=[]
    for i,d in enumerate(discs):
        p=ns[i-1] if i!=5 else (-ns[4][0],ns[4][1])
        c.append(C('sketch.arc.center_point',center=list(d[:2]),start=pt(d,p,t),end=pt(d,ns[i],t),clockwise=False))
        if i==4:
            c.append(C('sketch.arc.three_point',start=pt(d,ns[i],t),through=[0,113-t],end=pt(discs[5],(-ns[4][0],ns[4][1]),t)))
        else:c.append(C('sketch.line',points=[pt(d,ns[i],t),pt(discs[(i+1)%6],ns[i],t)]))
    return c
def hull(n,t):
    # Two tangent circular arcs in plan turn the flank into the narrower neck.
    # The four exact transverse sections and the guides determine the full skin.
    c=[]
    for i,(x,w) in enumerate([(BEND,W),(NECK,NW)]):c+=[sk(n+'Sec'+str(i),'YZ',x),*section(w,t),end()]
    for side,s in [('P',1),('N',-1)]:
        p=(BEND,s*(W-t));q=(NECK,s*(NW-t));mid=[(p[0]+q[0])/2,(p[1]+q[1])/2]
        rad=((q[0]-p[0])**2+(q[1]-p[1])**2)/(4*abs(q[1]-p[1]))
        c += [sk(n+'Guide'+side,'XY',0),C('sketch.arc.center_point',center=[p[0],p[1]-s*rad],start=list(p),end=mid,clockwise=s==1),
              C('sketch.arc.center_point',center=[q[0],q[1]+s*rad],start=mid,end=list(q),clockwise=s==-1),end()]
    c.append(C('solid.loft',name=n+'NeckTaper',body_name=n,operation='new',sections=[{'sketch':n+'Sec0'},{'sketch':n+'Sec1'}],rails=[{'sketch':n+'Guide'+s,'curves':['a1','a2']} for s in ['P','N']],rail_fit='stretch'))
    for i,(w,x,dist) in enumerate([(W,BEND,A+t-BEND),(NW,NECK,TIP-t-NECK)]):
        c += [sk(n+'Run'+str(i),'YZ',x),*section(w,t),end(),ext(n+'Sweep'+str(i),n,dist,'join')]
    return c
if __name__=='__main__':
    with ThreadPoolExecutor(2) as ex:list(ex.map(lambda q:build(q[0],hull(*q)),[('Exterior',0),('Interior',WALL)]))
