"""Generate the two transverse master sections in the body frame, millimetres."""
import json
import math
import os
import sys
import subprocess
from pathlib import Path

D=Path(__file__).resolve().parent
ROOT=D.parents[1]
SC=ROOT/'bin/sc'
TAG='belly'
XFRAME=145.45
XMOTOR=98.0
HALF=XMOTOR-0.8
HALF_COWL=XFRAME-13-0.8
DECK=49.25
FLOOR=-46.0
SHEET=3.175
SKIN=3.0
R1,R2,R3=9.0,4.5,0.8
KEEL=FLOOR-SHEET-16
AL='#9a9b98'
IVORY='#e9e2d0'
DARK='#1e211f'

def cmd(c,**p): return {'command':c,'params':p}
def dump(path,c): path.write_text(json.dumps({'commands':c},indent=1)+'\n')
def read(path): return json.loads(path.read_text())['commands']
def build(name,c,source=None):
    path=D/(name+'.json')
    dump(path,c)
    args=[str(SC),'run',str(path),'--save',str(D/(name+'.sc')),'--quiet']
    if source: args+=['--in',str(source)]
    with (D/(name+'.log')).open('w') as out:
        result=subprocess.run(args,cwd=ROOT,env={**os.environ,'RAYON_NUM_THREADS':'2','TINFOX_ASM_TAG':TAG},stdout=out,stderr=out,timeout=80)
    if result.returncode: raise RuntimeError(name+' '+(D/(name+'.log')).read_text()[-1800:])
def box(name,lo,hi,op,body):
    p=dict(name=name,corner=lo,length=hi[0]-lo[0],width=hi[1]-lo[1],height=hi[2]-lo[2],operation=op)
    p.update(body_name=body) if op=='new' else p.update(targets=[body])
    return cmd('solid.box',**p)
def paint(b,metal,color):
    return [cmd('material.assign',bodies=[b],material='Aluminum' if metal else 'PLA'),cmd('appearance.assign',bodies=[b],color=color)]
def circles(v):
    # Listed counterclockwise. Each disc is a design constraint; their common
    # exterior tangents make the flats without interpolating enclosure samples.
    if v==1:
        return [(-24,KEEL+R1,R1),(24,KEEL+R1,R1),(98.4,FLOOR,R2),
                (98.4,0,R1),(98.4,DECK-R2,R2),(-97+R1,DECK-R1,R1),
                (-97+R1,25,R1),(-80,-44,R2)]
    return [(-68,0,DECK),(98.4,FLOOR,R2),(68,0,43.5+1+SKIN),(98.4,DECK-R2,R2)]
def profile(name,cs,x,inset):
    """External tangent normal n satisfies n·(c2-c1)=r1-r2."""
    ns=[]
    for k,(a,b,r) in enumerate(cs):
        u,v,s=cs[(k+1)%len(cs)]
        d=math.hypot(u-a,v-b)
        angle=math.atan2(v-b,u-a)-math.acos((r-s)/d)
        ns.append((math.cos(angle),math.sin(angle)))
    def pt(k,n):
        a,b,r=cs[k]; return [round(a+(r-inset)*n[0],9),round(b+(r-inset)*n[1],9)]
    result=[cmd('sketch.create',plane='YZ',offset=x,name=name)]
    for k,(a,b,r) in enumerate(cs):
        result.append(cmd('sketch.arc.center_point',center=[a,b],start=pt(k,ns[k-1]),end=pt(k,ns[k]),clockwise=False))
        result.append(cmd('sketch.line',points=[pt(k,ns[k]),pt((k+1)%len(cs),ns[k])]))
    return result+[cmd('sketch.finish')]
def hull(v):
    b='Hull'; h=HALF if v==1 else HALF_COWL
    h+=R1-math.sqrt(R1**2-(R1-SKIN/2)**2)
    cs=circles(v)
    c=profile('MasterSection',cs,-h,0)
    c.append(cmd('solid.extrude',distance=2*h,operation='new',body_name=b,name='LongitudinalBody'))
    c.append(cmd('solid.fillet',body=b,faces=[[-h,0,0],[h,0,0]],radius=R1-0.001,name='ContinuousEndShoulders'))
    c+=profile('InsideSection',cs,-h-1,SKIN)
    c.append(cmd('solid.extrude',distance=2*h+2,targets=[b],operation='cut',name='AxiallyOpenInterior'))
    return c

def flank(v,sign):
    # Trim each half of the same crowned solid. The top is open for the deck.
    h=HALF if v==1 else HALF_COWL
    c=[]; b='Hull'
    if v==1:
        inner=24
    else:
        inner=80 if sign<0 else 90
    ymin,ymax=(inner,150) if sign>0 else (-150,-inner)
    c+=[box('PartingPlane',[-h-1,ymin,-100],[h+1,ymax,DECK+1],'intersect',b)]
    # Trim the top return flush to the deck rim, outside the receiver's fin.
    if sign>0: c.append(box('ReceiverAndDeck',[-150,-130,39],[150,96.6,60],'cut',b))
    elif v==1: c.append(box('DeckReturn',[-150,-84,36],[150,0,60],'cut',b))
    # 3 mm shell stock. End returns narrow to a curved lip. Trim the tip to
    # retain at least 1.5 mm radial stock at an open end.
    end=h
    c.append(box('SquareEndForTool',[-end,-150,-100],[end,150,70],'intersect',b))
    if v==2 and sign<0:
        # A 3 mm flat metal chord is bonded in the machined seat. Curved
        # service side and chord are two pieces. Each clears the old bracket.
        c.append(box('ChordSeat',[-HALF,-83,-70],[HALF,-79,70],'cut',b))
    return c+paint(b,sign<0 and v==2,AL if sign<0 and v==2 else IVORY)
def chord():
    # +Y facing chord, inset 3 mm into the arc. R ends take the arc radius
    # exactly, the flat sheet is fit with the skin in its machined seat.
    b='ShearWeb'; r=DECK
    c=[cmd('solid.cylinder',body_name=b,name='RollDatum',axis='X',base=[-HALF,-68,0],height=2*HALF,radius=r,operation='new'),
       box('BondedChord',[-HALF,-83,-60],[HALF,-80.0,60],'intersect',b)]
    return c+paint(b,True,AL)
def keel():
    b='Keel'; h=XFRAME
    c=[cmd('sketch.create',name='KeelStock',plane='YZ',offset=-h),
       cmd('sketch.rectangle.rounded',p0=[-24,KEEL],p1=[24,FLOOR],radius=R2),cmd('sketch.finish'),
       cmd('solid.extrude',distance=2*h,operation='new',body_name=b,name='KeelBlank'),
       box('LidDatum',[-h-1,-26,KEEL-1],[h+1,26,FLOOR-SHEET],'intersect',b),
       cmd('sketch.create',name='BondedFloorPocket',plane='XY',offset=KEEL+SHEET),
       cmd('sketch.rectangle.rounded',p0=[-h+SHEET,-24+SHEET],p1=[h-SHEET,24-SHEET],radius=R2),cmd('sketch.finish'),
       cmd('solid.extrude',distance=24,operation='cut',targets=[b],name='OpenMilledChannel')]
    for x in (-139,-118,118,139):
        for y in (-14,14):
            c.append(cmd('solid.cylinder',name=f'KeyAccess{len(c)}',base=[x,y,KEEL-1],height=6,axis='Z',diameter=8.5,operation='cut',targets=[b]))
    return c+paint(b,True,AL)
def deck(v):
    c=[]
    # Replace the straight edge with a R9 plan corner at each end. The outermost
    # deck tap is at Y=88; a 97 mm rim leaves a 9 mm side land.
    p=[cmd('sketch.create',plane='XY',offset=48,name='DeckPerimeter'),cmd('sketch.rectangle.rounded',p0=[-XFRAME,-97],p1=[XFRAME,97],radius=R1),cmd('sketch.finish'),cmd('solid.extrude',distance=7,operation='intersect',targets=['Deck'],name='TrimToCrownSeat')]
    return p
def frame():
    # Round the frame tip in plan on the same deck master. Only the two outer
    # corners of the 13 mm top arms are touched. The cradle/stop remains whole.
    c=[]
    for s in (-1,1):
        # cut away the rectangular waste outside the R9 plan tangent
        x=XFRAME-R1; y=s*(97-R1)
        c+= [cmd('sketch.create',plane='XY',offset=40,name='HousingReveal'+str(s)),
             cmd('sketch.line',points=[[x,s*97],[XFRAME+1,s*97],[XFRAME+1,y],[XFRAME,y]]),
             cmd('sketch.arc.center_point',center=[x,y],start=[XFRAME,y],end=[x,s*97],clockwise=s<0),
             cmd('sketch.finish'),cmd('solid.extrude',distance=13,operation='cut',targets=['EndFrame'],name='RoundTip'+str(s))]
    return c
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    def item(t):
        n,c,source=t
        build(n,c,source)
        print(n,flush=True)
    jobs=[('v1master',hull(1),None),('v2master',hull(2),None),
          ('keel',keel(),None),('end',frame(),ROOT/'build/end_frame.sc')]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(item,jobs))
