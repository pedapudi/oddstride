"""Evaluate the physical placement rules against the filled variant, including keep-outs."""
from finish_islands import *
from verify import HGT
from placement_reasons import REASONS
from itertools import combinations
def measure(path):
    b=pcb.LoadBoard(str(path));f={q.GetReference():q for q in b.GetFootprints()};cfg=Contract(E/'logic').config
    rows=[]
    def check(name,value,limit,minimum,unit,why):
        good=value>=limit-1e-4 if minimum else value<=limit+1e-4
        rows.append(dict(rule=name,measured=round(value,3),limit=limit,relation='minimum' if minimum else 'maximum',units=unit,passed=good,reason='' if good else why))
    def cy(r):return courtyard(f[r])
    def copper(pred,layers=LAYERS):
        out=[]
        for z in b.Zones():
            if not z.GetIsRuleArea() and pred(z.GetNetname()):
                out.extend(polys(z.GetFilledPolysList(l)) for l in layers if z.IsOnLayer(l))
        out.extend(objshape(t) for t in b.GetTracks() if pred(t.GetNetname()) and any(t.IsOnLayer(l) for l in layers))
        for fp in f.values():
            for p in fp.Pads():
                if pred(p.GetNetname()) and any(p.IsOnLayer(l) for l in layers):out.append(pad_shape(p,F))
        return unary_union(out)
    check('bottom-side fitted parts',sum(fp.IsFlipped() for fp in f.values()),0,False,'parts','A fitted part occupies the back face reserved for the strap.')
    for q in cfg['close']:
        if q['ref'] not in f or q['target'] not in f:continue
        val=min(math.dist(xy(f[q['ref']]),xy(p)) for p in f[q['target']].Pads() if p.GetNumber()==str(q['pad']))
        check(q['ref']+' to '+q['target']+'.'+str(q['pad']),val,q['max_mm'],False,'mm',REASONS.get(q['ref'],'The pad lies outside its specified component radius.'))
    for q in cfg['hot_loops']:
        val=max(math.dist(xy(f[a]),xy(f[c])) for a,c in combinations(q['refs'],2));check(q['refs'][0]+' hot loop span',val,q['max_span_mm'],False,'mm','Input capacitor row extends beyond the intended cell.')
    for n in (1,2):
        ref=f'U_BUCK_5V_BANK{n}';pins={p.GetNumber():pad_shape(p,F) for p in f[ref].Pads()}
        for suffix in ('','2'):
            rr=f'C_BUCK5_B{n}_IN_HF'+suffix
            for net,terms in ((VIN,['2','11']),(GND,['3','4','5','8','9','10'])):
                g=next(pad_shape(p,F) for p in f[rr].Pads() if p.GetNetname()==net)
                check(rr+' to '+net,min(g.distance(pins[i]) for i in terms),1.5,False,'mm','The nearby ceramic body must clear the regulator courtyard.')
        net=f'BUCK5_B{n}_SW'
        check(net+' vias or inner-layer segments',sum(t.Type()==pcb.PCB_VIA_T or t.GetLayer()!=F for t in b.GetTracks() if t.GetNetname()==net)+sum(not z.IsOnLayer(F) for z in b.Zones() if z.GetNetname()==net),0,False,'objects','Non-top copper attached to the switch region.')
        check(ref+' ground vias within 4 mm',sum(t.Type()==pcb.PCB_VIA_T and t.GetNetname()==GND and cy(ref).distance(Point(xy(t)))<=4 for t in b.GetTracks()),6,True,'vias','Input and output capacitors occupy the ground-via apron.')
    usbs=copper(lambda n:highspeed(n) or 'USB' in n and n.endswith(('_DP','_DM','_DP_CONN','_DN_CONN')))
    for r in ('U_BUCK_5V_BANK1','U_BUCK_5V_BANK2','L_BUCK5_B1','L_BUCK5_B2','U_LDO_3V3_CLEAN'):
        check(r+' to USB copper',cy(r).distance(usbs),10,True,'mm','The regulator and the module USB fanout occupy adjacent board regions.')
        check(r+' to hub crystals',min(cy(r).distance(cy(x)) for x in f if x.startswith('Y_USB_HUB')),10,True,'mm','Hub crystal is near the regulator column.')
    for k in (1,2):
        check(f'hub {k} crystal gap',cy(f'Y_USB_HUB{k}').distance(cy(f'U_USB_HUB_{k}')),1,False,'mm','Crystal package placement leaves a gap to the hub courtyard.')
    pos=copper(lambda n:n.startswith('+12V'));cu=copper(bool)
    for r,fp in f.items():
        if r.startswith('H_LOGIC'):
            check(r+' copper clearance',cu.distance(Point(xy(fp)))-1.6,3,True,'mm','Copper reaches the mounting keep-out.')
        if not r.startswith('U_XIAO'):continue
        body=box(*cy(r).bounds)
        header_pads=[pad_shape(p,F) for p in fp.Pads() if p.GetNumber()]
        south=min(g.bounds[1] for g in header_pads if g.centroid.y>xy(fp)[1])
        north=max(g.bounds[3] for g in header_pads if g.centroid.y<xy(fp)[1])
        middle=box(min(g.bounds[0] for g in header_pads),north,max(g.bounds[2] for g in header_pads),south)
        intr=[k for k,z in f.items() if k!=r and not k.startswith('POGO') and cy(k).intersects(middle)
              and (k.startswith(('J_','JP_','SW_','TP_','LED_','F_')) or HGT.get(str(z.GetFPID().GetLibItemName()),99)>5)]
        check(r+' forbidden parts between socket rows',len(intr),0,False,'parts','Parts inside the socket-row gap: '+', '.join(intr))
        check(r+' 12 V copper beneath module',pos.intersection(body).area,.001,False,'mm²','The 12 V distribution or a sense branch crosses the socket projection.')
        x0,y0,x1,y1=body.bounds;right=round(fp.GetOrientationDegrees())%360==0
        if 'SUP' in r:
            ant=box(x0-10,y0,x0,y1) if right else box(x1,y0,x1+10,y1)
            check(r+' antenna copper',cu.intersection(ant).area,.001,False,'mm²','The supervisor socket faces the interior power and ground planes.')
            intr=[k for k in f if k!=r and not k.startswith('POGO') and cy(k).intersects(ant)]
            check(r+' antenna components',len(intr),0,False,'parts','Components in this envelope: '+', '.join(intr))
        end=box(x1,y0,x1+15,y1) if right else box(x0-15,y0,x0,y1)
        intr=[k for k,q in f.items() if k!=r and not k.startswith('POGO') and cy(k).intersects(end) and (HGT.get(str(q.GetFPID().GetLibItemName()),99)>5 or k.startswith('J_'))]
        check(r+' USB-end 15 mm plug space',len(intr),0,False,'tall parts','Components in this envelope: '+', '.join(intr))
    for r in f:
        if 'XF_ORIN_' in r:
            n=VIN if r.endswith('1') else '+12V_ORIN_IN'
            rect=next(g.GetBoundingBox() for g in f[r].GraphicalItems() if g.GetLayer()==pcb.F_Fab and g.Type()==pcb.PCB_SHAPE_T)
            p=box(mm(rect.GetLeft()),mm(rect.GetTop()),mm(rect.GetRight()),mm(rect.GetBottom()))
            # Check the physical clip, including its two blade legs, on each exposed face.
            for layer,side in [(F,'top'),(B,'bottom')]:
                check(r+' foreign '+side+' copper beneath clip',copper(lambda v:bool(v) and v!=n,[layer]).intersection(p).area,.001,False,'mm²','A different net crosses the metal clip projection on this face.')
    ld=Islands(b,VIO);tab=f['U_LDO_3V3_CLEAN'].FindPadByNumber('2');root=ld.key(0,Point(xy(tab)))
    check('LDO tab and connected copper',sum(g.area for l in (0,2) for g in ld.groups[root].get(l,[])),400,True,'mm²','The tab does not have enough connected copper on F.Cu and In2.Cu.')
    pogo=unary_union([pad_shape(p,F) for r,fp in f.items() if r.startswith('POGO') for p in fp.Pads()])
    check('vias touching pogo lands',sum(objshape(t).intersects(pogo) for t in b.GetTracks() if t.Type()==pcb.PCB_VIA_T),0,False,'vias','A fanout via touches a spring-contact land.')
    silk=[]
    graphics=list(b.GetDrawings())
    for fp in f.values():
        graphics.extend(list(fp.GraphicalItems())+list(fp.GetFields()))
    for item in graphics:
        if item.GetLayer()!=pcb.F_SilkS or hasattr(item,'IsVisible') and not item.IsVisible():continue
        bounds=item.GetBoundingBox()
        if not pogo.intersects(box(mm(bounds.GetLeft()),mm(bounds.GetTop()),mm(bounds.GetRight()),mm(bounds.GetBottom()))):continue
        poly=pcb.SHAPE_POLY_SET();item.TransformShapeToPolygon(poly,pcb.F_SilkS,0,nm(.001),pcb.ERROR_OUTSIDE)
        silk.append(shape(poly))
    check('front silkscreen over spring-contact lands',unary_union(silk).intersection(pogo).area,.001,False,'mm²','Legend graphics overlap the exposed contact copper.')
    check('regulator centre separation',math.dist(xy(f['U_BUCK_5V_BANK1']),xy(f['U_BUCK_5V_BANK2'])),15,True,'mm','The regulator cells share a thermal region.')
    return rows
if __name__=='__main__':
    rows=measure(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(rows,indent=2)+'\n')
    for r in rows:
        if not r['passed']:print(r['rule'],r['measured'],r['units'],r['reason'])
    print(sum(r['passed'] for r in rows),'of',len(rows),'geometry checks pass')
