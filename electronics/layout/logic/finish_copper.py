"""Close remaining electrical islands on the filled board using a clearance raster."""
from finish_layout import *
import argparse
import ctypes as ct
from scipy import ndimage as ndi
import numpy as np
import shapely
from collections import Counter
from itertools import groupby
from functools import lru_cache
from PIL import Image,ImageDraw

LAYERS=(F,G1,S,P,G2,B)
SCALE=10
GRID=1/SCALE
NX,NY=110*SCALE+1,112*SCALE+1
SH=(6,NY,NX)
@lru_cache(maxsize=1)
def routing_function():
    function=ct.CDLL(str(WORK/'routing/copper_path.so')).find_path
    u8=np.ctypeslib.ndpointer(dtype=np.uint8,flags='C_CONTIGUOUS')
    ints=np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
    function.argtypes=[ct.c_int,ct.c_int,u8,u8,u8,ints,ct.c_int,ints,ct.c_int]
    return function

def BACKEND(*args):
    return routing_function()(*args)
def diskxy(p):
    return tuple(int(round(v*SCALE)) for v in p)
def polygons(g):
    if g.geom_type=='Polygon':
        if g.area>1e-7:yield g
    else:
        for sub in getattr(g,'geoms',()):yield from polygons(sub)
def paint(arr,g,val,exact=False):
    if g.is_empty:return
    x0,y0,x1,y1=g.bounds
    x0=max(0,int(x0*SCALE)-1);y0=max(0,int(y0*SCALE)-1)
    x1=min(NX,int(math.ceil(x1*SCALE))+2);y1=min(NY,int(math.ceil(y1*SCALE))+2)
    if x1<=x0 or y1<=y0:return
    a=arr[y0:y1,x0:x1]
    if exact or (x1-x0)*(y1-y0)<1600:
        mask=shapely.intersects_xy(g,np.arange(x0,x1)[None,:]*GRID,np.arange(y0,y1)[:,None]*GRID)
    else:
        im=Image.new('L',(x1-x0,y1-y0));draw=ImageDraw.Draw(im)
        def pts(coords):
            return [(round(x*SCALE)-x0,round(y*SCALE)-y0) for x,y in coords]
        for geom in polygons(g):
            draw.polygon(pts(geom.exterior.coords),fill=1)
            for h in geom.interiors:draw.polygon(pts(h.coords),fill=0)
        mask=np.asarray(im)>0
    a[mask]=val

def piece(b,n,l,g,priority):
    # The route begins and ends inside existing copper. Width changes take
    # place at the edge of the pad escape, preserving wide trunk copper.
    for geom in polygons(g):
        z=pcb.ZONE(b);z.SetNet(b.FindNet(n));z.SetLayer(l);z.SetAssignedPriority(priority)
        z.SetLocalClearance(nm(.16));z.SetMinThickness(nm(.16))
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL);z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName(n+' pad connection')
        out=z.Outline();out.NewOutline()
        for x,y in list(geom.exterior.coords)[:-1]:out.Append(vec(x,y))
        for ring in geom.interiors:
            h=out.NewHole(0)
            for x,y in list(ring.coords)[:-1]:out.Append(vec(x,y),0,h)
        b.Add(z)

def save(b):
    group=defaultdict(list)
    for z in list(b.Zones()):
        if z.GetZoneName().endswith('pad connection'):
            group[z.GetNetname(),z.GetLayer(),z.GetAssignedPriority()].append(z)
    for (n,l,pr),zones in group.items():
        if len(zones)<2:continue
        g=unary_union([shape(z.Outline()) for z in zones]).buffer(.0007,quad_segs=2).buffer(-.0007,quad_segs=2).simplify(.0009)
        for z in zones:b.RemoveNative(z)
        piece(b,n,l,g,pr)
    pcb.ZONE_FILLER(b).Fill(b.Zones());pcb.SaveBoard(str(PROJECT/'logic.kicad_pcb'),b)
    shutil.copyfile(BASE/'logic.kicad_pro',PROJECT/'logic.kicad_pro')

class Map:
    def __init__(self,b):
        self.b=b;self.c=Contract(E/'logic')
        self.cond=np.zeros(SH,np.int32);self.zone=np.zeros(SH,np.int32)
        self.hard=np.zeros(SH,np.int32);self.pads=np.zeros(SH,np.int32)
        self.holes=np.zeros((NY,NX),np.int32);self.avoid_via=np.zeros((NY,NX),np.uint8)
        self.keep=np.zeros(SH,np.uint8)
        self.vias=defaultdict(list); self.terms=defaultdict(list);self.info={}
        for f in b.GetFootprints():
            for p in f.Pads():
                n=p.GetNetname();k=int(p.GetNetCode()) if n else -1
                if k>0:self.info[n]=k
                dr=p.GetDrillSize()
                if dr.x:
                    drill=polys_from_drill(p)
                    paint(self.holes,drill,k,True)
                    if n:self.vias[n].append(xy(p))
                for i,l in enumerate(LAYERS):
                    if not p.IsOnLayer(l):continue
                    g=pad_shape(p,l)
                    if g.is_empty:continue
                    # Paste and mask-only shapes carry no electrical terminal.
                    paint(self.cond[i],g,k,True);paint(self.pads[i],g,k,True)
                    if n and (i==0 or not p.IsOnLayer(F)): self.terms[n].append((i,g.representative_point().coords[0],f.GetReference()+'.'+p.GetNumber()))
        for t in b.GetTracks():
            n=t.GetNetname();k=int(t.GetNetCode())
            via=t.Type()==pcb.PCB_VIA_T
            g=objshape(t)
            if via:
                self.vias[n].append(xy(t))
                paint(self.holes,Point(xy(t)).buffer(mm(t.GetDrillValue())/2),k,True)
            for i in (range(6) if via else (LAYERS.index(t.GetLayer()),)):
                paint(self.cond[i],g,k,True)
            if highspeed(n):paint(self.avoid_via,g.buffer(.80),1)
        for z in b.Zones():
            for i,l in enumerate(LAYERS):
                if not z.IsOnLayer(l):continue
                if z.GetIsRuleArea():
                    if z.GetDoNotAllowTracks():paint(self.keep[i],shape(z.Outline()),1)
                    if z.GetDoNotAllowVias():paint(self.avoid_via,shape(z.Outline()).buffer(.32),1)
                    continue
                n=z.GetNetname();g=polys(z.GetFilledPolysList(l))
                paint(self.zone[i],g,int(z.GetNetCode()))
                # Preserve high-current collectors. The broad distribution
                # planes outside these landings can refill around a branch.
                if (i==0 and z.GetAssignedPriority()>=104) or z.GetZoneName().endswith('pad connection') and z.GetAssignedPriority()>=140:
                    paint(self.hard[i],g,int(z.GetNetCode()))
        self.drill_dist=ndi.distance_transform_edt(self.holes==0)*GRID
    def own(self,k):
        return (self.cond==k)|(self.zone==k)
    def components(self,n):
        k=self.info[n];own=self.own(k)
        # Conducting sheets touch through plated drills only.
        structure=np.zeros((3,3,3),bool);structure[1]=True
        lab,nc=ndi.label(own,structure=structure)
        root=np.arange(nc+1,dtype=np.int32)
        def head(k):
            while root[k]!=k:k=root[k]
            return k
        for pt in self.vias[n]:
            x,y=diskxy(pt); ids=lab[:,y,x];ids=ids[ids>0]
            if len(ids)>1:
                a=head(ids[0])
                for j in ids[1:]:root[head(j)]=a
        for i in range(1,nc+1):root[i]=head(i)
        lab=root[lab]
        grouped=defaultdict(list)
        for li,pt,name in self.terms[n]:
            x,y=diskxy(pt);key=lab[li,y,x]
            if key:grouped[key].append(name)
        return lab,grouped
    def legal(self,n,width,power):
        k=self.info[n];nc=self.c.classes[n];clr=max(.16,nc['clearance'])
        # Half a grid diagonal bounds the sampling distance at an edge.
        foreign=(self.cond!=0)&(self.cond!=k)
        out=np.zeros(SH,np.uint8)
        near=np.zeros((NY,NX),bool)
        near=ndi.distance_transform_edt(self.pads[0]!=k)*GRID<2.5
        holeclear=ndi.distance_transform_edt((self.holes==0)|(self.holes==k))*GRID
        viaok=np.ones((NY,NX),bool)
        for li in range(6):
            dist=ndi.distance_transform_edt(~foreign[li])*GRID
            local=np.where(near,.10,width/2) if power and li==0 else width/2
            # The .08 mm allowance includes quantization and diagonal interpolation.
            keepclear=ndi.distance_transform_edt(self.keep[li]==0)*GRID
            avail=(dist>=clr+local+.081)&(holeclear>=.30+local+.08)&(keepclear>=local+.10)
            if li in (1,4):avail &= (self.zone[li]==k) if n==GND else False
            edge=math.ceil((.38+width/2)*SCALE)
            avail[:edge,:]=False;avail[-edge:,:]=False;avail[:,:edge]=False;avail[:,-edge:]=False
            if n.endswith('_SW') and li!=0:avail[:]=False
            copper=(self.hard[li]!=0)&(self.hard[li]!=k)
            # A terminal buried in a distribution pour needs an antipad at its local escape.
            avail &= ~copper | near
            out[li]=avail
            out[li]+=((copper & avail)*np.uint8(25))
            if li==3 or li==5:
                out[li]+=((self.zone[li]>0)&(self.zone[li]!=k)&avail)*np.uint8(12)
            viaok &= (dist>=.30+clr+.081)&(~copper|near)
        # Outer annuli must clear drill edges and solderable pad surfaces.
        viaok &= (self.drill_dist>=.30+.30+.08)&(self.avoid_via==0)
        viaok &= ndi.distance_transform_edt(self.pads[0]==0)*GRID>=.40+.075
        return out,viaok.astype(np.uint8),near
    def apply(self,n,path,width,power,near):
        k=self.info[n]; groups=[]
        for li,grp in groupby(path,key=lambda q:q[0]):
            pts=list(grp);groups.append((li,[(x*GRID,y*GRID) for _,y,x in pts]))
        for i,(li,line) in enumerate(groups):
            if i:
                x,y=line[0];v=pcb.PCB_VIA(self.b);v.SetPosition(vec(x,y));v.SetWidth(nm(.60));v.SetDrill(nm(.30))
                v.SetLayerPair(F,B);v.SetNet(self.b.FindNet(n));self.b.Add(v);self.vias[n].append((x,y))
                for layer in self.cond:paint(layer,Point(x,y).buffer(.30),k,True)
                paint(self.holes,Point(x,y).buffer(.15),k,True)
            if len(line)<2:continue
            def narrow(pt):
                x,y=diskxy(pt)
                return power and li==0 and near[y,x]
            segs=list(zip(line,line[1:]))
            for small,items in groupby(segs,key=lambda s:narrow(s[0]) or narrow(s[1])):
                points=list(items); coords=[points[0][0]]+[p[1] for p in points]
                linepoly=LineString(coords).simplify(.015)
                w=.20 if small else width
                geom=linepoly.buffer(w/2,quad_segs=8)
                if small:
                    piece(self.b,n,LAYERS[li],geom,160)
                else:
                    for a,bb in zip(linepoly.coords,list(linepoly.coords)[1:]):
                        t=pcb.PCB_TRACK(self.b);t.SetStart(vec(*a));t.SetEnd(vec(*bb));t.SetWidth(nm(w))
                        t.SetLayer(LAYERS[li]);t.SetNet(self.b.FindNet(n));self.b.Add(t)
                paint(self.cond[li],geom,k,True)
        if len(groups)>1:self.drill_dist=ndi.distance_transform_edt(self.holes==0)*GRID
    def route(self,n):
        c=self.c.classes[n];power=c['method'] in ('pour','plane')
        width=c['width']
        lab,groups=self.components(n)
        if len(groups)<=1:return 0,[]
        legal,viaok,near=self.legal(n,width,power)
        keys=sorted(groups,key=lambda j:(-len(groups[j]),j))
        root=keys[0];goal=lab==root;missed=[];count=0
        for key in keys[1:]:
            if np.any(goal&(lab==key)):continue
            # Begin within the disconnected conductor and stop well inside the
            # destination conductor. A new branch can also meet a previous branch.
            start=(lab==key)&(legal>0)
            src=np.flatnonzero(start).astype(np.int32)
            if not len(src):
                missed.extend(groups[key]);continue
            buf=np.empty(32000,np.int32)
            dest=np.ascontiguousarray(goal.astype(np.uint8))
            how=BACKEND(NX,NY,legal,viaok,dest,src,len(src),buf,len(buf))
            if how<=0:
                missed.extend(groups[key]);continue
            line=list(zip(*np.unravel_index(buf[:how],SH)))
            self.apply(n,line,width,power,near)
            goal|=lab==key
            for li,y,x in line:goal[li,y,x]=True
            count+=1
        return count,missed

def polys_from_drill(p):
    # A slotted pad's long axis rotates with its footprint.
    d=p.GetDrillSize();dx,dy=mm(d.x),mm(d.y);x,y=xy(p)
    if abs(dx-dy)<1e-6:return Point(x,y).buffer(dx/2)
    a=math.radians(p.GetOrientationDegrees()+(90 if dy>dx else 0))
    r=abs(dx-dy)/2;vx,vy=r*math.cos(a),-r*math.sin(a)
    return band(min(dx,dy),(x-vx,y-vy),(x+vx,y+vy))
def clean(b,drc):
    byid={t.m_Uuid.AsString():t for t in b.GetTracks()}
    removed=set()
    for err in drc['violations']:
        if err['severity']!='error':continue
        for item in err['items']:
            uid=item['uuid'];t=byid.get(uid)
            if t is not None and uid not in removed and t.Type()!=pcb.PCB_VIA_T and not highspeed(t.GetNetname()):
                b.RemoveNative(t);removed.add(uid);break
    print('removed conflicting segments',len(removed),flush=True)
def main():
    arg=argparse.ArgumentParser();arg.add_argument('drc',type=Path);arg.add_argument('--nets',nargs='*');arg.add_argument('--clean-only',action='store_true')
    a=arg.parse_args();b=pcb.LoadBoard(str(PROJECT/'logic.kicad_pcb'));r=json.loads(a.drc.read_text())
    clean(b,r);pcb.ZONE_FILLER(b).Fill(b.Zones())
    if not a.clean_only:
        maps=Map(b);ordered=list(a.nets or maps.c.classes)
        ordered.sort(key=lambda n:(maps.c.classes[n]['method']=='track',-maps.c.classes[n]['width'],n))
        total=0
        for n in ordered:
            if n not in maps.info or highspeed(n):continue
            added,missed=maps.route(n);total+=added
            if added or missed:print(n,added,'remaining',missed,flush=True)
        print('connections',total,flush=True)
    save(b)
if __name__=='__main__':main()
