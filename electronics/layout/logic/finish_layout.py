"""Place the two regulator cells and construct the power and return conductors."""
from pathlib import Path
from collections import defaultdict
import csv
import json
import math
import os
import sys
import shutil

env = {k:v for k,v in os.environ.items() if k.startswith('XDG_') or k=='TMPDIR'}
from common import Contract, pcb, vec, nm, mm, shape, courtyard, pad_shape
from power_check import polys
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, nearest_points
from shapely import affinity
os.environ.update(env)

HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
WORK = HERE/'finish-checks'
BASE = HERE/'superseded/pre-layout-finish'
PROJECT = WORK/'project'
F, G1, S, P, G2, B = pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu
GND, VIN, B1, B2, VIO = 'LOGIC_GND','+12V_LOGIC','+5V_SYS','+5V_USBC_BANK2','+3V3_CLEAN'
FAST = {'HUB1_UP','HUB_CASCADE2','USB_EXP1','USB_EXP2'}
PORTS = [(36,'SBC_HDR','USB_HOST_VBUS_RAW'),(54,'PORT_2','USBC_DATA_15W_2_VBUS'),(72,'PORT_1','USBC_DATA_15W_1_VBUS')]
BANKS = [(1,22.5,96.7,-1),(2,20,79,1)]
BOARD = box(.32,.32,109.68,111.68)

def xy(item):
    p=item.GetPosition()
    return mm(p.x),mm(p.y)

def band(width,*points):
    return LineString(points).buffer(width/2,quad_segs=4,join_style=2)

def objshape(t):
    if t.Type()==pcb.PCB_VIA_T:
        return Point(xy(t)).buffer(mm(t.GetWidth(F))/2)
    return band(mm(t.GetWidth()),(mm(t.GetStart().x),mm(t.GetStart().y)),(mm(t.GetEnd().x),mm(t.GetEnd().y)))

def highspeed(n):
    return n.rsplit('_',1)[0] in FAST

def place(fps,fast_tracks=()):
    poses={}
    def put(ref,x,y,angle=0):
        fp=fps[ref]
        fp.SetPosition(vec(x,y)); fp.SetOrientationDegrees(angle)
        poses[ref]=(x,y,angle)
    for i,x,y,sg in BANKS:
        put(f'U_BUCK_5V_BANK{i}',x,y,90)
        put(f'L_BUCK5_B{i}',x+8.94,y,90*sg)
        # VIN and PGND electrodes on both sides face the same pads of the IC.
        prefix=f'C_BUCK5_B{i}_'
        for suffix,dx,dy,rot in [('IN_HF',.42,3.1,0),('IN_HF2',.42,-3.1,0),('BOOT',-3.35,.9,90),
                  ('VREG5',-5.4,1.6,180),('SS',-3.4,-3,0),('FF',-6,-5.5,0)]:
            put(prefix+suffix,x+dx,y+dy,rot)
        for j in range(1,4+(i==2)):
            put(prefix+f'IN{j}',x-1.3-2.25*((j-1)//2),y+(5.7 if j%2 else -5.7),90 if j%2 else 270)
        for j in range(1,9):
            # The 1210 output capacitors form a row parallel to the coil termination.
            if j<=4:
                put(prefix+f'OUT{j}',x+4.7+(j-1)*2.55,y-sg*10.15,90*(-sg))
            else:
                put(prefix+f'OUT{j}',x+17.0+2.3*((j-5)%2),y-sg*(3.6+4.15*((j-5)//2)),90*(-sg))
        for suffix,dx,dy,rot in [('FB_BOT',-6,-3.25,0),('FB_TOP',-6,-7.4,0),('MODE_H',-5.5,3.6,0),('MODE_L',-5.5,5.65,0)]:
            put(f'R_BUCK5_B{i}_'+suffix,x+dx,y+dy,rot)
    for y,end,n in PORTS:
        put('U_EFUSE_'+end,5.5,y+7.50,180)
        pref='SBCHDR' if end=='SBC_HDR' else end.replace('_','')
        put('R_'+pref+'_ILM',2.7,y+7.55,90)
        put('C_'+pref+'_DVDT',2.65,y+4.95,0)
        put('C_'+pref+'_IN',5.7,y+10.5,0)
        out='C_SBCHDR_OUT' if end=='SBC_HDR' else 'C_USBC_15W_VBUS_'+end[-1]
        put(out,2.65,y+2.65,180)
    for ref,x,y,rot in [
        ('TP_TAP_12V',3,17.8,0),('TP_TAP_GND_1',3,12.6,0),
        ('TP_TAP_5V',35.4,109.5,90),('TP_TAP_GND_2',10,109,90),
        ('F_AUX_5V',87.6,74,180),('F_LIPO',29.65,109.8,180),
        ('R_USBC1_REF',11.6,84.5,90),('R_PORT1_ATTACH_PU',11.4,86.8,0),
        ('R_PORT1_BLEED',10.0,76.5,0),('R_PORT2_BLEED',9.8,58.75,90),
        ('R_UP_VBUS_BLEED',10.2,32.6,0),('R_PORT2_EN_T',9.6,64.1,0),
        ('R_PORT2_EN_B',9.6,66.0,0),('Q_PORT2_EN',13.1,65.9,0),
        ('TP_12V_LOGIC',12,92.7,0),('R_5V_PGOOD_PU',12,89.8,0),('TP_5V_PGOOD',9.5,88.7,0),
        ('R_PORT1_EN_T',5.0,87.8,0),('R_PORT1_EN_B',5.0,89.8,0),('Q_PORT1_EN',8.8,91.6,0),
        ('C_USBC1_IN',11.0,82.55,0),('C_USBC1_IN_HF',10,77,180),
        ('TP_5V_BANK2',1.8,48.0,0),('R_SBCHDR_EN_PU',7.6,46.65,0),
        ('R_SBCUSB_EN_B',8.6,48.6,0)
    ]: put(ref,x,y,rot)
    # Project movable courtyards onto available board area. For rectangular
    # courtyards, subtract each obstacle enlarged by the moving half-extents.
    # The nearest boundary is the shortest legal offset from its electrical anchor.
    for ref in ('Q_SBCUSB_EN','R_USB_RESET_BIAS'):
        poses[ref]=(*xy(fps[ref]),fps[ref].GetOrientationDegrees())
    fixed={r for r in poses if r.startswith(('U_BUCK','L_BUCK','U_EFUSE','TP_TAP','F_')) or '_IN_HF' in r and 'BUCK' in r}
    bounds=[courtyard(f).bounds for r,f in fps.items() if (r not in poses or r in fixed) and not courtyard(f).is_empty]
    bounds.extend(objshape(t).buffer(.20).bounds for t in fast_tracks)
    labels=Contract(E/'logic').config['service']['labels']
    for lab in labels.values():
        w,h=lab['w_mm'],lab['h_mm']
        if lab['rot']: w,h=h,w
        bounds.append((lab['x']-w/2,lab['y']-h/2,lab['x']+w/2,lab['y']+h/2))
    for ref in [r for r in poses if r not in fixed]:
        x,y,a=poses[ref]
        lx,ly,hx,hy=courtyard(fps[ref]).bounds
        lo,bo,ri,to=lx-x,ly-y,hx-x,hy-y
        window=box(-lo+.07,-bo+.07,110-ri-.07,112-to-.07)
        forbidden=[box(l-ri-.07,b-to-.07,r-lo+.07,t-bo+.07) for l,b,r,t in bounds
                   if math.isfinite(l)]
        legal=window.difference(unary_union(forbidden))
        target=nearest_points(Point(x,y),legal)[1]
        put(ref,round(target.x,4),round(target.y,4),a)
        bounds.append(courtyard(fps[ref]).bounds)
    return poses

class Copper:
    def __init__(self,b,fps):
        self.b=b; self.fps=fps; self.areas=defaultdict(list); self.holes=[]
        self.pads=[p for fp in fps.values() for p in fp.Pads()]
        self.planes={}
    def add(self,n,l,g,priority=100):
        self.areas[n,l,priority].append(g.intersection(BOARD))
    def via(self,n,x,y,drill=.3):
        self.holes.append((n,x,y,drill))
    def row(self,n,start,step,count,drill):
        for i in range(count):
            self.via(n,start[0]+i*step[0],start[1]+i*step[1],drill)
    def regions(self):
        self.add(B2,P,box(.35,27,37,95),100)
        # The 12 V feed enters at the XT60, passes east of the two mounting
        # holes, then divides to the two capacitor rows from their VIN side.
        self.add(VIN,B,band(7,(12.2,8.1),(15.5,20),(19.25,24.65),(20.2,34),(20,52),(29.6,60),(29.6,65),(20,72),(18.2,77),(18.2,104)),106)
        self.add(VIN,B,box(12.8,70.5,20.5,106),106)
        self.add(VIN,F,band(6.5,(3,17.8),(10,16.2),(12.2,8.1)),109)
        self.add(VIN,F,band(6,(12.2,8.1),(14,15),(19.25,24.65)),108)
        self.add(GND,F,band(6.7,(3,12.6),(5,8.1)),110)
        # Join the inlet and Orin return directly across the north edge.
        for l in (F,B):
            self.add(GND,l,band(5.0,(5,8.1),(5,3.0),(8,1.6),(30,1.6),(37,3.5),(37,7.9)),112)
        self.add(GND,B,box(.32,26,.32+11,110.8),87)
        self.add(GND,F,box(.4,91.3,13.8,111.6),101)
        self.add(GND,B,box(.35,86,14,111.65),110)
        self.add(GND,B,band(7.5,(5,8.1),(3.4,17),(5.4,26),(5.4,94)),110)
        for xx in (8.2,10.5,12.8):
            self.row(GND,(xx,101),(0,2.22),5,1.35)
        self.add('+12V_ORIN_IN',F,band(.31,(24,15.25),(25.6,15.25),(26.6,16.25)),117)
        self.add('+12V_ORIN_IN',F,Polygon([(25.49,15.10),(26,15.10),(34.8,20.8),(35.2,27),(30,27),(30,23),(25.49,15.42)]),113)
        self.add(VIO,P,box(39,1,108.8,110.9),94)
        self.add(B1,B,box(26,26,109.5,111.5),81)
        self.add(VIO,S,box(64,50.9,86.5,72.8),95)
        self.add(VIO,B,band(3.2,(67,98),(58,102),(51,105.6),(17.75,108.7)),96)
        self.add(VIO,P,band(3,(68,98),(51,105.6),(17.75,108.7)),111)
        self.add(VIO,F,box(16.1,105.9,19.45,111.4),104)
        for x,y in [(16.85,106.55),(18.65,106.55),(16.85,110.9),(18.65,110.9)]:
            self.via(VIO,x,y,.72)
        # Bridging the two low-current endpoints beside the recovery controller.
        self.add(VIO,P,box(56.8,94.7,66.8,104.0),111)
        self.add(VIO,P,band(2,(11.125,22.05),(39,20.8),(44,13.5)),114)
        self.add('+5V_AUX',F,band(2,(85.45,74),(84.2,71.9),(81,71.9),(79.5,74)),115)
        self.add(B1,F,box(87.85,71.9,93.0,76.2),100)
        for x in (90.8,92.25):
            self.row(B1,(x,72.4),(0,1.4),3,.78)
        self.add('LIPO_IN',F,band(1.8,(24.95,109.025),(26.7,108.8),(29.1,107.5),(31.95,108.5),(31.95,110.1)),111)
        self.add('LIPO_UPS_VBAT_BUS',B,band(2.4,(27.65,110.1),(27.6,106.5),(39.8,90),(41,77.5),(45.22,61.07)),114)
        for ref,wx,wy in [('F_LIPO',27.65,110.1),('POGO_SUP_VBAT',45.22,61.07)]:
            self.add('LIPO_UPS_VBAT_BUS',F,box(wx-2.1,wy-1.5,wx+1.1,wy+1.48),113)
            self.add('LIPO_UPS_VBAT_BUS',B,box(wx-2.1,wy-1.5,wx+1.1,wy+1.48),114)
            for xx,yy in [(wx-1.45,wy-.75),(wx-1.45,wy+.75)]:
                self.via('LIPO_UPS_VBAT_BUS',xx,yy,.9)
        self.add(GND,F,box(23.65,105.2,26.9,108.15),111)
        self.add(GND,B,box(23.65,105.2,26.9,108.15),111)
        self.row(GND,(24.4,106),(1.6,0),2,1.0)
    def buck(self,i,x,y,sg):
        n=B1 if i==1 else B2; sw=f'BUCK5_B{i}_SW'
        def reg(net,poly,priority=110,layer=F):
            self.add(net,layer,affinity.translate(poly,x,y),priority)
        reg(sw,Polygon([(-.69,-.53),(2.13,-.53),(4.45,-3.15),(10.5,-3.15),(10.5,3.15),(4.45,3.15),(2.13,.53),(-.69,.53)]),118)
        reg(sw,box(3.65,min(0,sg*7.45),11.45,max(0,sg*7.45)),118)
        reg(sw,band(.25,(-3.35,.125),(-2.55,.125),(-1.44,.30),(.95,.3)),118)
        for side in (-1,1):
            yl=side
            reg(VIN,box(-3.25,min(1.0*yl,7.4*yl),.04,max(1.0*yl,7.4*yl)),114)
            reg(VIN,box(-5.7,min(3.7*yl,9.8*yl),.4,max(3.7*yl,9.8*yl)),114)
            reg(GND,box(.18,min(1.03*yl,6.5*yl),5.1,max(1.03*yl,6.5*yl)),111)
            reg(GND,box(-5.7,min(4.5*yl,5.2*yl),1.3,max(4.5*yl,5.2*yl)),115)
            for dx,dy in [(-.8,4.4),(-.75,6.65),(-2.55,7.8),(-.7,8.8),(-3.9,8.8)]:
                self.via(VIN,x+dx,y+side*dy,1.0)
            for dx,dy in [(1.7,2.05),(2.85,2.3),(3.9,3.1),(2.45,4),(3.85,4.7),(1.4,5.4),(3.0,6.06)]:
                self.via(GND,x+dx,y+side*dy,.50)
        yo=y-sg*5.75
        self.add(n,F,box(x+4.9,min(yo-2,y-sg*11.7),x+20.65,max(yo+2,y-sg*11.7)),108)
        self.add(n,F,box(x+12.5,min(yo,y-sg*1.8),x+20.65,max(yo,y-sg*1.8)),108)
        self.add(n,P if i==2 else B,box(x+4.8,yo-4,x+20.65,yo+4),112)
        for dx in (5.35,7.25,9.15,11.05,12.95,14.85):
            for dy in (-1.25,1.25):
                # Keep the body-side via row out of the coil's solder lands.
                if 5.9<dx<12 and abs(dy)<2: continue
                self.via(n,x+dx,yo+dy,1.05)
            self.via(n,x+dx,yo-sg*2.72,1.05)
        if i==1:
            self.add(B1,F,band(6.2,(x+8.94,yo),(32.8,105.4),(34,109)),113)
    def port(self,y,end,vbus):
        oy=y+7.5
        # The VBUS land faces the receptacle. Copper widens between its two
        # shell anchors, then splits behind the two duplicated VBUS contacts.
        self.add(vbus,F,band(.32,(5.25,oy),(5.25,oy-1.30),(5.54,oy-1.63)),119)
        self.add(vbus,F,Polygon([(5.09,oy-1.23),(5.44,oy-1.38),(6.58,oy-2.15),(6.58,y+3.42),
            (7.93,y+2.75),(9.22,y+2.75),(9.22,y+2.16),(7.52,y+2.16),(6.86,y+1.70),
            (6.86,y-1.70),(7.58,y-2.16),(9.22,y-2.16),(9.22,y-2.75),(7.83,y-2.75),
            (6.8,y-2.07),(1.05,y-2.07),(1.05,y+3.15),(4.8,y+3.15),(4.8,oy-2.15)]),119)
        self.add(B2,F,band(.35,(5.75,oy),(5.75,oy+1.42),(5.25,oy+1.92)),119)
        self.add(B2,F,Polygon([(5.56,oy+1.18),(5.93,oy+1.24),(6.45,oy+2.2),(9.0,oy+2.6),(9.0,oy+5.4),(1.0,oy+5.4),(1.0,oy+2.1),(4.7,oy+1.95)]),115)
        for xx in (1.95,3.75,5.55,7.35):
            for dy in (2.75,4.55): self.via(B2,xx,oy+dy,1.0)
        for side in (-1,1):
            self.add(GND,F,box(6.55,min(y+side*3.05,y+side*5.05),9.4,max(y+side*3.05,y+side*5.05)),116)
        # Low-current ESD sense is picked up on the opposite side of the USB pair.
        self.add(vbus,B,band(1.25,(5.4,y+.5),(10.8,y+.5),(13.1,y)),116)
        self.via(vbus,4.95,y+.1,.5)
        self.add(vbus,F,band(.32,(14.1,y),(13.27,y),(13.00,y+.30)),120)
        self.via(vbus,13.0,y+.30,.30)
    def headers(self):
        for ref in ('U_USBC_PORT_1','U_USBC_PORT_2','U_USBC_UP_CC'):
            f=self.fps[ref]
            lands=[pad_shape(p) for p in f.Pads() if p.GetNetname()==B2]
            c=unary_union(lands)
            # Extend the VIN/EN/VDD row around the corner, clear of the exposed ground pad.
            center=Point(xy(f))
            outer=affinity.scale(c,1.62,1.62,origin=center.coords[0])
            ring=c.union(outer).convex_hull.difference(Point(xy(f)).buffer(.95))
            self.add(B2,F,ring,118)
            far=max(lands,key=lambda p:p.centroid.distance(center)).centroid
            dx,dy=far.x-center.x,far.y-center.y
            tip=(far.x+dx*.9,far.y+dy*.9)
            self.add(B2,F,band(.65,far.coords[0],tip),119)
            self.via(B2,*tip)
    def write(self):
        for (n,l,pr),gs in self.areas.items():
            g=unary_union(gs).buffer(0)
            for poly in getattr(g,'geoms',[g]):
                if poly.is_empty or poly.geom_type!='Polygon':continue
                z=pcb.ZONE(self.b); z.SetNet(self.b.FindNet(n)); z.SetLayer(l)
                z.SetLocalClearance(nm(.175)); z.SetMinThickness(nm(.16))
                z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetAssignedPriority(pr)
                z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
                z.SetZoneName(n+' '+self.b.GetLayerName(l))
                out=z.Outline(); out.NewOutline()
                for xx,yy in list(poly.exterior.coords)[:-1]:out.Append(vec(xx,yy))
                for ring in poly.interiors:
                    h=out.NewHole(0)
                    for xx,yy in list(ring.coords)[:-1]:out.Append(vec(xx,yy),0,h)
                self.b.Add(z)
        # All new holes lie outside solderable lands. Reserve the USB reference
        # corridor and check drill and copper spacing against actual primitives.
        padobs=[(p.GetNetname(),pad_shape(p),bool(p.GetDrillSize().x)) for p in self.pads if p.IsOnLayer(F)]
        keep=unary_union([shape(z.Outline()) for z in self.b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()])
        fast=unary_union([objshape(t) for t in self.b.GetTracks() if highspeed(t.GetNetname())]).buffer(.71)
        existing=[(t.GetNetname(),objshape(t),t.Type()==pcb.PCB_VIA_T) for t in self.b.GetTracks()]
        omitted=[]
        for n,x,y,d in self.holes:
            p=Point(x,y); size=d+.36
            spot=p.buffer(size/2); drill=p.buffer(d/2)
            if keep.intersects(spot) or (n!=GND and fast.intersects(spot)) or any(
                    (s.distance(drill)<.12 if name==n else s.distance(spot)<.17) for name,s,_ in padobs if not s.is_empty) or any(
                    (s.distance(drill)<.13 if name==n and hole else name!=n and s.distance(spot)<.17)
                    for name,s,hole in existing):
                omitted.append((n,x,y));continue
            v=pcb.PCB_VIA(self.b);v.SetNet(self.b.FindNet(n));v.SetPosition(vec(x,y))
            v.SetDrill(nm(d));v.SetWidth(nm(size));v.SetLayerPair(F,B);self.b.Add(v)
            existing.append((n,spot,True))
        print('vias placed',len(self.holes)-len(omitted),'of',len(self.holes),'omitted',omitted,flush=True)

def main():
    b=pcb.LoadBoard(str(BASE/'logic.kicad_pcb'))
    fps={f.GetReference():f for f in b.GetFootprints()}
    old={r:courtyard(f) for r,f in fps.items()}
    poses=place(fps,(t for t in b.GetTracks() if highspeed(t.GetNetname()))); cy={r:courtyard(f) for r,f in fps.items()}
    overlaps=[(a,d) for a in poses for d in fps if a!=d and cy[a].intersection(cy[d]).area>.0001]
    print('courtyards',overlaps,flush=True)
    if 'place' in sys.argv:return
    plan=Copper(b,fps);plan.regions()
    for a in BANKS:plan.buck(*a)
    for a in PORTS:plan.port(*a)
    plan.headers()
    rebuild={B2,'LIPO_IN','LIPO_UPS_VBAT_BUS','+5V_AUX','BUCK5_B1_SW','BUCK5_B2_SW',*[v for y,e,v in PORTS]}
    switched=unary_union([old[r].union(cy[r]).buffer(.48) for r in poses])
    windows=unary_union([box(.3,70.1,40.2,111.6),*[box(.4,y-3.15,9.65,y+13.0) for y,e,n in PORTS]])
    reserved=unary_union([unary_union(gs) for (n,l,p),gs in plan.areas.items() if l==F and n!=GND and n!=VIO])
    for t in list(b.GetTracks()):
        n=t.GetNetname()
        if highspeed(n): continue
        g=objshape(t)
        if n in rebuild or (t.IsOnLayer(F) and (switched.intersects(g) or windows.intersects(g) or
             (n not in (VIN,'+12V_ORIN_OUT','+12V_ORIN_IN','ORIN_FLT_N','ORIN_EN','ORIN_DVDT') and reserved.intersects(g)))):
            b.RemoveNative(t)
    for z in list(b.Zones()):
        if z.GetIsRuleArea():continue
        n=z.GetNetname(); s=shape(z.Outline())
        if n in rebuild or (z.GetLayer()==F and (windows.intersects(s) or switched.intersects(s)) and n not in ('+12V_ORIN_OUT','+12V_ORIN_IN')):b.RemoveNative(z)
    for ref in ('XF_ORIN_1','XF_ORIN_2','J_UMBILICAL_LOGIC_XT60','J_ORIN_12V_XT60'):
        for p in fps[ref].Pads():p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    plan.write()
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(PROJECT/'logic.kicad_pcb'),b)
    shutil.copyfile(BASE/'logic.kicad_pro',PROJECT/'logic.kicad_pro')
    rows=list(csv.DictReader((BASE/'positions.csv').open()))
    for row in rows:
        if row['ref'] in poses:
            row['x'],row['y'],row['rotation']=poses[row['ref']]
    with (WORK/'positions.csv').open('w') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)

if __name__=='__main__':
    main()
