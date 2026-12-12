from scenes import *
from PIL import Image,ImageDraw,ImageFont
import trimesh
from functools import lru_cache
from shapely.geometry import Polygon,box as rect
from shapely import union_all
from shapely.geometry.polygon import orient
from views import font
E=D/'meshes'
E.mkdir(exist_ok=True)
def path_key(path):
    p=Path(path)
    return E/(p.parent.name+'_'+p.stem+'.obj')
def export(p):
    f=path_key(p)
    if f.is_file() and f.stat().st_mtime>=Path(p).stat().st_mtime:return
    cli('mesh_'+f.stem,['run','--in',p,'--out',f,'--chord','.11','--quiet','--allow-errors'])
def sets():
    original_boards=[insert(ROOT/'build/board_stack.sc','OriginalBoards')]
    return [original('Today')+original_boards,original('V2')+original_boards,body()]
def prepare():
    paths={q['params']['path'] for c in sets() for q in c}
    paths.add(str(D/'Exterior.sc'))
    with ThreadPoolExecutor(2) as ex:list(ex.map(export,paths))
@lru_cache(None)
def obj(path):
    # OBJ records preserve distinct solids even when they share a finish.
    v=[];groups={};name=''
    for s in path_key(path).open():
        if s.startswith('o '):name=s[2:].strip();groups[name]=[]
        if s.startswith('v '):v.append(np.fromstring(s[2:],sep=' '))
        if s.startswith('f '):groups[name].append([int(k.split('/')[0])-1 for k in s[2:].split()])
    a=np.asarray(v);out={}
    for n,f in groups.items():
        fs=np.asarray(f);idx,local=np.unique(fs,return_inverse=True)
        out[n]=trimesh.Trimesh(vertices=a[idx],faces=local.reshape(fs.shape),process=True)
    return out
def mounted(q):
    p=q['params'];a=np.eye(4);a[:3]=np.array(p.get('matrix',mtx())).reshape(3,4)
    for n,g in obj(p['path']).items():
        if np.allclose(a,np.eye(4)):yield n,g
        else:yield n,g.copy().apply_transform(a)
def polygons(mesh,axis,at):
    n=np.eye(3)[axis];origin=n*at
    if mesh.bounds[0,axis]>=at or mesh.bounds[1,axis]<=at:return []
    p=mesh.section(plane_origin=origin,plane_normal=n)
    if p is None:return []
    result=Polygon()
    for loop in p.discrete:
        poly=Polygon(np.delete(loop,axis,axis=1)).buffer(0)
        if poly.area>.005:result=result.symmetric_difference(poly)
    return ([result] if result.geom_type=='Polygon' else list(result.geoms)) if not result.is_empty else []
def paint(n):
    low=n.lower()
    if 'pack' in low and 'receiver' not in low and 'door' not in low:return '#c77946'
    if any(s in low for s in ['board','pcb','fuse','plug','heatsink','pdn','standoff','capacitor','supply']):return '#628778'
    if any(s in low for s in ['lidar','laser','optic','sensor','camera']):return '#576473'
    if any(s in low for s in ['cover','neck','cradle','enclosure','door']):return '#c1b69e'
    return '#7d929c'
def draw():
    tags=['Today','V2 side beam','Body proposal'];w=805;h=1020;im=Image.new('RGB',(3*w,h),'#f8f8f4');d=ImageDraw.Draw(im)
    def label(xy,txt,size=18,b=False):d.text(xy,txt,font=font(size,b),fill='#233946')
    for col,c in enumerate(sets()):
        xbase=col*w;label((xbase+23,16),tags[col],32,True)
        for axis,ybase in [(0,75),(1,570)]:
            at=(57 if col==2 else 51) if axis==0 else 0
            title=f'Transverse   ·   X = +{at} mm' if axis==0 else 'Longitudinal   ·   Y = 0 mm'
            label((xbase+24,ybase),title,21,True)
            scale=2.18 if axis==0 else 1.46; xmid=0 if axis==0 else 63
            def xy(p):return (round(xbase+w*.5+(p[0]-xmid)*scale),round(ybase+(323 if axis==0 else 276)-p[1]*scale))
            for q in c:
                for name,mesh in mounted(q):
                    for poly in polygons(mesh,axis,at+.003):
                        comp=Image.new('RGBA',im.size,(0,0,0,0));g=ImageDraw.Draw(comp)
                        g.polygon([xy(t) for t in poly.exterior.coords],fill=paint(name),outline='#344650',width=1)
                        for hole in poly.interiors:g.polygon([xy(t) for t in hole.coords],fill=(0,0,0,0),outline='#344650',width=1)
                        im.paste(comp,mask=comp.getchannel('A'))
            def note(p,t,where):
                sx,sy=xy(p);ex=xbase+where[0];ey=ybase+where[1]
                g=ImageDraw.Draw(im);f=font(16);ww=g.textlength(t,font=f);e=ex if sx<ex else ex+ww
                g.line([(sx,sy),(e,ey+9)],fill='#415761',width=2);g.ellipse([sx-3,sy-3,sx+3,sy+3],fill='#ae6437')
                g.rectangle((ex-2,ey-2,ex+ww+2,ey+20),fill='#f8f8f4');g.text((ex,ey),t,font=f,fill='#233946')
            if axis==0:
                note((25,-19),'12 Ah pack' if col==2 else '8 Ah pack',(530,422))
                note((107 if col==2 else 58,51),'Carrier' if col==2 else 'Deck',(655,136))
                if col:note((-99,-5),'Hollow side beam',(18,400))
                label((xbase+35,ybase+454),'−Y',15);label((xbase+w-60,ybase+454),'+Y',15)
            else:
                for s,l in [(-1,'Rear pack'),(1,'Front pack')]:note((s*at if at else s*(57 if col==2 else 51),-19),l,(220 if s<0 else 485,373))
                label((xbase+24,984),'Side beam lies outside this cut.' if col else 'Body centreline',16)
        if col:d.line((xbase,0,xbase,h),fill='#bac6c9',width=2)
    im.save(ROOT/'renders/body2_sections.png')
if __name__=='__main__':
    prepare();draw()
