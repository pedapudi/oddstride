"""Machine open, blended side recesses in the private upper-route skins."""
from concurrent.futures import ThreadPoolExecutor
import json
from math import pi, sqrt
import sys

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.TColStd import TColStd_Array2OfReal
from PIL import Image, ImageDraw, ImageFont, ImageOps
from shapely.geometry import MultiPoint

from check import exact_bound, shape
from extended import step
from geometry import V, cylinder, smooth
from studio import HERE, RENDERS, build, h2, read, run


DEST=HERE/'scallops'
STEMS={'Crown':'CrownRef','AccessDoor':'DoorRef','Pan':'PanClosed'}
SCALLOPS={'scallop_two':((-112.,-15.),(15.,100.)), 'scallop_long':((-112.,100.),)}
DEPTH=.63


def circular_skin(z, inward):
    # The upper skin and the side seam return are tangent at their common
    # datum. Sweep the dish through both instead of putting a ledge there.
    centre,r=(68.,49.25) if z >= 0 else (99.25,18.)
    return centre+sqrt((r-inward)**2-z*z)


def dish(start, end):
    nx,nz=28,33
    x0=start-5.;dx=(end-start+10.)/(nx-1)
    z0=-16.4;dz=63./(nz-1)
    height=TColStd_Array2OfReal(1,nx,1,nz)
    for i in range(nx):
        x=x0+i*dx
        for j in range(nz):
            z=z0+j*dz
            fade=smooth(-16.35,-9.,z)*(1-smooth(32.,46.,z))
            # Tuck shoulders pull the contour inward as it approaches the pan.
            inset=4.5*(1-smooth(-16.,13.,z))
            left,right=start+inset,end-inset
            rim=smooth(left,left+18.,x)*(1-smooth(right-18.,right,x))
            height.SetValue(i+1,j+1,circular_skin(z,DEPTH*rim*fade-.035))
    surface=GeomAPI_PointsToBSplineSurface()
    surface.Interpolate(height,x0,dx,z0,dz)
    face=cq.Face(BRepBuilderAPI_MakeFace(surface.Surface(),1.e-6).Face())
    return cq.Solid.extrudeLinear(face,V(0,0,44)).rotate((0,0,0),(1,0,0),90.)


def profiles(name):
    profiles=[]
    for left,right in SCALLOPS[name]:
        tool=dish(left,right)
        profiles.extend([tool,tool.mirror('XZ')])
    return profiles


def shoulder_release():
    from map_e import limb_shapes, states
    kin,refs,limbs=limb_shapes()
    tuck=next(q for label,q in states(kin,refs) if label=='tuck +62')
    transforms=kin.deltas(tuck)
    release=[]
    for sign,suffix in ((1,''),(-1,' (2)')):
        for part in ('ThighForkPlate','ThighInner'):
            occurrence,v,_=limbs[part+suffix]
            m=transforms[occurrence]
            p=v@m[:3,:3].T+m[:3,3]
            # Cut from the side, along the projected top-inboard tuck
            # envelope. Keep the cut outside the metal and M3 mounts.
            strip=p[(p[:,2]>=18.) & (p[:,0]<=112.) & (p[:,0]>=24.) & (sign*p[:,1]>=75.5)]
            boundary=MultiPoint(strip[:,(0,2)]).convex_hull.buffer(3.0,quad_segs=10)
            outline=list(boundary.exterior.coords)[:-1]
            tool=cq.Workplane('XZ',origin=(0,sign*75.5,0)).polyline(outline).close().extrude(-sign*68.).val()
            release.append(tool)
    return release


def create(name):
    folder=HERE/name;folder.mkdir(exist_ok=True)
    tools=profiles(name)
    parts={}
    facts={}
    tuck_relief=shoulder_release()
    for part,ref in STEMS.items():
        baseline=DEST/f'{ref}.step'
        before=shape(baseline)
        if part=='Crown':
            before=before.cut(*(cylinder(72,y,43,1.25,6) for y in (-70.,70.)))
        recesses=[*tools,*tuck_relief] if part in ('Crown','AccessDoor') else tools
        cut=before.cut(*recesses).clean()
        connected=sorted(cut.Solids(),key=lambda solid:-solid.Volume())
        after=connected[0]
        floating=sum(solid.Volume() for solid in connected[1:])
        if floating>before.Volume()*.02:
            raise ValueError(f'{part} relief severs a structural piece')
        parts[part]=step(part,after,folder)
        facts[part]=dict(removed_mm3=before.Volume()-after.Volume(),
                         detached_trim_mm3=floating,bounds_mm=exact_bound(after),source=baseline.name)
    skins=[]
    color={'Crown':'#677476','AccessDoor':'#677476','Pan':'#5a6668'}
    for part,path in parts.items():
        skins.extend([h2.cmd('file.insert_step',path=str(path),name=part,flatten=True,link=False),
                      h2.cmd('appearance.assign',bodies=[part],color=color[part])])
    skin_model=build(folder,'skins',skins)
    scene=read(HERE/'n2/body_group.json')
    body=[op for op in scene if op['params'].get('name') not in parts]
    body.append(h2.cmd('component.insert_design',path=str(skin_model),name='SideSkins'))
    body_model=build(folder,'body_group',body)
    scene=read(HERE/'n2/tinfox.json');scene[0]['params']['path']=str(body_model)
    build(folder,'tinfox',scene)
    (folder/'shape_checks.json').write_text(json.dumps(facts,indent=2)+'\n')
    print(name,facts,flush=True)


def capture(name,view):
    source=HERE/name/'tinfox.sc'
    if name=='n2':
        output=DEST/f'baseline_{view}.png'
    else:
        output=RENDERS/f'sensor_bay_{name}_{view}.png'
    target,distance,yaw,pitch,fov= {
        'studio':([30,0,-52],1550,-.59,.41,.43),
        'side':([38,0,-56],12000,0,0,.059),
        'rear':([15,0,-56],1650,2.52,.31,.43),
    }[view]
    cam=dict(target=target,distance=distance,yaw=yaw,pitch=pitch,fov=fov)
    run(f'{name}_scallop_{view}','snapshot','--in',source,'--out',output,'--width',1440,'--height',920,
        '--no-grid','--no-axes','--quality','normal','--camera',json.dumps(cam))


def compare():
    cols=['n2',*SCALLOPS];titles=['Today’s side skins','Two scallops','One long recess']
    views=['studio','side','rear'];row_titles=['Studio','Side','Three-quarter rear']
    w,h,pad,gap=740,475,24,14
    sheet=Image.new('RGB',(3*w+2*pad+2*gap,3*(h+37)+2*pad+42+2*gap),'#f3f6f7')
    draw=ImageDraw.Draw(sheet)
    font=lambda size:ImageFont.truetype('DejaVuSans-Bold.ttf',size)
    for i,title in enumerate(titles):
        draw.text((pad+i*(w+gap),pad),title,fill='#202d34',font=font(29))
    for j,(view,title) in enumerate(zip(views,row_titles)):
        y=pad+49+j*(h+37+gap)
        draw.text((pad,y),title,fill='#202d34',font=font(21))
        for i,name in enumerate(cols):
            path=DEST/f'baseline_{view}.png' if name=='n2' else RENDERS/f'sensor_bay_{name}_{view}.png'
            with Image.open(path) as orig:
                panel=orig.convert('RGB')
                if view=='side':
                    panel=panel.crop((380,238,965,613))
                panel=ImageOps.contain(panel,(w,h),Image.Resampling.LANCZOS)
            sheet.paste(panel,(pad+i*(w+gap),y+33))
    sheet.save(RENDERS/'sensor_bay_scallop_compare.png')


if __name__=='__main__':
    action,*names=sys.argv[1:]
    if action=='build':
        for name in names or SCALLOPS:create(name)
    else:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda pair:capture(*pair),((n,v) for n in ['n2',*SCALLOPS] for v in ('studio','side','rear'))))
        compare()
