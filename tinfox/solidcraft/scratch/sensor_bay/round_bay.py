from concurrent.futures import ThreadPoolExecutor
import json
from math import hypot, sqrt
import sys

import cadquery as cq
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
from OCP.Geom import Geom_BSplineSurface
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal, TColStd_Array2OfReal
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.gp import gp_Pnt
from PIL import Image, ImageDraw, ImageFont, ImageOps

from extended import E_WALL, LAYOUT, insert, rounded, step
from geometry import V, box, cylinder, smooth
from studio import HERE, RENDERS, build, capture, h2, read, run

DEST = HERE/'round'
LAY = LAYOUT['e']
BACK, BASE = -6.05, 49.70
WALL, CROWN, SHOULDER = 1.8, 3600., 9.
PACK_CROWN_APEX = 112.
FACE_R, BACK_R = 18., 9.
GAP = .6
DECK, DECK_X, DECK_Y = 47.225, 72., 70.

# The +62-degree E witness is on the near thigh's roll orbit. The same
# radius is offset by the target clearance; its own centre is then located
# by the outer rack allowance and the guarded mid-height transverse section.
WITNESS = json.loads((HERE/'e/checks.json').read_text())['sweep']['tuck_plus'][3][0]
ORBIT = hypot(abs(WITNESS[1])-68., WITNESS[2])
SIDE_R = ORBIT-4.90
SUPPORT_BASE = np.array([76.40, BASE])
SUPPORT_MID = np.array([81.35, 75.])
DELTA = SUPPORT_MID-SUPPORT_BASE
NORMAL = np.array([-DELTA[1],DELTA[0]])/np.linalg.norm(DELTA)
SIDE = (SUPPORT_BASE+SUPPORT_MID)/2 + NORMAL*sqrt(SIDE_R**2-np.dot(DELTA,DELTA)/4)
CROWN_C = np.array([0., PACK_CROWN_APEX-CROWN])
# Internal tangency puts the shoulder centre on both offset circles.
LINK = CROWN_C-SIDE
LENGTH = np.linalg.norm(LINK)
SIDE_SH, TOP_SH = SIDE_R-SHOULDER,CROWN-SHOULDER
ALONG = (SIDE_SH**2-TOP_SH**2+LENGTH**2)/(2*LENGTH)
SH_C = SIDE + ALONG*LINK/LENGTH + sqrt(SIDE_SH**2-ALONG**2)*np.array([-LINK[1],LINK[0]])/LENGTH
SEAM = float(SIDE[1])
MAX_WIDTH = float(SIDE[0]+SIDE_R)


def arc(x, centre, radius, a, b):
    bisector=(a-centre)+(b-centre)
    middle=centre+radius*bisector/np.linalg.norm(bisector)
    return cq.Edge.makeThreePointArc(V(x,*a),V(x,*middle),V(x,*b))


def transverse(offset):
    x=BACK-1.
    r,rs,rc=SIDE_R-offset,SHOULDER-offset,CROWN-offset
    base=BASE-2 if offset else BASE
    start=np.array([SIDE[0]+sqrt(r*r-(base-SIDE[1])**2),base])
    side_end=SIDE+r*(SH_C-SIDE)/SIDE_SH
    crown_end=CROWN_C+rc*(SH_C-CROWN_C)/TOP_SH
    mirror=np.array([-1.,1.])
    top=V(x,0,CROWN_C[1]+rc)
    wire=cq.Wire.assembleEdges([
        arc(x,SIDE,r,start,side_end),arc(x,SH_C,rs,side_end,crown_end),
        cq.Edge.makeThreePointArc(V(x,*crown_end),top,V(x,*(crown_end*mirror))),
        arc(x,SH_C*mirror,rs,crown_end*mirror,side_end*mirror),
        arc(x,SIDE*mirror,r,side_end*mirror,start*mirror),
        cq.Edge.makeLine(V(x,*(start*mirror)),V(x,*start))])
    return cq.Solid.extrudeLinear(wire,[],V(E_WALL-BACK+2,0,0))


def front_radius(z):
    # Inverting the guarded XY corner gives the limiting R33.1 at Z62.7
    # and R20.8 at Z70.7. A linear lower taper with a 2 mm tangent runout
    # meets both and reaches the original R18 above the camera's lower edge.
    q=max(0.,73.6-z)
    return FACE_R + 1.77*(q*q/4. if q<2. else q-1.)


def plan_wire(z,offset):
    x0,x1,y=BACK+offset,E_WALL-offset,MAX_WIDTH-offset
    ra,rf=BACK_R-offset,front_radius(z)-offset
    def p(x,y1): return V(x,y1,z)
    def cir(x,y,r,a0,a1): return cq.Edge.makeCircle(r,p(x,y),V(0,0,1),a0,a1)
    edges=[cq.Edge.makeLine(p(x0+ra,-y),p(x1-rf,-y)),
           cir(x1-rf,-y+rf,rf,270,360),
           cq.Edge.makeLine(p(x1,-y+rf),p(x1,y-rf)),cir(x1-rf,y-rf,rf,0,90),
           cq.Edge.makeLine(p(x1-rf,y),p(x0+ra,y)),cir(x0+ra,y-ra,ra,90,180),
           cq.Edge.makeLine(p(x0,y-ra),p(x0,-y+ra)),cir(x0+ra,-y+ra,ra,180,270)]
    return cq.Wire.assembleEdges(edges)


def sequence(cls,values):
    array=cls(1,len(values))
    for i,v in enumerate(values,1):
        array.SetValue(i,v)
    return array


def plan(offset):
    # The plan arc controls are affine in the radius. Represent that radius
    # as one C1 quadratic spline along Z so the arcs have no sectional seams.
    z0,z1,z2,z3=BASE-4.,71.6,73.6,125.
    levels=[z0,(z0+z1)/2.,(z1+z2)/2.,(z2+z3)/2.,z3]
    rad=[front_radius(levels[0]),front_radius(levels[1]),FACE_R,FACE_R,FACE_R]
    x0,x1,y=BACK+offset,E_WALL-offset,MAX_WIDTH-offset
    ra=BACK_R-offset
    def controls(r):
        r-=offset
        return [[(x0+ra,-y),(x1-r,-y)],[(x1-r,-y),(x1,-y),(x1,-y+r)],
                [(x1,-y+r),(x1,y-r)],[(x1,y-r),(x1,y),(x1-r,y)],
                [(x1-r,y),(x0+ra,y)],[(x0+ra,y),(x0,y),(x0,y-ra)],
                [(x0,y-ra),(x0,-y+ra)],[(x0,-y+ra),(x0,-y),(x0+ra,-y)]]
    rows=[controls(r) for r in rad]
    sew=BRepBuilderAPI_Sewing(1.e-6)
    for edge,first in enumerate(rows[0]):
        n=len(first)
        poles=TColgp_Array2OfPnt(1,5,1,n)
        weights=TColStd_Array2OfReal(1,5,1,n)
        for i,(z,row) in enumerate(zip(levels,rows),1):
            for j,(x,y1) in enumerate(row[edge],1):
                poles.SetValue(i,j,gp_Pnt(x,y1,z))
                weights.SetValue(i,j,sqrt(.5) if n==3 and j==2 else 1.)
        surface=Geom_BSplineSurface(poles,weights,
            sequence(TColStd_Array1OfReal,[z0,z1,z2,z3]),sequence(TColStd_Array1OfReal,[0.,1.]),
            sequence(TColStd_Array1OfInteger,[3,1,1,3]),sequence(TColStd_Array1OfInteger,[n,n]),2,n-1)
        sew.Add(BRepBuilderAPI_MakeFace(surface,1.e-7).Face())
    for z in (z0,z3):
        sew.Add(cq.Face.makeFromWires(plan_wire(z,offset)).wrapped)
    sew.Perform()
    shell=cq.Shape.cast(sew.SewedShape())
    result=cq.Solid.makeSolid(shell)
    if result.Volume()<0:
        result=cq.Shape.cast(result.wrapped.Reversed())
    if not result.isValid():
        raise ValueError('Front corner surfaces do not form a closed tool')
    return result


def roof(offset):
    # Use a closed C2 height field with a concentric collar local to the
    # retained lidar cut. The 68 mm collar base lies inside the shoulder.
    pitch=3.75
    nx,ny=40,49
    x0,y0=-18.,-90.
    data=TColStd_Array2OfReal(1,nx,1,ny)
    radius=CROWN-offset
    for i in range(nx):
        x=x0+i*pitch
        for j in range(ny):
            y=y0+j*pitch
            z=CROWN_C[1]+sqrt(radius**2-y*y)
            r=hypot(x-LAY.lidar_x,y)
            z+=(1-smooth(45.5,68.,r))*(120.49-offset-z)
            data.SetValue(i+1,j+1,z)
    patch=GeomAPI_PointsToBSplineSurface()
    patch.Interpolate(data,x0,pitch,y0,pitch)
    face=cq.Face(BRepBuilderAPI_MakeFace(patch.Surface(),1.e-6).Face())
    return cq.Solid.extrudeLinear(face,V(0,0,-85.))


def toe_tool(offset):
    # The original deep wall ends near X 80.5. Preserve that at deck height
    # and use the camera's lower edge as the forward tangent datum.
    ym=-98.
    end=E_WALL-offset
    a=V(80.5-offset,ym,BASE-offset)
    b=V(end,ym,72.0+offset)
    curve=cq.Edge.makeBezier([a,V(82.0-offset,ym,a.z),V(end,ym,67.5+offset),b])
    p0,p1,p2=V(80.5-offset,ym,43.),V(119.,ym,43.),V(119.,ym,b.z)
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges([curve,cq.Edge.makeLine(b,p2),
        cq.Edge.makeLine(p2,p1),cq.Edge.makeLine(p1,p0),cq.Edge.makeLine(p0,a)]),[],V(0,196,0))


def inside(offset):
    # Partition the analytic crown beyond the collar's support. Both roof
    # patches meet on the same crown circle along the partition planes.
    start=BACK-1.
    depth=E_WALL-BACK+2.
    width=68.6
    crown_cut=box(start-.1,-width,105.,depth+.2,2*width,21.)
    patch_limit=box(start,-width,104.8,depth,2*width,21.)
    lower=transverse(offset).cut(crown_cut)
    patch=roof(offset).intersect(patch_limit)
    primary=lower.fuse(patch,tol=.0003).clean()
    if not primary.isValid() or len(primary.Solids())!=1:
        raise ValueError(f'Invalid crown patch at offset {offset}')
    return primary.intersect(plan(offset)).cut(toe_tool(offset)).clean()


def through_window(x,length):
    return rounded(x,0,LAY.cam_z,120,26,4.5,length)


def usb_elbow():
    bx,_,_=LAY.body_bounds
    stub=box(bx+1.,65.,88.5,12,11.5,12.)
    return stub.fuse(box(bx-24.,72.,88.5,25.5,4.5,12.)).clean()


def body_parts():
    outside=inside(0.)
    cavity=inside(WALL)
    bx,_,bz=LAY.body_bounds
    sensor_clearance=box(bx-.35,-65.35,bz-.35,35.7,130.7,35.7)
    blank=outside.cut(cavity,sensor_clearance,usb_elbow(),through_window(111,8),
           cylinder(LAY.lidar_x,0,108.,45.24,18.)).clean()
    # The face insert takes its own outer surface from the shell blank.
    mask=rounded(112.95,0,90.,128.8,35.6,4.5,4.)
    fascia=blank.intersect(mask).clean()
    blank=blank.cut(mask).clean()
    lid=blank.intersect(box(BACK-1,-95,SEAM+GAP/2,E_WALL-BACK+2,190,125-SEAM))
    lower=blank.intersect(box(BACK-1,-95,45.,E_WALL-BACK+2,190,SEAM-GAP/2-45.))
    for y in (-65.,65.):
        x=50.5
        upper_boss=cylinder(x,y,SEAM+GAP/2,5.4,40.).intersect(outside)
        lower_boss=cylinder(x,y,SEAM-12.,5.4,12.-GAP/2).intersect(outside)
        lid=lid.fuse(upper_boss).cut(cylinder(x,y,SEAM-1,1.65,43),
                                      cylinder(x,y,107.6,3.1,16)).clean()
        rib=box(x-4.5, min(y, np.sign(y)*82.),SEAM-11.,9.,17.,10.7).intersect(outside)
        lower=lower.fuse(lower_boss,rib).cut(cylinder(x,y,SEAM-6.,2.,6.)).clean()
    for sign in (-1.,1.):
        y=sign*DECK_Y
        foot=cylinder(DECK_X,y,DECK,4.3,6.6)
        saddle=box(DECK_X-4.3, min(y,sign*77.),BASE,8.6,7.,5.).intersect(outside)
        lower=lower.fuse(foot,saddle).cut(cylinder(DECK_X,y,DECK-1.,1.65,9.)).clean()
    return lower.clean(),lid.clean(),fascia


def model():
    lower,lid,fascia=body_parts()
    bracket=cq.importers.importStep(str(HERE/'e/Bracket.step')).val()
    bracket=bracket.cut(box(103.60,-17.,64.,5.5,34.,4.25)).clean()
    shapes={'RoundedShell':lower,'RoundedLid':lid,'Fascia':fascia,'Bracket':bracket}
    # Preserve E's modelled camera and bracket subassembly at the same datums.
    sensor=[c for c in read(HERE/'e/module.json') if c['params'].get('name') not in ('Lid','Fascia','Bracket')
            and c['params'].get('bodies') not in (['Lid'],['Fascia'],['Bracket'])]
    cmd=h2.cmd
    for name,solid in shapes.items():
        file=step(name,solid,DEST)
        sensor += [cmd('file.insert_step',path=str(file),name=name,flatten=True,link=False),
                   cmd('appearance.assign',bodies=[name],color={'Fascia':'#e9e2d0','Bracket':'#444e50'}.get(name,'#687476'))]
    module=build(DEST,'module',sensor)
    body=[c for c in read(HERE/'e/body_group.json')
          if c['params'].get('name') not in ('SensorBay','BayShell')]
    body.append(insert(module,'SensorBay'))
    crown=next(c['params'] for c in body if c['params'].get('name')=='Crown')
    deck_model=DEST/'crown.sc'
    deck_recipe=DEST/'crown_taps.json'
    taps=[cmd('solid.cylinder',name='RoundedBayM3Pilot',base=[DECK_X,y,43.],
              radius=1.25,height=6.,axis='Z',operation='cut',targets=['CrownWithTail'])
          for y in (-DECK_Y,DECK_Y)]
    deck_recipe.write_text(json.dumps({'commands':taps}))
    run('round_deck','run',deck_recipe,'--in',crown['path'],'--quiet','--save',deck_model)
    crown['path']=str(deck_model)
    body_file=build(DEST,'body_group',body)
    scene=read(HERE/'e/tinfox.json')
    scene[0]['params']['path']=str(body_file)
    build(DEST,'tinfox',scene)
    (DEST/'section.json').write_text(json.dumps(dict(side_r_mm=SIDE_R,side_centre_yz_mm=SIDE.tolist(),
        roll_centre_yz_mm=[68,0],roll_orbit_r_mm=ORBIT,shoulder_r_mm=SHOULDER,crown_r_mm=CROWN,
        lid_seam_z_mm=SEAM,gap_mm=GAP,front_x_mm=E_WALL,apex_z_mm=112.,lidar_seat_z_mm=121.29,
        supports_yz_mm=[SUPPORT_BASE.tolist(),SUPPORT_MID.tolist()],
        lower_deck_m3_pilots_xyz=[[DECK_X,-DECK_Y,DECK],[DECK_X,DECK_Y,DECK]]),indent=2)+'\n')


def compare():
    cols=[("Today’s bay",'fascia_high_h2'),('E','sensor_bay_e'),('E-rounded','sensor_bay_round')]
    rows=[('studio','Three-quarter studio'),('front','Straight front'),('side','Side')]
    w,h,m,g,header,rh=760,499,28,12,52,38
    page=Image.new('RGB',(2*m+3*w+2*g,2*m+header+3*(h+rh)+2*g),'#f3f6f7')
    draw=ImageDraw.Draw(page)
    for col,(title,_) in enumerate(cols):
        draw.text((m+col*(w+g),m),title,font=ImageFont.truetype('DejaVuSans-Bold.ttf',30),fill='#202d34')
    for row,(view,title) in enumerate(rows):
        y=m+header+row*(h+rh+g)
        draw.text((m,y),title,font=ImageFont.truetype('DejaVuSans-Bold.ttf',23),fill='#202d34')
        for col,(_,prefix) in enumerate(cols):
            with Image.open(RENDERS/f'{prefix}_{view}.png') as img:
                panel=ImageOps.contain(img.convert('RGB'),(w,h),Image.Resampling.LANCZOS)
                page.paste(panel,(m+col*(w+g)+(w-panel.width)//2,y+rh+(h-panel.height)//2))
    page.save(RENDERS/'sensor_bay_round_compare.png')


if __name__=='__main__':
    if sys.argv[1]=='build':
        model()
    elif sys.argv[1]=='preview':
        capture('round','studio',True)
    else:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda view:capture('round',view),h2.VIEWS))
        compare()
