"""N2 with a short, raised camera mount and the relieved two-scallop skins."""
import json
from math import asin, cos, degrees, radians, sin, sqrt
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont, ImageOps

from check import exact_bound, intersection_volume, shape
from extended import SCAN, rounded, step
from geometry import box, cylinder
from nose import GROUND, NAMES, capture_local, lidar_bracket
from studio import HERE, RENDERS, build, h2, read


DEST = HERE / 'n2b'
P = NAMES['n2']
RANGE = 399.0
LENS_Z = 96.5
TILT = degrees(asin((LENS_Z-GROUND)/RANGE))-29.
THETA = radians(TILT)
# Put the lens ahead of the standing limb maximum by a 2.4 mm guard. The
# rear cover corners enter a matching pocket in the nose by about 4 mm.
LENS_X = 265.9+2.4


def camera_frame(s):
    return s.rotate((0,0,0),(0,1,0),TILT).translate((LENS_X,0,LENS_Z))


def camera_geometry(sign=1):
    body = box(-30,-50,-15,30,100,30)
    camera = camera_frame(body.cut(cylinder(-16,0,-15.1,2.6,5.1)))
    usb_y = 50. if sign>0 else -70.
    usb = camera_frame(box(-28.,usb_y,3.,14.,20.,14.))
    cover = camera_frame(rounded(0,0,0,101,31,5.5,2.2).cut(rounded(-1,0,0,82,24,4.5,5)))
    glass = {name:camera_frame(cylinder(.03,y,0,r,.20,(1,0,0))) for name,y,r in (
              ('LensLeft',-25.,5.7),('LensRight',25.,5.7),('ColorLens',-10.,3.5),('Projector',10.,3.2))}
    return dict(Camera=camera,Fascia=cover,UsbReserve=usb,**glass)


def nose_parts(sign):
    optics=camera_geometry(sign)
    lower=shape(HERE/'n2/RoundedShell.step')
    old_lid=shape(HERE/'n2/NoseLid.step')
    base=lidar_bracket(P)
    # The plate follows the camera's underside. A short filleted gusset joins
    # to the common lidar bracket and an underside driver reaches the tripod.
    foot=camera_frame(box(-28,-10.,-19.,22.,20.,4.))
    rib=box(232.,-9.,90.,13.,18.,15.)
    arm=base.fuse(rib,foot).cut(optics['Camera']).cut(
        camera_frame(cylinder(-16.,0.,-24.,3.35,9.2))).clean()
    tip_clear=box(231.7,-10.4,89.5,13.8,20.8,16.)
    camera_pocket=camera_frame(box(-30.8,-50.8,-15.8,31.6,101.6,31.6))
    lid=old_lid.cut(tip_clear).cut(foot).cut(camera_pocket).clean()
    return dict(NoseLid=lid,SensorBracket=arm,RoundedShell=lower,**optics)


COLORS={'NoseLid':'#687476','RoundedShell':'#687476','SensorBracket':'#454f51',
        'Camera':'#12201f','Fascia':'#e9e2d0','LensLeft':'#111111','LensRight':'#111111',
        'ColorLens':'#283036','Projector':'#2e282a','Crown':'#677476','AccessDoor':'#677476','Pan':'#5a6668',
        'RollCable':'#283d3b','CableClip':'#4b595b','DoorScrew1':'#3c474a','DoorScrew2':'#3c474a'}


def parts_model(label,names):
    commands=[]
    for name in names:
        commands.extend([h2.cmd('file.insert_step',path=str(DEST/f'{name}.step'),name=name,flatten=True,link=False),
                         h2.cmd('appearance.assign',bodies=[name],color=COLORS[name])])
    return build(DEST,label,commands)


def assemble(sign=1):
    DEST.mkdir(exist_ok=True)
    parts=nose_parts(sign)
    for n,s in parts.items():step(n,s,DEST)
    assemble_exported()
    print('camera bounds', {n:exact_bound(s) for n,s in parts.items() if n in ('Camera','Fascia','UsbReserve')},flush=True)


def assemble_exported():
    names=('NoseLid','SensorBracket','RoundedShell','Camera','Fascia','LensLeft','LensRight','ColorLens','Projector')
    names+=tuple(n for n in ('RollCable','CableClip','DoorScrew1','DoorScrew2') if (DEST/f'{n}.step').exists())
    sensor=parts_model('module',names)
    skins=('Crown','AccessDoor','Pan')
    has_skins=all((DEST/f'{n}.step').exists() for n in skins)
    discard={'SensorBay',*skins} if has_skins else {'SensorBay'}
    body=[op for op in read(HERE/'n2/body_group.json') if op['params'].get('name') not in discard]
    body.append(h2.cmd('component.insert_design',path=str(sensor),name='SensorBay'))
    if has_skins:
        body.append(h2.cmd('component.insert_design',path=str(parts_model('skins',skins)),name='SideSkins'))
    body_path=build(DEST,'body_group',body)
    scene=read(HERE/'n2/tinfox.json');scene[0]['params']['path']=str(body_path)
    build(DEST,'tinfox',scene)


def sweep_probe():
    from map_e import limb_shapes
    from nose_verify import sweep
    k,r,l=limb_shapes()
    for sign in (1,-1):
        parts=camera_geometry(sign)
        parts={n:s for n,s in parts.items() if n in ('Camera','UsbReserve','Fascia')}
        numbers,counts=sweep(k,r,l,parts,{'package':list(parts),'usb':['UsbReserve']})
        print(dict(side=sign,xyz=[LENS_X,0,LENS_Z],tilt=TILT,bounds={n:exact_bound(s) for n,s in parts.items()},motion=numbers,counts=counts),flush=True)


def compare():
    w,h,pad,gap=690,455,24,12
    views=('studio','side','front','top')
    sheet=Image.new('RGB',(2*w+2*pad+gap,4*(h+31)+2*pad+25+3*gap),'#f3f6f7')
    draw=ImageDraw.Draw(sheet)
    font=lambda s:ImageFont.truetype('DejaVuSans-Bold.ttf',s)
    for i,title in enumerate(('N2 · Report 5','N2b · Short camera mount')):
        draw.text((pad+i*(w+gap),pad),title,fill='#202d34',font=font(24))
    for j,view in enumerate(views):
        y=pad+32+j*(h+31+gap)
        draw.text((pad,y),view.capitalize(),fill='#202d34',font=font(17))
        for i,n in enumerate(('n2','n2b')):
            with Image.open(RENDERS/f'sensor_bay_{n}_{view}.png') as source:
                panel=ImageOps.contain(source.convert('RGB'),(w,h),Image.Resampling.LANCZOS)
            sheet.paste(panel,(pad+i*(w+gap)+(w-panel.width)//2,y+25))
    sheet.save(RENDERS/'sensor_bay_n2b_compare.png')


if __name__=='__main__':
    action=sys.argv[1]
    if action=='probe':
        sweep_probe()
    elif action=='build':
        assemble(int(sys.argv[2]) if len(sys.argv)>2 else 1)
    elif action=='assemble':
        assemble_exported()
    elif action=='render':
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda view:capture_local('n2b',view),('studio','side','front','top')))
        compare()
