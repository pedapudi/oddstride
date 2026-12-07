#!/usr/bin/env python3
"""Route the generated board directly with the C++ multi-layer A* engine."""
from __future__ import annotations
import ctypes as ct
import math, time
from shapely.geometry import LineString, Point
from common import *

GRID=.05

class Engine:
    def __init__(self,c,b):
        library=ROOT/'build/libdirect_router.so'
        if not library.exists() or library.stat().st_mtime<(ROOT/'router.cpp').stat().st_mtime:
            run(['cmake','-S',ROOT,'-B',ROOT/'build']);run(['cmake','--build',ROOT/'build','-j','24'])
        self.lib=ct.CDLL(str(library)); self.c=c; self.b=b; self.expanded=0
        ptr=ct.c_void_p; i=ct.c_int; d=ct.c_double; ip=ct.POINTER(i); dp=ct.POINTER(d)
        signatures={
          'router_new':([d,d,d],ptr),'router_free':([ptr],None),
          'router_poly':([ptr,i,i,d,dp,i,i,i],None),
          'router_segment':([ptr,i,i,d,d,d,d,d,d,i],None),
          'router_clear_segment':([ptr,i,i,i,d,d,d,d,d,d],i),
          'router_clear_via':([ptr,i,d,d,d,d,d],i),
          'router_search':([ptr,i,i,d,d,d,d,ip,i,ip,i,i,d,i,d,d,ip,i,ip],i)}
        for name,(args,ret) in signatures.items():
            fn=getattr(self.lib,name);fn.argtypes=args;fn.restype=ret
        self.ptr=self.lib.router_new(*c.config['size_mm'],GRID)
        for fp in b.GetFootprints():
            for p in fp.Pads():
                net=p.GetNetCode() if p.GetNetname() in c.classes else -1
                clearance=c.classes.get(p.GetNetname(),{}).get('clearance',.16)
                for li,layer in enumerate(LAYERS):
                    if p.IsOnLayer(layer):
                        thermal=c.config.get('thermal_vias',False) and p.GetAttribute()==pcb.PAD_ATTRIB_SMD and min(mm(p.GetSize().x),mm(p.GetSize().y))>=1.0
                        self.poly(pad_shape(p,layer),net,li,clearance,pad=not thermal)
                    dr=p.GetDrillSize()
                    if dr.x:
                        # Capsule covers circular and slotted drills in their actual orientation.
                        a=mm(dr.x);h=mm(dr.y); angle=math.radians(p.GetOrientationDegrees())
                        extension=abs(a-h)/2
                        if h>a: angle+=math.pi/2
                        dx=extension*math.cos(angle);dy=-extension*math.sin(angle)
                        x,y=mm(p.GetPosition().x),mm(p.GetPosition().y)
                        self.segment(net,li,.3,min(a,h)/2,(x-dx,y-dy),(x+dx,y+dy),2)
        for z in b.Zones():
            if z.GetIsRuleArea():
                for li,l in enumerate(LAYERS):
                    if z.IsOnLayer(l) and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()): self.poly(shape(z.Outline()),-1,li,0,kind=3)
        # layout.json fence_pours (opt-in): the filled pours of these nets are obstacles to other nets, so a new route
        # cannot split a pour that carries a current path; tracks already inside a pour stay as they are.
        fence=set(c.config.get('fence_pours',[]))
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetname() not in fence: continue
            for li,l in enumerate(LAYERS):
                if z.IsOnLayer(l): self.poly(shape(z.GetFilledPolysList(l)),z.GetNetCode(),li,c.classes[z.GetNetname()]['clearance'])
        # layout.json fence_pours_tracks (opt-in): the same for tracks only, with each fill eroded by fence_erode_mm. Vias
        # may pass (a via punches a hole, a track cuts a pour), and the erosion leaves room at the rim of each pour hole
        # for a pad inside a pour to reach its via, so parts that sit in a pour are not shut in.
        erode=c.config.get('fence_erode_mm',.5)
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetname() not in set(c.config.get('fence_pours_tracks',[])): continue
            for li,l in enumerate(LAYERS):
                if z.IsOnLayer(l): self.poly(shape(z.GetFilledPolysList(l)).buffer(-erode),-1,li,0,kind=4)
        for t in b.GetTracks(): self.add_track(t)

    def close(self):
        if self.ptr: self.lib.router_free(self.ptr); self.ptr=None

    def poly(self,geom,net,layer,clearance,pad=False,kind=0):
        if geom.is_empty: return
        for p in ([geom] if geom.geom_type=='Polygon' else geom.geoms):
            coords=list(p.exterior.coords)[:-1]
            data=(ct.c_double*(len(coords)*2))(*[v for xy in coords for v in xy])
            self.lib.router_poly(self.ptr,net,layer,clearance,data,len(coords),kind,int(pad))

    def segment(self,net,layer,clearance,radius,a,b,kind=1):
        self.lib.router_segment(self.ptr,net,layer,clearance,radius,*a,*b,kind)

    def clear(self,net,layer,width,clearance,a,b,secondary=-1):
        return bool(self.lib.router_clear_segment(self.ptr,net,secondary,layer,width/2,clearance,*a,*b))

    def add_track(self,t):
        net=t.GetNetCode(); nc=self.c.classes[t.GetNetname()]
        if t.Type()==pcb.PCB_VIA_T:
            p=t.GetPosition(); xy=(mm(p.x),mm(p.y))
            for li in range(6):
                self.segment(net,li,nc['clearance'],mm(t.GetWidth(pcb.F_Cu))/2,xy,xy)
                self.segment(net,li,.3,mm(t.GetDrillValue())/2,xy,xy,2)
        else:
            a=t.GetStart(); b=t.GetEnd(); li=LAYERS.index(t.GetLayer())
            self.segment(net,li,nc['clearance'],mm(t.GetWidth())/2,(mm(a.x),mm(a.y)),(mm(b.x),mm(b.y)))

    def seeds(self,pad,layers=63):
        # Exact pad polygons determine legal endpoints. No pad is shrunk or renumbered.
        seeds=set(); pos=pad.GetPosition(); cx=round(mm(pos.x)/GRID);cy=round(mm(pos.y)/GRID)
        for li,layer in enumerate(LAYERS):
            if not pad.IsOnLayer(layer) or not (layers&(1<<li)): continue
            poly=pad_shape(pad,layer)
            if poly.is_empty: continue
            x0,y0,x1,y1=poly.bounds
            if poly.covers(Point(cx*GRID,cy*GRID)): seeds.add((cx,cy,li))
            # Endpoints near the pad perimeter help escape narrow fine-pitch pads.
            for x in range(math.ceil(x0/GRID),math.floor(x1/GRID)+1,2):
                for y in range(math.ceil(y0/GRID),math.floor(y1/GRID)+1,2):
                    if poly.covers(Point(x*GRID,y*GRID)): seeds.add((x,y,li))
        return seeds

    def search(self,net,nc,sources,targets,mask=45,secondary=-1,deadline=None):
        if not sources or not targets: return None,'no pad escape cells'
        sa=(ct.c_int*(len(sources)*3))(*[v for p in sorted(sources) for v in p])
        ta=(ct.c_int*(len(targets)*3))(*[v for p in sorted(targets) for v in p])
        result=(ct.c_int*(150000*3))(); expanded=ct.c_int()
        statuses={0:'no legal path',-1:'expansion limit',-2:'search time limit',-3:'path capacity'}
        for padding in (2.5,8,150):
            remaining=deadline-time.monotonic() if deadline else 45
            if remaining<=0: return None,'board time limit'
            count=self.lib.router_search(self.ptr,net,secondary,nc['width'],nc['clearance'],nc['via'],nc['drill'],
                sa,len(sources),ta,len(targets),mask,nc.get('via_cost_mm',2.5),int(self.c.config.get('max_expansions',2_000_000)),min(15,remaining),padding,result,150000,ct.byref(expanded))
            self.expanded+=expanded.value
            if count>0: return [tuple(result[3*i+j] for j in range(3)) for i in range(count)],None
        return None,statuses.get(count,str(count))


def trace(b,eng,net,nc,li,a,d,added):
    if math.dist(a,d)<1e-7: return
    t=pcb.PCB_TRACK(b);t.SetStart(vec(*a));t.SetEnd(vec(*d));t.SetLayer(LAYERS[li]);t.SetWidth(nm(nc['width']));t.SetNet(b.FindNet(net))
    b.Add(t);added.append(t);eng.add_track(t)


def lay(b,eng,name,nc,path,added):
    start=path[0];prev=start;last_direction=None
    for node in path[1:]:
        if node[2]!=prev[2]:
            trace(b,eng,name,nc,start[2],(start[0]*GRID,start[1]*GRID),(prev[0]*GRID,prev[1]*GRID),added)
            v=pcb.PCB_VIA(b);v.SetPosition(vec(node[0]*GRID,node[1]*GRID));v.SetWidth(nm(nc['via']));v.SetDrill(nm(nc['drill']))
            v.SetLayerPair(pcb.F_Cu,pcb.B_Cu);v.SetNet(b.FindNet(name));b.Add(v);added.append(v);eng.add_track(v)
            start=node;last_direction=None
        else:
            direction=(node[0]-prev[0],node[1]-prev[1])
            if last_direction is not None and direction!=last_direction:
                trace(b,eng,name,nc,start[2],(start[0]*GRID,start[1]*GRID),(prev[0]*GRID,prev[1]*GRID),added); start=prev
            last_direction=direction
        prev=node
    trace(b,eng,name,nc,start[2],(start[0]*GRID,start[1]*GRID),(prev[0]*GRID,prev[1]*GRID),added)


def connect_net(c,b,eng,name,pads,added,deadline,escapes):
    nc=c.classes[name]; mask=c.config.get('net_layer_masks',{}).get(name,c.config.get('track_layer_mask',45)) # F.Cu, In2.Cu, In3.Cu, B.Cu; reference planes remain intact. net_layer_masks (opt-in) narrows a net's layers.
    if nc['method']=='plane': mask=63
    unique=[]
    for p in pads:
        if not any(p.GetPosition()==q.GetPosition() and p.GetLayerSet()==q.GetLayerSet() for q in unique): unique.append(p)
    if len(unique)<2: return []
    center=(sum(mm(p.GetPosition().x) for p in unique)/len(unique),sum(mm(p.GetPosition().y) for p in unique)/len(unique))
    first=min(unique,key=lambda p:math.dist(center,(mm(p.GetPosition().x),mm(p.GetPosition().y))))
    tree=escapes.get(first.m_Uuid.AsString(),eng.seeds(first,mask)); left=[p for p in unique if p is not first]; points=[first.GetPosition()]; failed=[]
    while left:
        p=min(left,key=lambda p:min(math.hypot(p.GetPosition().x-t.x,p.GetPosition().y-t.y) for t in points)); left.remove(p)
        sources=escapes.get(p.m_Uuid.AsString(),eng.seeds(p,mask))
        path,reason=eng.search(b.FindNet(name).GetNetCode(),nc,sources,tree,mask,deadline=deadline)
        if path is None:
            failed.append(dict(net=name,ref=p.GetParentFootprint().GetReference(),pad=p.GetNumber(),reason=reason));continue
        lay(b,eng,name,nc,path,added);tree.update(path);tree.update(sources);points.append(p.GetPosition())
    return failed


def connect_power(c,b,eng,name,pads,added,deadline):
    nc=c.classes[name]; net=b.FindNet(name).GetNetCode()
    candidates=[]
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname()!=name: continue
        for li,l in enumerate(LAYERS):
            if not z.IsOnLayer(l): continue
            geom=shape(z.GetFilledPolysList(l))
            polygons=[geom] if geom.geom_type=='Polygon' else list(getattr(geom,'geoms',[]))
            for poly in polygons:
                if not poly.is_empty: candidates.append((poly.area,li,poly))
    if not candidates:
        return connect_net(c,b,eng,name,pads,added,deadline,{})
    _,plane,polygon=max(candidates,key=lambda x:x[0])
    safe=polygon.buffer(-nc['via']/2-.05)
    failed=[]
    for pad in pads:
        xy=(mm(pad.GetPosition().x),mm(pad.GetPosition().y))
        if pad.IsOnLayer(LAYERS[plane]) and polygon.intersects(pad_shape(pad,LAYERS[plane])): continue
        sources=eng.seeds(pad,63)
        targets=set()
        for t in b.GetTracks():
            if t.Type()!=pcb.PCB_VIA_T or t.GetNetname()!=name: continue
            vp=t.GetPosition();vx,vy=mm(vp.x),mm(vp.y)
            if polygon.intersects(Point(vx,vy).buffer(mm(t.GetWidth(pcb.F_Cu))/2-.001)):
                targets.update((round(vx/GRID),round(vy/GRID),li) for li in range(6))
        for radius in [.5,1,1.5,2,3,4,6]:
            for i in range(32):
                angle=2*math.pi*i/32;x=round((xy[0]+radius*math.cos(angle))/GRID);y=round((xy[1]+radius*math.sin(angle))/GRID)
                if safe.covers(Point(x*GRID,y*GRID)): targets.add((x,y,plane))
        path,reason=eng.search(net,nc,sources,targets,63,deadline=deadline)
        if path is None:
            failed.append(dict(net=name,ref=pad.GetParentFootprint().GetReference(),pad=pad.GetNumber(),reason=reason));continue
        lay(b,eng,name,nc,path,added)
    return failed


def fanout(c,b,eng,added,paired):
    escapes={}; warnings=[]
    for fp in b.GetFootprints():
        pads=[p for p in fp.Pads() if p.GetAttribute()==pcb.PAD_ATTRIB_SMD and p.GetNetname() not in paired and p.GetNetname() in c.classes]
        if len(pads)<12: continue
        center=fp.GetPosition(); cx,cy=mm(center.x),mm(center.y)
        peripheral=[p for p in pads if min(mm(p.GetSize().x),mm(p.GetSize().y))<=.32]
        distances=[math.hypot(mm(p.GetPosition().x-q.GetPosition().x),mm(p.GetPosition().y-q.GetPosition().y)) for i,p in enumerate(peripheral) for q in peripheral[i+1:]]
        pitch=min((d for d in distances if d>.05),default=.5);spread=max(1.8,.9/pitch)
        # Only peripheral fine-pitch rows are fanned out. Exposed thermal pads stay native.
        for p in sorted(pads,key=lambda p:p.GetNumber()):
            x,y=mm(p.GetPosition().x),mm(p.GetPosition().y);dx,dy=x-cx,y-cy
            if min(mm(p.GetSize().x),mm(p.GetSize().y))>.32 or max(abs(dx),abs(dy))<1: continue
            nc=c.classes[p.GetNetname()];code=p.GetNetCode();li=5 if fp.IsFlipped() else 0
            horizontal=abs(dx)>abs(dy);sign=1 if (dx if horizontal else dy)>0 else -1
            success=False
            for extra in [2.5,3,3.5,4,4.5]:
                tx=cx+sign*(abs(dx)+extra) if horizontal else cx+dx*spread
                ty=cy+dy*spread if horizontal else cy+sign*(abs(dy)+extra)
                tx,ty=round(tx/GRID)*GRID,round(ty/GRID)*GRID
                # Begin outward from the pad before spreading tangentially.
                mid=(x+sign*.4,y) if horizontal else (x,y+sign*.4)
                if not eng.lib.router_clear_via(eng.ptr,code,nc['via'],nc['clearance'],nc['drill'],tx,ty): continue
                if not eng.clear(code,li,nc['width'],nc['clearance'],(x,y),mid): continue
                if not eng.clear(code,li,nc['width'],nc['clearance'],mid,(tx,ty)): continue
                trace(b,eng,p.GetNetname(),nc,li,(x,y),mid,added)
                trace(b,eng,p.GetNetname(),nc,li,mid,(tx,ty),added)
                v=pcb.PCB_VIA(b);v.SetPosition(vec(tx,ty));v.SetWidth(nm(nc['via']));v.SetDrill(nm(nc['drill']));v.SetLayerPair(pcb.F_Cu,pcb.B_Cu);v.SetNet(b.FindNet(p.GetNetname()))
                b.Add(v);added.append(v);eng.add_track(v)
                escapes[p.m_Uuid.AsString()]={(round(tx/GRID),round(ty/GRID),layer) for layer in (0,2,3,5)}
                success=True;break
            if not success: warnings.append(f'{fp.GetReference()}.{p.GetNumber()}: no precomputed dogbone; maze escape remains enabled')
    # Reserve an outward via escape for passive pads before long tracks can fence them in.
    for fp in b.GetFootprints():
        pads=list(fp.Pads())
        if len(pads)!=2 or any(p.GetAttribute()!=pcb.PAD_ATTRIB_SMD for p in pads): continue
        if any(p.GetNetname() not in c.classes or p.GetNetname() in paired for p in pads): continue
        part=c.byref[fp.GetReference()]
        hosts=[f for f in b.GetFootprints() if c.byref[f.GetReference()]['subsystem']==part['subsystem'] and len(list(f.Pads()))>=12]
        if not hosts: continue
        host=min(hosts,key=lambda f:math.hypot(fp.GetPosition().x-f.GetPosition().x,fp.GetPosition().y-f.GetPosition().y))
        dx=mm(fp.GetPosition().x-host.GetPosition().x);dy=mm(fp.GetPosition().y-host.GetPosition().y)
        horizontal=abs(dx)>abs(dy);sign=1 if (dx if horizontal else dy)>0 else -1
        for p in pads:
            nc=c.classes[p.GetNetname()];code=p.GetNetCode();li=5 if fp.IsFlipped() else 0
            x,y=mm(p.GetPosition().x),mm(p.GetPosition().y)
            for distance in [1,1.25,1.5,2]:
                tx=x+sign*distance if horizontal else x;ty=y if horizontal else y+sign*distance
                tx,ty=round(tx/GRID)*GRID,round(ty/GRID)*GRID
                if not eng.lib.router_clear_via(eng.ptr,code,nc['via'],nc['clearance'],nc['drill'],tx,ty): continue
                if not eng.clear(code,li,nc['width'],nc['clearance'],(x,y),(tx,ty)): continue
                trace(b,eng,p.GetNetname(),nc,li,(x,y),(tx,ty),added)
                v=pcb.PCB_VIA(b);v.SetPosition(vec(tx,ty));v.SetWidth(nm(nc['via']));v.SetDrill(nm(nc['drill']));v.SetLayerPair(pcb.F_Cu,pcb.B_Cu);v.SetNet(b.FindNet(p.GetNetname()))
                b.Add(v);added.append(v);eng.add_track(v)
                escapes[p.m_Uuid.AsString()]={(round(tx/GRID),round(ty/GRID),layer) for layer in (0,2,3,5)}
                break
    return escapes,warnings


def corners(points):
    points=[p for i,p in enumerate(points) if i==0 or p!=points[i-1]]
    out=[points[0]]
    for a,b in zip(points[1:],points[2:]+[None]):
        if b:
            p=out[-1]
            if abs((a[0]-p[0])*(b[1]-a[1])-(a[1]-p[1])*(b[0]-a[0]))<1e-8 and (a[0]-p[0])*(b[0]-a[0])+(a[1]-p[1])*(b[1]-a[1])>0: continue
        out.append(a)
    return out


def route_pair(c,b,eng,pair,byn,added,deadline):
    names=pair['nets']; pp=[byn[n] for n in names]
    if any(len(p)!=2 for p in pp): return dict(name=pair.get('name',names),ok=False,reason='coupled routing requires two endpoints per net')
    nc=c.classes[names[0]]; gap=pair.get('gap_mm',.2); sep=nc['width']+gap
    if abs(c.classes[names[1]]['width']-nc['width'])>1e-6: return dict(name=names,ok=False,reason='unequal pair widths')
    def xy(p): return (mm(p.GetPosition().x),mm(p.GetPosition().y))
    a0,a1=sorted([xy(p) for p in pp[0]])
    b0,b1=sorted([xy(p) for p in pp[1]],key=lambda p:math.dist(p,a0))
    start=((a0[0]+b0[0])/2,(a0[1]+b0[1])/2);end=((a1[0]+b1[0])/2,(a1[1]+b1[1])/2)
    li=LAYER_NAMES.index(pair.get('layer','F.Cu'))
    if not all(p.IsOnLayer(LAYERS[li]) for p in pp[0]+pp[1]): return dict(name=names,ok=False,reason='pair endpoints do not share requested layer')
    center_nc={**nc,'width':2*nc['width']+gap,'via':0}
    code=b.FindNet(names[0]).GetNetCode(); secondary=b.FindNet(names[1]).GetNetCode()
    def heading(a,d,toward):
        dx,dy=d[0]-a[0],d[1]-a[1];length=math.hypot(dx,dy)
        if length<1e-8: raise ValueError('coincident differential pads')
        direction=(dy/length,-dx/length)
        if direction[0]*toward[0]+direction[1]*toward[1]<0: direction=(-direction[0],-direction[1])
        return direction
    direction=(end[0]-start[0],end[1]-start[1])
    hs=heading(a0,b0,direction);he=heading(a1,b1,direction)
    launch=pair.get('launch_mm',1.0)
    begin=(start[0]+launch*hs[0],start[1]+launch*hs[1]);finish=(end[0]-launch*he[0],end[1]-launch*he[1])
    if not eng.clear(code,li,center_nc['width'],nc['clearance'],start,begin,secondary) or not eng.clear(code,li,center_nc['width'],nc['clearance'],finish,end,secondary):
        return dict(name=names,ok=False,reason='differential launch blocked')
    path,reason=eng.search(code,center_nc,{(round(begin[0]/GRID),round(begin[1]/GRID),li)},
        {(round(finish[0]/GRID),round(finish[1]/GRID),li)},1<<li,secondary,deadline)
    if path is None: return dict(name=names,ok=False,reason=reason)
    center=LineString(corners([start]+[(p[0]*GRID,p[1]*GRID) for p in path]+[end]))
    lanes=[center.offset_curve(d,join_style=2) for d in [sep/2,-sep/2]]
    if any(l.geom_type!='LineString' or l.is_empty for l in lanes): return dict(name=names,ok=False,reason='offset centerline failed')
    if Point(a0).distance(lanes[0])>Point(a0).distance(lanes[1]): lanes.reverse()
    coords=[]
    for lane,a,d in zip(lanes,[a0,b0],[a1,b1]):
        pts=list(lane.coords)
        if math.dist(pts[0],a)>math.dist(pts[-1],a): pts.reverse()
        coords.append(corners([a]+pts+[d]))
    lengths=[LineString(p).length for p in coords]; skew=abs(lengths[0]-lengths[1]); tolerance=pair.get('tolerance_mm',.1)
    # Add a checked triangular tuning excursion to the shorter lane when needed.
    if skew>tolerance:
        k=0 if lengths[0]<lengths[1] else 1; points=coords[k]; code_k=b.FindNet(names[k]).GetNetCode()
        fixed=LineString(coords[1-k]);success=False
        for index in sorted(range(len(points)-1),key=lambda i:-math.dist(points[i],points[i+1])):
            a,d=points[index:index+2]; length=math.dist(a,d)
            if length<.5: continue
            height=math.sqrt(((length+skew)/2)**2-(length/2)**2)
            for sign in [-1,1]:
                mid=((a[0]+d[0])/2-sign*(d[1]-a[1])/length*height,(a[1]+d[1])/2+sign*(d[0]-a[0])/length*height)
                candidate=points[:index+1]+[mid]+points[index+1:]
                if LineString(candidate).distance(fixed)<sep-.002: continue
                if all(eng.clear(code_k,li,nc['width'],nc['clearance'],u,v,secondary if k==0 else code) for u,v in zip(candidate,candidate[1:])):
                    coords[k]=candidate;success=True;break
            if success: break
        if not success:
            dump(c.out/'pair-tuning-failure.json',dict(nets=names,coordinates=coords,lengths_mm=lengths))
            return dict(name=names,ok=False,reason=f'no room for length tuning: skew {skew:.3f} mm')
    if LineString(coords[0]).distance(LineString(coords[1]))<sep-.002:
        return dict(name=names,ok=False,reason='pair clearance at launch or bend below requested gap')
    # Check both lanes before committing either.
    for name,points in zip(names,coords):
        net=b.FindNet(name).GetNetCode()
        for a,d in zip(points,points[1:]):
            if not eng.clear(net,li,nc['width'],nc['clearance'],a,d,secondary if name==names[0] else code):
                return dict(name=names,ok=False,reason='lane or launch blocked')
    for name,points in zip(names,coords):
        for a,d in zip(points,points[1:]): trace(b,eng,name,nc,li,a,d,added)
    lengths=[LineString(p).length for p in coords]
    return dict(name=pair.get('name',names),nets=names,ok=True,lengths_mm=lengths,initial_skew_mm=skew,tuning_added_mm=skew if skew>tolerance else 0,skew_mm=abs(lengths[0]-lengths[1]),tolerance_mm=tolerance,layer=LAYER_NAMES[li],gap_mm=gap)


def finish_copper(c,b):
    fill(b);pcb.SaveBoard(str(output(c.pcb)),b)
    path=output(c.out/'routing-drc.json')
    run(['kicad-cli','pcb','drc','--format','json','--schematic-parity','--severity-all','-o',path,c.pcb])
    data=json.loads(path.read_text())
    removed=0
    # Removing unused vias can remove an isolated pour island, exposing another unused via.
    for _ in range(8):
        dangling={item['uuid'] for v in data['violations'] if v['type']=='via_dangling' for item in v['items']}
        if not dangling: break
        count=0
        for t in list(b.GetTracks()):
            if t.Type()==pcb.PCB_VIA_T and t.m_Uuid.AsString() in dangling:
                b.RemoveNative(t);removed+=1;count+=1
        if not count: break
        fill(b);pcb.SaveBoard(str(output(c.pcb)),b)
        run(['kicad-cli','pcb','drc','--format','json','--schematic-parity','--severity-all','-o',path,c.pcb])
        data=json.loads(path.read_text())
    data['source']=c.pcb.name;dump(path,data)
    return data,removed


def route_open(c,b,eng,report,deadline,added):
    """Finisher: join only the islands a KiCad DRC report lists as unconnected, keeping all copper.
    Each pair is searched from its pad to the other item (pad, track, via or zone fill near the pad)."""
    items={}
    for fp in b.GetFootprints():
        for p in fp.Pads(): items[p.m_Uuid.AsString()]=p
    for t in b.GetTracks(): items[t.m_Uuid.AsString()]=t
    for z in b.Zones(): items[z.m_Uuid.AsString()]=z
    g=lambda v:round(v/GRID)
    def targets(o,near,mask):
        if isinstance(o,pcb.PAD): return o
        if o.Type()==pcb.PCB_VIA_T: p=o.GetPosition(); return {(g(mm(p.x)),g(mm(p.y)),li) for li in range(6) if mask&(1<<li)}
        if isinstance(o,pcb.ZONE):
            out=set()
            for li,l in enumerate(LAYERS):
                if not (mask&(1<<li)) or not o.IsOnLayer(l): continue
                area=shape(o.GetFilledPolysList(l)).buffer(-.3).intersection(Point(*near).buffer(8))
                if area.is_empty: continue
                x0,y0,x1,y1=area.bounds
                for x in range(g(x0),g(x1)+1,4):
                    for y in range(g(y0),g(y1)+1,4):
                        if area.contains(Point(x*GRID,y*GRID)): out.add((x,y,li))
            return out
        li=LAYERS.index(o.GetLayer()); a,d=o.GetStart(),o.GetEnd()
        pts=[(mm(a.x),mm(a.y)),(mm(d.x),mm(d.y))]; n=max(1,int(math.dist(*pts)/GRID))
        lays=[li] if mask&(1<<li) else [k for k in range(6) if mask&(1<<k)]   # off-mask track: its vias' points
        if len(lays)>1: return {(g(x),g(y),k) for x,y in pts for k in lays}
        return {(g(pts[0][0]+(pts[1][0]-pts[0][0])*k/n),g(pts[0][1]+(pts[1][1]-pts[0][1])*k/n),li) for k in range(n+1)}
    pairs=[]
    for u in report.get('unconnected_items',[]):
        o=[items.get(i['uuid']) for i in u['items']]
        if None in o or len(o)!=2: continue
        if not isinstance(o[0],pcb.PAD): o.reverse()
        pairs.append(o)
    pairs.sort(key=lambda o:math.dist(*[(mm(x.GetPosition().x),mm(x.GetPosition().y)) for x in o]) if not isinstance(o[1],pcb.ZONE) else 0)
    failed=[]
    for a,o in pairs:
        name=a.GetNetname(); nc=c.classes[name]; mask=63 if nc['method']=='plane' else c.config.get('net_layer_masks',{}).get(name,c.config.get('track_layer_mask',45))
        if isinstance(a,pcb.ZONE) and isinstance(o,pcb.ZONE):
            failed.append(dict(net=name,ref='-',pad='-',reason='both items are zones'));continue
        if isinstance(a,pcb.ZONE): a,o=o,a
        pos=(mm(a.GetPosition().x),mm(a.GetPosition().y))
        other_pos=(mm(o.GetPosition().x),mm(o.GetPosition().y))
        src=targets(a,other_pos,mask); tg=targets(o,pos,mask)
        src=eng.seeds(src,mask) if isinstance(src,pcb.PAD) else src
        tg=eng.seeds(tg,mask) if isinstance(tg,pcb.PAD) else tg
        path,reason=eng.search(b.FindNet(name).GetNetCode(),nc,src,tg,mask,deadline=deadline) if src and tg else (None,'no endpoint on routing layers')
        if path is None:
            ref,pad=(a.GetParentFootprint().GetReference(),a.GetNumber()) if isinstance(a,pcb.PAD) else ('-','-')
            failed.append(dict(net=name,ref=ref,pad=pad,reason=reason));continue
        lay(b,eng,name,nc,path,added)
    return failed


def main():
    parser=load_arg(__doc__);parser.add_argument('--seconds',type=float,default=840);parser.add_argument('--attempts',type=int,default=4);parser.add_argument('--grid',type=float,choices=[.025,.05],default=.05)
    parser.add_argument('--open-from',type=Path,help='finisher: join only the unconnected items of this KiCad DRC JSON (needs keep_tracks)')
    a=parser.parse_args();c=Contract(a.board);b=c.board()
    global GRID
    GRID=a.grid
    start=time.monotonic();deadline=start+a.seconds
    placement=json.loads((c.out/'placement.json').read_text())
    if not placement['ok']: raise ValueError('placement errors must be resolved before routing')
    if not c.config.get('keep_tracks'):
        for t in list(b.GetTracks()): b.RemoveNative(t)
    byn={n:[] for n in c.nets}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() in byn: byn[p.GetNetname()].append(p)
    paired={n for p in c.pairs for n in p['nets']}
    def priority(n):
        nc=c.classes[n]
        sensitive=bool(re.search(r'kelvin|sensitive|clock|crystal|feedback',nc['name']+' '+nc['notes'],re.I))
        return 1 if sensitive else 2 if nc['method'] in ('pour','plane') else 3
    def span(n):
        pts=[p.GetPosition() for p in byn[n]]
        return (max((p.x for p in pts),default=0)-min((p.x for p in pts),default=0)+max((p.y for p in pts),default=0)-min((p.y for p in pts),default=0))/1e6
    nets=sorted([n for n in c.nets if n not in paired],key=lambda n:(priority(n),span(n),n))
    attempts=[]; best=None
    if a.open_from:
        if not c.config.get('keep_tracks'): raise ValueError('--open-from needs keep_tracks')
        eng=Engine(c,b);added=[];failed=route_open(c,b,eng,json.loads(a.open_from.read_text()),deadline,added);eng.close()
        attempts.append(dict(pass_number=1,failed_connections=len(failed),seconds=round(time.monotonic()-start,3),expanded=eng.expanded))
        pcb.SaveBoard(str(output(c.out/'best.kicad_pcb')),b);best=(len(failed),failed,[])
    for attempt in range(0 if a.open_from else a.attempts):
        if time.monotonic()>deadline: break
        eng=Engine(c,b);added=[];pairs=[];failed=[]
        for p in c.pairs:
            result=route_pair(c,b,eng,p,byn,added,deadline);pairs.append(result)
            if not result['ok']:
                for n in p['nets']:
                    for pad in byn[n][1:]: failed.append(dict(net=n,ref=pad.GetParentFootprint().GetReference(),pad=pad.GetNumber(),reason='differential pair: '+result['reason']))
        escapes,escape_failures=fanout(c,b,eng,added,paired)
        dump(c.out/'fanout.json',dict(warnings=escape_failures,escaped_pads=len(escapes)))
        prepared_planes=False
        for i,n in enumerate(nets):
            if c.classes[n]['method'] in ('pour','plane') and not prepared_planes:
                fill(b);prepared_planes=True
            failed.extend(connect_power(c,b,eng,n,byn[n],added,deadline) if c.classes[n]['method'] in ('pour','plane') else connect_net(c,b,eng,n,byn[n],added,deadline,escapes))
            if i%40==0: print(f'pass {attempt+1}: {i+1}/{len(nets)} nets, {len(failed)} failed connections',flush=True)
        elapsed=time.monotonic()-start
        dump(c.out/'routing-progress.json',dict(pass_number=attempt+1,failed=failed))
        attempts.append(dict(pass_number=attempt+1,failed_connections=len(failed),seconds=round(elapsed,3),expanded=eng.expanded))
        print(f'pass {attempt+1}: {len(failed)} failed connections in {elapsed:.2f}s',flush=True)
        eng.close()
        if best is None or len(failed)<best[0]:
            pcb.SaveBoard(str(output(c.out/'best.kicad_pcb')),b);best=(len(failed),failed,pairs)
        if not failed: break
        for t in added: b.RemoveNative(t)
        bad={f['net'] for f in failed}
        nets.sort(key=lambda n:(priority(n),n not in bad,span(n)))
    if best is None: raise ValueError('no routing pass completed')
    if not a.open_from:
        b=pcb.LoadBoard(str(c.out/'best.kicad_pcb'))
    drc,removed=finish_copper(c,b)
    result=dict(ok=not best[1] and not drc['unconnected_items'] and not drc['schematic_parity'] and not any(v['severity']=='error' for v in drc['violations']),
        dangling_vias_removed=removed,unconnected_items=drc['unconnected_items'],drc_errors=sum(v['severity']=='error' for v in drc['violations']),drc_warnings=sum(v['severity']=='warning' for v in drc['violations']),seconds=round(time.monotonic()-start,3),parts=len(c.parts),nets=len(c.nets),
        attempts=attempts,unrouted=best[1],pairs=best[2],grid_mm=GRID,board_sha256=hashfile(c.pcb),
        tracks=sum(t.Type()==pcb.PCB_TRACE_T for t in b.GetTracks()),vias=sum(t.Type()==pcb.PCB_VIA_T for t in b.GetTracks()))
    result['requested_connections']=sum(max(0,len(pads)-1) for pads in byn.values())
    result['routed_percent']=round(100*(1-len(drc['unconnected_items'])/max(1,result['requested_connections'])),4)
    dump(c.out/'routing.json',result);render(c)
    print(json.dumps({k:result[k] for k in ['seconds','parts','nets','tracks','vias','ok']},indent=2))
    for f in result['unrouted']: print('UNROUTED',json.dumps(f))
    return 0 if result['ok'] else 1

if __name__=='__main__':sys.exit(main())
