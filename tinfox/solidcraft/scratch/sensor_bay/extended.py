from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from math import hypot, sqrt
import json
import re
import sys

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.TColStd import TColStd_Array2OfReal
from PIL import Image, ImageDraw, ImageFont, ImageOps

from geometry import V, box, cylinder, smooth
from studio import HERE, ROOT, REFERENCE, RENDERS, build, capture, h2, read, run

SEAT, SCAN = 121.29, 142.79
OLD_WALL, WALL, HALF_WIDTH = 115., 2.4, 97.4
E_WALL = 115.23  # 4.99 mm axial guard intercept X 115.309, then round down.
CAMERA_SIZE = (35., 130., 35.)
H2_HW = 94.
COLORS = {'Shell':'#687476', 'Lid':'#687476', 'Fascia':'#e9e2d0', 'Bracket':'#444e50',
          'Camera':'#12201f', 'LensLeft':'#111111', 'LensRight':'#111111', 'ColorLens':'#283036',
          'Projector':'#2e282a'}


@dataclass(frozen=True)
class Layout:
    cam_face: float
    cam_z: float
    tripod_x: float
    lidar_x: float
    win_hw: float
    win_hh: float

    @property
    def body_bounds(self):
        return self.cam_face-35, -65, self.cam_z-17.5

    @property
    def keepout(self):
        return box(*self.body_bounds, *CAMERA_SIZE)

    @property
    def usb(self):
        # Side socket near the aft corner, with a sideways plug and then an
        # inward cable turn inside the bay. The 25 mm pull volume stays open.
        return box(self.cam_face-34, 65, self.cam_z-1.5, 12, 25, 12)


LAYOUT = {'e': Layout(E_WALL-WALL-.5,90., E_WALL-19., E_WALL-54., 60., 13.),
          'h2c': Layout(214.75,97.,198.65,165.,65.,16.)}


def rounded(x, cy, cz, w, h, r, depth):
    return (cq.Workplane('YZ', origin=(x,cy,cz)).sketch().rect(w,h).vertices()
            .fillet(r).finalize().extrude(depth).val())


def step(name, solid, folder):
    solids = solid.Solids()
    assert len(solids) == 1 and solid.isValid(), (name, len(solids))
    target = folder / f'{name}.step'
    cq.exporters.export(solids[0], str(target))
    target.write_text(re.sub(r'(?:Open CASCADE STEP translator [\d.]+ \d+|PrintBay(?: \(\d\))?)', name,
                             target.read_text()))
    return target


def e_roof(x,y):
    crown = 112. - (1400. - sqrt(1400.**2-y*y))
    r = hypot(x-LAYOUT['e'].lidar_x,y)
    return crown + (1-smooth(45.5, 68., r))*(120.49-crown)


def roof_tool():
    x0,y0,pitch,nx,ny = -18.,-112.,4.,37,57
    heights = TColStd_Array2OfReal(1,nx,1,ny)
    for i in range(nx):
        for j in range(ny):
            heights.SetValue(i+1,j+1,e_roof(x0+i*pitch,y0+j*pitch))
    fit = GeomAPI_PointsToBSplineSurface()
    fit.Interpolate(heights,x0,pitch,y0,pitch)
    face = cq.Face(BRepBuilderAPI_MakeFace(fit.Surface(),1.e-6).Face())
    return cq.Solid.extrudeLinear(face,V(0,0,-37))


def lid():
    xmin, zmin = -6.05, 94.
    plan = (cq.Workplane('XY',origin=((E_WALL+xmin)/2,0,zmin)).sketch()
            .rect(E_WALL-xmin,2*HALF_WIDTH).vertices().fillet(18.).finalize().extrude(31.).val())
    roof = roof_tool()
    outer = plan.intersect(roof).Solids()[0]
    top_edges = [e for e in outer.Edges() if e.BoundingBox().zmin > 105]
    blank = outer.fillet(9.,top_edges)
    upper = box(xmin-1,-100,103.8,E_WALL-xmin+2,200,22)
    main = blank.intersect(upper)
    cavity = box(0,-85,103.,E_WALL-12.,170,23).intersect(roof.translate((0,0,-2.4)))
    optical_land = cylinder(LAYOUT['e'].lidar_x,0,102,45.24,25)
    layout = LAYOUT['e']
    bx,_,bz = layout.body_bounds
    camera_pocket = box(bx-.35,-65.35,bz-.35,35.7,130.7,35.7)
    face_land = box(E_WALL-WALL-.03,-73.,103.6,3.,146.,3.35)
    main = main.cut(cavity, optical_land, camera_pocket, face_land).clean()
    # Screw bosses straddle the full-length central aperture. The seat itself
    # mounts to the internal metal bracket, independent of the cover.
    for x,y in ((51,-68),(51,68)):
        post = cylinder(x,y,103.8,4.5,8.).intersect(blank)
        main = main.fuse(post).cut(cylinder(x,y,103.,1.65,14.),
                                   cylinder(x,y,109.,3.1,5.)).clean()
    return main


def bracket(name, layout):
    z = layout.cam_z -17.5
    if name == 'e':
        start,end,root_z, root_x = 49.,75.,47.225,62.
    else:
        start,end,root_z, root_x = 148.,170.5,42.8,160.
    root=box(start,-35,root_z,end-start,70,8.0)
    web_end = layout.cam_face - 35.6
    poly=[(start+1,root_z+7.),(end,root_z+7.),(end,z-8),
          (layout.tripod_x+11,z-8),(layout.tripod_x+11,z),
          (web_end,z),(web_end,116.2),(start+1,116.2)]
    # H2 has extra room between its rear camera face and the bracket root.
    web = cq.Workplane('XZ',origin=(0,10,0)).polyline(poly).close().extrude(20.).val()
    land = cylinder(layout.lidar_x,0,115.,44.90,SEAT-115.)
    shelf=box(layout.tripod_x-13,-16,z-6,25,32,6)
    assembly=root.fuse(web,land,shelf).clean()
    holes=[cylinder(root_x,y,root_z-1.,2.25,11.) for y in (-28,28)]
    holes += [cylinder(root_x,y,root_z+4.2,4.2,5.) for y in (-28,28)]
    holes += [cylinder(layout.tripod_x,0,z-9,3.35,13),
              cylinder(layout.lidar_x-19,0,114,6.0,9.)]
    for dx in (-1,1):
        for dy in (-1,1):
            off=41./sqrt(2.)
            holes.append(cylinder(layout.lidar_x+dx*off,dy*off,114,1.7,9.))
    return assembly.cut(*holes).clean()


def sensor_solids(layout):
    camera=layout.keepout.cut(cylinder(layout.tripod_x,0,layout.cam_z-18,2.6,6.))
    parts=[('Camera',camera)]
    for name,y,r in (('LensLeft',-47.5,6.35),('LensRight',47.5,6.35),
                     ('ColorLens',-12,4.3),('Projector',11,3.5)):
        parts.append((name,cylinder(layout.cam_face,y,layout.cam_z,r,.22,(1,0,0))))
    return parts


def e_body(folder, layout):
    cmd = h2.cmd
    stock = read(ROOT/'parts/chassis_d_tools/bay_stock.json')
    for c in stock:
        p=c['params']
        if c['command']=='sketch.rectangle.rounded':
            p['p1'][0]=E_WALL
        if p.get('name')=='PrintBayCrownTool':
            p['height'] += E_WALL-OLD_WALL
    lower=read(ROOT/'parts/chassis_d_bay_shell.json')
    for c in lower:
        p=c['params']
        if p.get('name')=='OpenShallowBayProfile':
            c0=lower.index(c)
            lower[c0+1]['params']['p1'][0] += E_WALL-OLD_WALL
    # Form the fascia seating land, camera insertion pocket and USB side turn.
    bx,_,bz = layout.body_bounds
    lower += [cmd('solid.box', name='CameraPocket', corner=[bx-.4,-65.4,bz-.35],
                  length=36.,width=130.8,height=35.7,operation='cut',targets=['PrintBay']),
              cmd('solid.box', name='USBSideTurn',corner=[layout.cam_face-34.4,64.7,layout.cam_z-1.8],
                  length=12.8,width=25.7,height=12.7,operation='cut',targets=['PrintBay']),
              cmd('solid.box', name='CoverSeat',corner=[E_WALL-WALL-.02,-73.0,69.9],
                  length=3,width=146,height=37.2,operation='cut',targets=['PrintBay']),
              cmd('solid.box',name='BracketWebPass',corner=[49.6,-10.4,97.6],
                  length=27.6,width=20.8,height=5.9,operation='cut',targets=['PrintBay']),
              cmd('solid.box',name='BracketArmPass',corner=[77.7,-10.4,64.1],
                  length=3.2,width=20.8,height=8.55,operation='cut',targets=['PrintBay'])]
    # Replace the two crown posts under the new lid holes, keeping the board well.
    for y in (-68.,68.):
        lower += [cmd('solid.cylinder',name='LidSeat',base=[51,y,100.3],radius=4.5,
                      height=2.7,axis='Z',operation='join',targets=['PrintBay']),
                  cmd('solid.cylinder',name='M3InsertSeat',base=[51,y,99.],radius=2.,
                      height=5.,axis='Z',operation='cut',targets=['PrintBay'])]
    return build(folder,'bay_body',stock+lower)


def e_front(layout):
    x = E_WALL-WALL
    z0,z1 = 69.9,106.8
    face = rounded(x,0,(z0+z1)/2,145.6,z1-z0,5.,WALL)
    return face.cut(rounded(x-1,0,layout.cam_z,2*layout.win_hw,2*layout.win_hh,4.5,5.)).clean()


def h2_front(folder, layout):
    src = read(REFERENCE/'h2/sensor_fascia.json')
    use = src[:next(i for i,c in enumerate(src) if c['params'].get('name')=='BezelSketch')]
    repl = {'fs_hw':f'{H2_HW} mm','fs_er':'17 mm','wn_hw':f'{layout.win_hw} mm',
            'wn_hh':f'{layout.win_hh} mm'}
    for c in use:
        p=c['params']
        if c['command']=='parameters.add' and p['name'] in repl:
            p['expression']=repl[p['name']]
        if p.get('name')=='WindowSketch':
            at=use.index(c)
            r=use[at+1]['params']
            z=layout.cam_z-h2.CENTER_Z['h2']
            r['p0']=[-layout.win_hw,z-layout.win_hh]
            r['p1']=[layout.win_hw,z+layout.win_hh]
    cmd=h2.cmd
    x,_,z=layout.body_bounds
    clearance=cmd('solid.box',name='CameraBackRelief',corner=[x-.35,-65.35,z-h2.CENTER_Z['h2']-.35],
                  length=35.70,width=130.70,height=35.70,operation='cut',targets=['SensorFascia'])
    reliefs = [cmd('solid.box',name='BracketSeatRelief',corner=[204.65,-6.35,114.65-h2.CENTER_Z['h2']],
                   length=5.6,width=12.7,height=7.0,operation='cut',targets=['SensorFascia']),
               cmd('solid.box',name='BracketFootRelief',corner=[204.65,-4.65,71.15-h2.CENTER_Z['h2']],
                   length=5.35,width=9.30,height=2.5,operation='cut',targets=['SensorFascia'])]
    return build(folder,'fascia',use+[clearance,*reliefs,
                                     cmd('appearance.assign',bodies=['SensorFascia'],color=COLORS['Fascia'])])


def insert(source,name,dx=0,dz=0):
    return h2.cmd('component.insert_design',path=str(source),name=name,
                  matrix=[1,0,0,dx,0,1,0,0,0,0,1,dz])


def model(name):
    folder=HERE/name
    folder.mkdir(exist_ok=True)
    layout=LAYOUT[name]
    solids = [('Bracket',bracket(name,layout)),*sensor_solids(layout)]
    if name=='e':
        solids += [('Lid',lid()),('Fascia',e_front(layout))]
    commands=[]
    cmd=h2.cmd
    for body,solid in solids:
        file=step(body,solid,folder)
        commands.extend([cmd('file.insert_step',path=str(file),name=body,flatten=True,link=False),
                         cmd('appearance.assign',bodies=[body],color=COLORS[body])])
    optics=build(folder,'module',commands)
    body=[]
    for c in read(REFERENCE/'h2/body_group.json'):
        p=c['params']
        part=p.get('name')
        if part=='OpticsCarrier' or p['path'].endswith('/sensor_fascia.sc'):
            continue
        if name=='e' and part=='BayLid':
            continue
        if name=='e' and part=='BayShell':
            p['path']=str(e_body(folder,layout))
        if name=='e' and part=='Crown':
            crown_file=folder/'crown.sc'
            holes=[cmd('solid.cylinder',name='SensorBracketM4',base=[62,y,43],radius=2.25,
                       height=8,axis='Z',operation='cut',targets=['CrownWithTail']) for y in (-28,28)]
            recipe=folder/'crown_drill.json'
            recipe.write_text(json.dumps({'commands':holes}))
            run('e_crown','run',recipe,'--in',p['path'],'--quiet','--save',crown_file)
            p['path']=str(crown_file)
        if part=='Lidar':
            p['matrix'][3]=layout.lidar_x-165.
        body.append(c)
    if name=='h2c':
        body.append(insert(h2_front(folder,layout),'H2cCover',dz=h2.CENTER_Z['h2']))
    body.append(insert(optics,'SensorBay'))
    body_path=build(folder,'body_group',body)
    full=read(REFERENCE/'h2/tinfox.json')
    full[0]['params']['path']=str(body_path)
    build(folder,'tinfox',full)


def sheet():
    columns = [('H2c · Collar around the base', 'h2c'), ('E · Extended rectangle', 'e')]
    rows = [('studio','Three-quarter studio'),('front','Straight front'),('side','Side')]
    w,h,margin,gutter,head,row_head=760,499,28,12,55,38
    page=Image.new('RGB',(2*margin+2*w+gutter,2*margin+head+3*(h+row_head)+2*gutter),'#f3f6f7')
    draw=ImageDraw.Draw(page)
    for i,(title,_) in enumerate(columns):
        draw.text((margin+i*(w+gutter),margin),title,font=ImageFont.truetype('DejaVuSans-Bold.ttf',30),fill='#202d34')
    for j,(view,title) in enumerate(rows):
        y=margin+head+j*(h+row_head+gutter)
        draw.text((margin,y+3),title,font=ImageFont.truetype('DejaVuSans-Bold.ttf',23),fill='#202d34')
        for i,(_,name) in enumerate(columns):
            with Image.open(RENDERS/f'sensor_bay_{name}_{view}.png') as source:
                panel=ImageOps.contain(source.convert('RGB'),(w,h),Image.Resampling.LANCZOS)
                page.paste(panel,(margin+i*(w+gutter)+(w-panel.width)//2,y+row_head+(h-panel.height)//2))
    page.save(RENDERS/'sensor_bay_e_compare.png')


if __name__=='__main__':
    action,*choices=sys.argv[1:]
    options=choices or list(LAYOUT)
    with ThreadPoolExecutor(3) as pool:
        if action=='build':
            list(pool.map(model,options))
        elif action=='preview':
            list(pool.map(lambda n:capture(n,'studio',True),options))
        else:
            list(pool.map(lambda pair:capture(*pair),[(name,view) for name in options for view in h2.VIEWS]))
            sheet()
