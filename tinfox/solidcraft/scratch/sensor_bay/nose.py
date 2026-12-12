from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from math import asin, atan2, cos, degrees, hypot, pi, radians, sin, sqrt
import json
import sys

import cadquery as cq
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.TColStd import TColStd_Array2OfReal
from PIL import Image,ImageDraw,ImageFont,ImageOps

from check import exact_bound, intersection_volume, shape, wedge
from extended import E_WALL, insert, rounded, step
from geometry import V, box, cylinder, smooth
import round_bay as rb
from studio import HERE, ROOT, RENDERS, build, capture, h2, read, run

BASE=HERE/'nose_a'
FLOOR,WALL,SEAT=80.9,2.6,121.29
CAM_Z,GROUND,GROUND_RANGE=63.,-297.39429,390.
TILT=degrees(asin((CAM_Z-GROUND)/GROUND_RANGE))-29
SUPPORT=json.loads((BASE/'camera_support.json').read_text())
# Whole package must start after the guarded foremost occupied station.
CAM_X=round(SUPPORT['x_limits_mm']['sweep'][0]+5.25+30*cos(radians(TILT))+15*sin(radians(TILT))+1.5,1)
TUBE, GAUGE=25.4,3.175

@dataclass(frozen=True)
class Nose:
    front: float
    lx: float
    ly: float
    peak_x: float
    positive: tuple
    negative: tuple

NAMES={'n1':Nose(250.,181.,0.,173.,(36.,55.,66.,81.,81.),(-36.,-55.,-66.,-81.,-81.)),
       'n2':Nose(242.,160.,30.,169.,(38.,59.,75.,81.,81.),(-32.,-38.,-56.,-81.,-81.))}
Z_PROFILES=(FLOOR,93.,108.5,113.4,124.)


def make_wire(z,offset,p,idx):
    back=rb.BACK+offset
    start=64.
    transition=119.
    bay_w=rb.MAX_WIDTH-offset
    br=9.-offset
    tip=p.front-offset
    rf=13.-offset
    frontx=tip-rf
    high=p.positive[idx]-offset
    low=p.negative[idx]+offset
    end_half=max(18.,min(37.,(high-low)*.36))-offset
    end_pos,end_neg=end_half,-end_half
    def point(x,y):return V(x,y,z)
    def line(a,b):return cq.Edge.makeLine(point(*a),point(*b))
    def bez(x0,y0,x1,y1):return cq.Edge.makeBezier([point(x0,y0),point(x0+(x1-x0)/3,y0),
                                         point(x1-(x1-x0)/3,y1),point(x1,y1)])
    def branch(s,peak,end):
        root=s*bay_w
        mid=s*(abs(peak)*.90)
        return [line((back+br,root),(start,root)),bez(start,root,transition,mid),
                bez(transition,mid,p.peak_x,peak),bez(p.peak_x,peak,frontx,end)]
    return cq.Wire.assembleEdges([*branch(1,high,end_pos),*branch(-1,low,end_neg),
              line((back,-bay_w+br),(back,bay_w-br)),
              cq.Edge.makeCircle(br,point(back+br,bay_w-br),V(0,0,1),90,180),
              cq.Edge.makeCircle(br,point(back+br,-bay_w+br),V(0,0,1),180,270),
              cq.Edge.makeCircle(rf,point(frontx,end_pos-rf),V(0,0,1),0,90),
              cq.Edge.makeCircle(rf,point(frontx,end_neg+rf),V(0,0,1),270,360),
              line((tip,end_neg+rf),(tip,end_pos-rf))])


def roof(p,offset):
    # One height field for the old crown, nose and tangent collar. The collar
    # reserve grows from the real 45 mm lidar flange and never raises its seat.
    pitch=5.;x0=-15.;y0=-95.;nx=56;ny=39
    height=TColStd_Array2OfReal(1,nx,1,ny)
    for i in range(nx):
        for j in range(ny):
            x=x0+i*pitch;y=y0+j*pitch
            offset_at_x=(1.8+.8*smooth(82.,116.,x)) if offset else 0.
            base=rb.CROWN_C[1]+sqrt((rb.CROWN-offset_at_x)**2-y*y)+2.55*smooth(101.,143.,x)+.035
            r=hypot(x-p.lx,y-p.ly)
            z=base+(1-smooth(45.8,63.5,r))*(120.48-offset-base)
            height.SetValue(i+1,j+1,z)
    surf=GeomAPI_PointsToBSplineSurface()
    surf.Interpolate(height,x0,pitch,y0,pitch)
    return cq.Solid.extrudeLinear(cq.Face(BRepBuilderAPI_MakeFace(surf.Surface(),1.e-6).Face()),V(0,0,-88))


def loft(p,offset):
    wires=[make_wire(z+(offset if i==0 else 0.),offset,p,i) for i,z in enumerate(Z_PROFILES)]
    l=cq.Solid.makeLoft(wires,False)
    return l


def lid_and_air(p, bracket):
    outer=loft(p,0.).intersect(roof(p,0.))
    inner_roof=roof(p,WALL)
    cavity=loft(p,WALL).intersect(inner_roof)
    # Keep the rack path open behind X65, where the straight side walls still
    # enclose its 142 mm width. The nose floor closes ahead of the rack.
    rear_pocket=box(-3.2,-74.15,79.0,68.5,148.3,42.).intersect(inner_roof)
    opening=cylinder(p.lx,p.ly,106.,45.24,19.)
    shell=outer.cut(cavity).cut(rear_pocket).cut(opening).clean()
    z0=FLOOR
    for y in (-65.,65.):
        post=cylinder(50.5,y,z0,5.4,40.).intersect(outer)
        shell=shell.fuse(post).cut(cylinder(50.5,y,z0-.2,1.65,42),
                                   cylinder(50.5,y,107.6,3.1,16.)).clean()
    cutters=(box(p.front-5.,-15.,81.,7.,30.,28.),
             box(149.7,-11.3,79.9,19.6,22.6,6.),
             box(p.front-10.6,-14.2,81.05,5.8,28.4,27.))
    for cutter in cutters:
        cut=shell.cut(cutter)
        if len(cut.Solids())==1 and cut.isValid():
            shell=cut
    return shell,cavity.intersect(box(-8,-100,84.0,p.front+9,200,35)).clean()


def camera_and_neck(p):
    theta=radians(TILT)
    rear=CAM_X-30*cos(theta)-15*sin(theta)
    # 1-inch square 6061 tube with 1/8-inch walls carries the long forward span.
    start=V(p.front-10.,0,94.)
    stop=V(CAM_X-8.,0,96.)
    dz=stop.z-start.z; dx=stop.x-start.x
    length=hypot(dx,dz)
    a=-degrees(atan2(dz,dx))
    hollow=box(0.,-TUBE/2,-TUBE/2,length,TUBE,TUBE).cut(
          box(-.5,-TUBE/2+GAUGE,-TUBE/2+GAUGE,length+1,TUBE-2*GAUGE,TUBE-2*GAUGE),
          cylinder(5.,-14.,0.,2.25,28.,(0,1,0)),
          cylinder(length-7.,-14.,0.,2.25,28.,(0,1,0)))
    tube=hollow.rotate((0,0,0),(0,1,0),a).translate(start.toTuple())
    def emit(s):
        return s.rotate((0,0,0),(0,1,0),TILT).translate((CAM_X,0,CAM_Z))
    # The turned adapter telescopes into the tube, with an M4 transverse pin.
    tip=box(length-14.,-9.32,-9.32,14.1,18.64,18.64).fuse(
        box(length-.01,-12.5,-12.5,3.,25.,25.)).cut(
        cylinder(length-7.,-14.,0.,2.25,28.,(0,1,0)))
    head=tip.rotate((0,0,0),(0,1,0),a).translate(start.toTuple())
    plate=box(-29.,-50.,15.,22.,100.,3.)
    straps=[box(-28.,y,-18.,13.,2.8,36.) for y in (-52.6,49.8)]
    bottom=box(-28.,-50.,-18.,20.,100.,3.)
    local=plate.fuse(*straps,bottom).clean()
    camera_box=emit(box(-30.,-50.,-15.,30.,100.,30.))
    adapter=box(CAM_X-16.,-9.,76.,17.,18.,17.)
    saddle=emit(local.cut(cylinder(-15.,0,-19.,3.35,6.))).fuse(head,adapter).cut(camera_box,tube).clean()
    camera=emit(box(-30.,-50.,-15.,30.,100.,30.).cut(cylinder(-15.,0,-15.1,2.6,6.)))
    face=emit(rounded(0.,0,0.,101.,31.,5.5,2.2).cut(rounded(-1.,0,0.,82.,24.,4.5,5.)))
    windows={}
    for n,y,r in (('LensLeft',-25.,5.7),('LensRight',25.,5.7),('ColorLens',-10,3.5),('Projector',10,3.2)):
        windows[n]=emit(cylinder(.03,y,0,r,.20,(1,0,0)))
    L=length/1000.; bb=TUBE/1000.; th=GAUGE/1000.
    Ix=(bb**4-(bb-2*th)**4)/12
    beam_mass=2700.*L*(bb**2-(bb-2*th)**2)
    arm=(CAM_X-15.*cos(theta)-(p.front-10.))/1000.
    adapter_mass=.09
    force=(.15+adapter_mass)*9.81
    result=dict(tube_span_mm=length,neck_lever_mm=arm*1000.,estimate_camera_kg=.15,
       adapter_kg=adapter_mass,beam_kg=beam_mass,front_camera_x_mm=CAM_X,tilt_deg=TILT,
       deflection_mm=force*L**3/(3*69.e9*Ix)*1000.,
       bending_mpa_3g=3*(force*arm+beam_mass*9.81*L/2)*bb/2/Ix/1.e6,
       first_mode_hz=sqrt((3*69.e9*Ix/L**3)/(.15+adapter_mass+.236*beam_mass))/(2*pi),
       standing_ground_x_mm=CAM_X+sqrt(GROUND_RANGE**2-(CAM_Z-GROUND)**2))
    return dict(Camera=camera,Fascia=face,Neck=tube,CameraClamp=saddle,**windows),result


def lidar_bracket(p):
    # Existing M4 pads at X160 and Y +/-28. Restrict the upright below Z81
    # to the rear of the X172–200 roll-crossing reserve.
    root=box(148,-34.,42.8,22.5,68.,8.)
    rise=box(150,-11.,49.,19.,22.,67.5)
    cross=box(150.,-11.8,85.,p.front-160.1,23.6,19.)
    spigot=box(p.front-10.15,-9.32,84.68,10.15,18.64,18.64)
    head=cylinder(p.lx,p.ly,115.,44.9,SEAT-115.)
    support=box(143.,-11.,105.5,28.,23.,11.)
    frame=root.fuse(rise,cross,spigot,head,support).clean()
    holes=[cylinder(160,y,41.,2.25,14.) for y in (-28.,28.)]
    holes.extend(cylinder(160,y,47.5,4.2,6.) for y in (-28.,28.))
    for x in (-1,1):
        for y in (-1,1):
            holes.append(cylinder(p.lx+x*41/sqrt(2),p.ly+y*41/sqrt(2),114.,1.7,9.))
    holes.append(cylinder(p.lx-15.,p.ly,114.,6.,9.))
    holes.append(cylinder(p.front-5.,-14.,94.05,2.25,28.,(0,1,0)))
    return frame.cut(*holes).clean()


def metrics(p,air,bracket):
    available=air.cut(bracket)
    halves=[('ahead',box(p.lx+45,-105,83.9,p.front-p.lx-44,210,37)),
            ('beside',box(p.lx-45,-105,83.9,90,210,37).cut(
                box(p.lx-45,p.ly-45,83.7,90,90,38)))]
    values={}
    z=84.2
    for label,tool in halves:
        volume=available.intersect(tool)
        slab=volume.intersect(box(-8,-100,z,p.front+12,200,.08))
        values[label]=dict(floor_cm2=sum(s.Volume() for s in slab.Solids())/.08/100,
                          litres=sum(s.Volume() for s in volume.Solids())/1e6)
    # N2's opposite lane is evaluated as a clear rectangular tray at floor Z84.2.
    band=13.0
    y=-28.
    tray=box(E_WALL,y,z,p.front-E_WALL,band,.08)
    slab=available.intersect(tray)
    length=sum(s.Volume() for s in slab.Solids())/(band*.08)
    unavailable=tray.cut(available)
    stop=min((exact_bound(part)[0] for part in unavailable.Solids() if part.Volume()>.001),default=p.front)
    values['other_side']=dict(width_mm=band,clear_length_mm=max(0.,stop-E_WALL),equivalent_length_mm=length)
    return values


def model(name):
    p=NAMES[name];folder=HERE/name;folder.mkdir(exist_ok=True)
    bracket=lidar_bracket(p)
    lid,air=lid_and_air(p,bracket)
    optics,engineering=camera_and_neck(p)
    lower=shape(HERE/'round/RoundedShell.step')
    parts={'NoseLid':lid,'RoundedShell':lower,'SensorBracket':bracket,**optics}
    colors={'NoseLid':'#687476','RoundedShell':'#687476','SensorBracket':'#454f51',
            'Camera':'#12201f','Fascia':'#e9e2d0','Neck':'#576365','CameraClamp':'#424c4e',
            'LensLeft':'#111111','LensRight':'#111111','ColorLens':'#283036','Projector':'#2e282a'}
    cmd=h2.cmd
    sensor=[]
    for n,s in parts.items():
        path=step(n,s,folder)
        sensor.extend([cmd('file.insert_step',path=str(path),name=n,flatten=True,link=False),
                       cmd('appearance.assign',bodies=[n],color=colors[n])])
    bay=build(folder,'module',sensor)
    body=[]
    for c in read(HERE/'round/body_group.json'):
        params=c['params']
        if params.get('name')=='SensorBay':continue
        if params.get('name')=='Lidar':
            params['matrix'][3]=p.lx-165.
            params['matrix'][7]=p.ly
        body.append(c)
    body.append(insert(bay,'SensorBay'))
    bodyfile=build(folder,'body_group',body)
    scene=read(HERE/'round/tinfox.json');scene[0]['params']['path']=str(bodyfile)
    build(folder,'tinfox',scene)
    result=dict(nose_front_x_mm=p.front,gain_mm=p.front-E_WALL,lidar_xyz_mm=[p.lx,p.ly,SEAT],
              exterior_ahead_mm=p.front-p.lx-45,packaging=metrics(p,air,bracket),camera_neck=engineering)
    (folder/'numbers.json').write_text(json.dumps(result,indent=2)+'\n')
    print(name,result,flush=True)


def capture_local(name,view):
    if view not in ('top','side'):
        capture(name,view)
        return
    from studio import run
    src=HERE/name/'tinfox.sc'
    if name=='round':
        out=HERE/'nose_a'/f'round_{view}.png'
    else:
        out=RENDERS/f'sensor_bay_{name}_{view}.png'
    cam=(dict(target=[45,0,-66],distance=12000,yaw=0,pitch=0,fov=.055) if view=='side' else
         dict(target=[45,0,0],distance=2300,yaw=0,pitch=pi/2,fov=.36))
    run(name+'_'+view,'snapshot','--in',src,'--out',out,'--width',1260,'--height',820,'--no-grid','--no-axes',
        '--quality','normal','--camera',json.dumps(cam))


def compare():
    w,h,pad,g=720,471,26,12
    cols=('round','n1','n2');titles=('E-rounded','N1 · Centred','N2 · Offset')
    views=('studio','front','side','top')
    sheet=Image.new('RGB',(3*w+2*pad+2*g,4*(h+34)+2*pad+50+3*g),'#f3f6f7')
    draw=ImageDraw.Draw(sheet)
    for i,title in enumerate(titles):draw.text((pad+i*(w+g),pad),title,fill='#202d34',font=ImageFont.truetype('DejaVuSans-Bold.ttf',29))
    for j,view in enumerate(views):
        y=pad+50+j*(h+34+g)
        draw.text((pad,y),view.capitalize(),fill='#202d34',font=ImageFont.truetype('DejaVuSans-Bold.ttf',21))
        for i,n in enumerate(cols):
            path=(BASE/f'round_{view}.png' if n=='round' and view in ('top','side') else RENDERS/f'sensor_bay_{n}_{view}.png')
            with Image.open(path) as img:panel=ImageOps.contain(img.convert('RGB'),(w,h),Image.Resampling.LANCZOS)
            sheet.paste(panel,(pad+i*(w+g)+(w-panel.width)//2,y+34+(h-panel.height)//2))
    sheet.save(RENDERS/'sensor_bay_nose_compare.png')


if __name__=='__main__':
    action,*names=sys.argv[1:]
    if action=='build':
        for n in names or NAMES:model(n)
    elif action=='preview':
        for n in names or NAMES:capture(n,'studio',True)
    else:
        work=[(n,v) for n in (names or NAMES) for v in ('studio','front','side','top')]+[('round','top'),('round','side')]
        with ThreadPoolExecutor(3) as pool:list(pool.map(lambda p:capture_local(*p),work))
        compare()
