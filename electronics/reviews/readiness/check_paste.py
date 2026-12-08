#!/usr/bin/env python3
"""usage (from electronics/): tools/.venv/bin/python reviews/readiness/check_paste.py <board.kicad_pcb> <new F_Paste.gbr> <old F_Paste.gbr> [render.png]
(Gerbers from kicad-cli pcb export gerbers). Old coverage is the solid pad at its former -0.226 mm margin."""
"""Paste openings over each TOLL drain tab, read from the exported F.Paste Gerber (flashes and regions).
Pad 3 copper outline comes from pcbnew (its F.Cu shape); coverage = paste area inside / pad area."""
import re, sys, math
import pcbnew
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
def features(path):
    t=open(path).read(); fmt=10**6
    ap={}; out=[]; cur=None; x=y=0; region=None
    for m in re.finditer(r'%ADD(\d+)([A-Za-z]+),?([^*]*)\*%',t): ap[m[1]]=(m[2],[float(v) for v in re.split('[X,]',m[3]) if v])
    for line in t.splitlines():
        m=re.match(r'^D(\d+)\*$',line)
        if m and int(m[1])>=10: cur=m[1]; continue
        if line.startswith('G36'): region=[]; continue
        if line.startswith('G37'):
            if region and len(region)>2: out.append(Polygon(region))
            region=None; continue
        m=re.match(r'(?:X(-?\d+))?(?:Y(-?\d+))?I(-?\d+)J(-?\d+)D01\*',line)
        if m and region is None:                     # full circle stroked with a round pen: a disc
            cx,cy=x+int(m[3])/fmt,y-int(m[4])/fmt; r=math.hypot(int(m[3])/fmt,int(m[4])/fmt)
            out.append(Point(cx,cy).buffer(r+ap[cur][1][0]/2,64)); continue
        m=re.match(r'(?:X(-?\d+))?(?:Y(-?\d+))?D0?([123])\*',line)
        if m:
            if m[1] is not None: x=int(m[1])/fmt
            if m[2] is not None: y=-int(m[2])/fmt
            if region is not None: region.append((x,y))
            elif m[3]=='3':
                kind,par=ap[cur]
                if kind=='C': out.append(Point(x,y).buffer(par[0]/2,64))
                elif kind=='R': out.append(Polygon([(x-par[0]/2,y-par[1]/2),(x+par[0]/2,y-par[1]/2),(x+par[0]/2,y+par[1]/2),(x-par[0]/2,y+par[1]/2)]))
                else: out.append(Point(x,y).buffer(0.01))
    return out
b=pcbnew.LoadBoard(sys.argv[1]); feats={k:features(v) for k,v in (('new',sys.argv[2]),('old',sys.argv[3]))}
vias=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
for ref in ['Q_HS_1','Q_HS_2','Q_HS_3','Q_ID_1','Q_ID_2','Q_ID_3','Q_CHOP']:
    f=b.FindFootprintByReference(ref); q=f.FindPadByNumber('3')
    sp=q.GetEffectivePolygon(pcbnew.F_Cu,pcbnew.ERROR_INSIDE); o=sp.Outline(0)
    pad=Polygon([(pcbnew.ToMM(o.CPoint(i).x),pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())])
    row=[ref,f'pad {pad.area:.1f} mm2']
    for k in ('old','new'):
        ins=[g for g in feats[k] if g.intersects(pad)]
        u=unary_union(ins).intersection(pad) if k=='new' else pad.buffer(-0.226332)   # old: the solid pad at its -0.226 mm margin (a macro flash)
        row.append(f'{k}: {len(ins)} openings {u.area:.1f} mm2 = {100*u.area/pad.area:.0f} %')
    vin=[v for v in vias if pad.contains(Point(pcbnew.ToMM(v.GetPosition().x),pcbnew.ToMM(v.GetPosition().y)))]
    un=unary_union([g for g in feats['new'] if g.intersects(pad)])
    hit=sum(un.intersects(Point(pcbnew.ToMM(v.GetPosition().x),pcbnew.ToMM(v.GetPosition().y)).buffer(pcbnew.ToMM(v.GetDrillValue())/2)) for v in vin)
    row.append(f'vias in tab {len(vin)}, drills under a new opening {hit}')
    print(' | '.join(row))
if len(sys.argv)>4:
    from PIL import Image, ImageDraw
    S=40; H=16*S; img=Image.new('RGB',(2*H+20,H),'white'); d=ImageDraw.Draw(img,'RGBA')
    for k,ref in enumerate(('Q_HS_1','Q_ID_3')):
        f=b.FindFootprintByReference(ref); c=f.GetPosition(); cx,cy=pcbnew.ToMM(c.x),pcbnew.ToMM(c.y); ox=k*(H+20)
        T=lambda x,y:(ox+(x-cx+8)*S,(y-cy+8)*S)
        for q in f.Pads():
            o=q.GetEffectivePolygon(pcbnew.F_Cu,pcbnew.ERROR_INSIDE).Outline(0)
            d.polygon([T(pcbnew.ToMM(o.CPoint(i).x),pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())],fill=(217,160,102,140))
        for g in feats['new']:
            if abs(g.centroid.x-cx)<8 and abs(g.centroid.y-cy)<8:
                for p_ in getattr(g,'geoms',[g]): d.polygon([T(x,y) for x,y in p_.exterior.coords],fill=(90,90,90,150))
        for v in vias:
            x,y=pcbnew.ToMM(v.GetPosition().x),pcbnew.ToMM(v.GetPosition().y); r=pcbnew.ToMM(v.GetDrillValue())/2
            if abs(x-cx)<8 and abs(y-cy)<8: a,b_=T(x-r,y-r); e,f_=T(x+r,y+r); d.ellipse([a,b_,e,f_],fill=(0,0,0,255))
        d.text((ox+5,5),ref+': F.Cu pads tan, F.Paste Gerber grey, via drills black',fill='black')
    img.save(sys.argv[4])
