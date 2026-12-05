#!/usr/bin/env python3
"""Place copper for the common-ground revision and run the authorized route stages."""
import argparse
from collections import Counter
import json
import re
import time

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import route_cuts as base
from route_cuts import (E, OUT, Contract, pcb, F, IN1, IN2, IN3, IN4, B, LAYERS,
                        HIGH_SPEED, add_zone, dump, copper_items, segment, via_ok, new_via)
from route_cuts import (position, engine, shield_for, reuse_routes, via_collector,
                        save, drc, fanout, connect_line, copper_keepout)
from route_logic import merge_zones, BLADE, HOLE_KEEP, HAND
from patch_dec05 import pinmap, signal_link, label
from freeroute_cuts import key as copper_key
from finish_cuts import closer, add_legends

WORK = E/'tools/.work/logic-d81'
RESULT = E/'layout/logic/d81-checks'
PRIOR = E/'layout/logic/ref/before-d81-project/logic.kicad_pcb'
BOARD = OUT/'logic.kicad_pcb'
GND = 'LOGIC_GND'
B2 = '+5V_USBC_BANK2'
V5 = '+5V_SYS'
V3 = '+3V3_CLEAN'
VIN = '+12V_LOGIC'
CASCADE = ('HUB_CASCADE2_DM','HUB_CASCADE2_DP')


def land(b,c,name,layer,points,width,priority=52):
    shape = LineString(points).buffer(width/2,join_style=2)
    return add_zone(b,c,name,layer,shape,priority,minw=.16)


def planes(c,b):
    for z in list(b.Zones()):
        if not z.GetIsRuleArea():
            b.RemoveNative(z)
    full=box(.18,.18,109.82,111.82)
    # Outer bank 2 follows the ports, then turns to the inductor. In3 carries a
    # parallel strip and a separate 12 V feed. In1/In4 stay continuous return.
    g={
        GND:{IN1:full,IN4:full},
        VIN:{IN3:Polygon([(.3,.3),(33,.3),(33,21.0),(27,21.0),(27,104),(18.1,104),(18.1,23),(.3,23)]),
             B:box(.3,.3,26.45,25.65)},
        B2:{B:box(.35,26.7,19.0,101.0).union(box(13.0,83.0,43.0,101.0)),
            IN3:box(.35,26.7,18.0,101.0)},
        V3:{IN3:box(63,49,104,74).union(box(64,70,80,106)).union(box(17,103,72,111.6)),
            B:box(15.8,103,22,111.6)},
        V5:{B:box(19.05,1.0,109.7,111.6).difference(box(19,0,27.0,26.0)).difference(box(19,82.8,43.2,101.2)).union(box(7.7,103.0,25,111.6))},
        '+12V_ORIN_IN':{B:box(26.65,21.9,35.6,27.3)},
    }
    for n,nlayers in g.items():
        for li,area in nlayers.items():
            pri=0 if n==GND else 1 if n==V5 else 4
            add_zone(b,c,n,li,area,pri)
    for name, points in BLADE:
        add_zone(b,c,name,F,Polygon(points),30)
    for name, points, pri, _, _ in HAND:
        if name in c.classes and name not in (B2, 'USBC_DATA_15W_1_VBUS','USBC_DATA_15W_2_VBUS'):
            add_zone(b,c,name,F,Polygon(points),pri)
    for f in b.GetFootprints():
        if f.GetReference().startswith('H_LOGIC'):
            copper_keepout(b,f.GetReference()+' copper keepout',Point(*position(f)).buffer(HOLE_KEEP,quad_segs=32))
    return {n:unary_union(list(ls.values())) for n,ls in g.items()}


def cascade(c,b,eng,added,pins):
    # The two CH334R pairs have the same order around the outside of their packages.
    # Leave Hub 1 outward and enter Hub 2 inward to preserve order in one layer.
    centerline = LineString([(28.05,39.205),(32.75,39.205),(33.45,39.905),
                            (33.45,48.9),(32.7,49.65),(30.35,49.65),
                            (28.5,51.5),(28.5,56.62),(29.05,57.17),(29.5,57.17)])
    specs=[]
    for net,index,distance in ((CASCADE[0],'1',.25),(CASCADE[1],'2',-.25)):
        at = position(pins[f'U_USB_HUB_1.{index}'])
        end = position(pins['U_USB_HUB_2.'+('10' if index=='1' else '11')])
        lane = list(centerline.offset_curve(distance,join_style=2).coords)
        points=[at,(27.4,at[1]),*lane,end]
        specs.append((net,points))
    # Validate both planned lanes against pad geometry before adding either one.
    for n,pts in specs:
        code=b.FindNet(n).GetNetCode()
        for a,d in zip(pts,pts[1:]):
            if not eng.clear(code,F,.25,.168,a,d):
                raise ValueError(f'{n} lane blocked between {a} and {d}')
    for n,pts in specs:
        if not connect_line(c,b,eng,added,n,F,pts,width=.25):
            raise ValueError(f'{n} at a pair bend intersects the other lane')
    return {n:round(LineString(pts).length,3) for n,pts in specs}


def supply_fields(c,b,eng,added,pins,plane):
    # The two eFuse sides use independent copper fields. The port branches all
    # leave on B.Cu, keeping the nearby F.Cu data pairs clear.
    fields=[]
    for key,current,bounds in (
        ('TP_TAP_12V.1',17.5,(.7,7.2,11.0,24.9)),
        ('TP_TAP_GND_1.1',17.5,(.6,14.7,10.3,26.4)),
        ('TP_TAP_5V.1',17.5,(6.3,103.0,15.0,111.45)),
        ('TP_TAP_GND_2.1',17.5,(10.4,103.7,20.0,111.45)),
        ('TP_TAP_3V3.1',1.7,(16.0,105.2,21.3,111.35)),
        ('L_BUCK5_B1.2',17.5,(24.0,64.6,39.5,71.1)),
        ('L_BUCK5_B2.2',10.572,(25.0,85.8,40.5,94.0)),
        ('U_BUCK_5V_BANK1.2',1.1,(18.3,74.6,25.0,80.35)),
        ('U_BUCK_5V_BANK2.2',4.56,(18.4,96.25,26.1,102.75)),
        ('U_EFUSE_PORT_1.5',4.56,(13.0,83.15,18.9,88.0)),
        ('U_EFUSE_PORT_2.5',4.56,(1.4,81.2,7.65,89.5)),
        ('U_EFUSE_SBC_HDR.5',4.56,(14.98,28.2,18.8,33.5)),
        ('U_LDO_3V3_CLEAN.2',1.7,(72.9,58.1,76.4,62.5)),
    ):
        p=pins[key]
        shape=box(*bounds).union(Point(*position(p)).buffer(.5))
        fields.append(via_collector(c,b,eng,added,p,shape,plane[p.GetNetname()],current))
    return fields


def vbus_fields(c,b,eng,added,pins):
    results=[]
    for fuse,jack,n,load,sites,spine in (
        ('U_EFUSE_SBC_HDR','J_USBC_UPSTREAM_DATA','USB_HOST_VBUS_RAW',(9.1,25.95,13.9,30.55),
         [(9.35,31.85,12.4,34.7),(9.35,37.37,12.1,40.32)],[(12.0,28.0),(10.8,33.5),(9.8,36.0),(10.8,38.65)]),
        ('U_EFUSE_PORT_1','J_USBC_DATA_15W_1','USBC_DATA_15W_1_VBUS',(14.2,79.7,18.85,82.15),
         [(9.35,67.85,12.4,70.7),(9.35,73.37,12.4,76.32)],[(16.8,81.0),(13.1,77.1),(10.8,74.65),(9.8,72.0),(10.8,69.5)]),
        ('U_EFUSE_PORT_2','J_USBC_DATA_15W_2','USBC_DATA_15W_2_VBUS',(2.55,75.4,8.1,80.4),
         [(9.35,49.85,12.4,52.7),(9.35,55.37,12.4,58.32)],[(5.8,78.1),(5.8,61.3),(10.8,56.65),(9.8,54.0),(10.8,51.5)]),
    ):
        loadareas=[]
        for key,current,bounds in [(f'{fuse}.6',4.56,load),
                  *((f'{jack}.{p}',2.28,region) for p,region in zip(('A4','A9'),sites))]:
            pad=pins[key]; area=box(*bounds)
            throat=LineString([position(pad),tuple(area.representative_point().coords)[0]]).buffer(.17)
            polygon=area.union(throat)
            field=via_collector(c,b,eng,added,pad,polygon,area,current)
            loadareas.append(area)
            results.append(field)
        width = 2.0 if n=='USB_HOST_VBUS_RAW' else 1.8
        network=LineString(spine).buffer(width/2,join_style=2).union(unary_union(loadareas))
        add_zone(b,c,n,B,network,32,minw=.20)
    return results


def low_power(c,b,eng,added,pins,open_nets=None):
    # Short control and sense routes established from the component pin map.
    # Bias and local ground pins escape alongside them in the shared fan-out.
    links=[('U_USBC_UP_CC.11','J_USBC_UPSTREAM_DATA.A5'),
           ('U_USBC_UP_CC.13','J_USBC_UPSTREAM_DATA.B5'),
           ('Q_SBCUSB_EN.3','U_EFUSE_SBC_HDR.1'),
           ('R_SBCHDR_ILM.1','U_EFUSE_SBC_HDR.9'),
           ('C_SBCHDR_DVDT.1','U_EFUSE_SBC_HDR.7'),
           ('POGO_SUP_MTDO.1','U_SUP_CANFD_PHY.1'),
           ('POGO_SUP_MTDI.1','U_SUP_CANFD_PHY.4')]
    for i in range(1,5):
        links.extend([(f'POGO_XIAO{i}_D12_TX.1',f'U_CAN_PHY_{i}.1'),
                      (f'POGO_XIAO{i}_D11_RX.1',f'U_CAN_PHY_{i}.4')])
    results={}
    for a,d in links:
        if open_nets is not None and pins[a].GetNetname() not in open_nets:
            continue
        why=signal_link(b,eng,added,pins[a],pins[d],.16,mask=(1<<F)|(1<<IN2)|(1<<IN3))
        results[f'{a} to {d}']=why or 'connected'
    return results


def motor_pairs(c,b):
    original=pcb.LoadBoard(str(BOARD))
    pins=pinmap(b)
    report={}
    for i in range(1,5):
        legs={}
        for side,phy_pin,header_pin,resistor_pin in (('H','7','1','1'),('L','6','3','2')):
            a=position(pins[f'U_CAN_PHY_{i}.{phy_pin}'])
            r=position(pins[f'R_CAN_TERM_{i}.{resistor_pin}'])
            s=position(pins[f'R_CAN_TERMB_{i}.{resistor_pin}'])
            d=position(pins[f'J_CAN_BUS_{i}.{header_pin}'])
            legs[f'CAN{i}_{side}_OUT']=[a,(a[0]+.9,a[1]),(r[0]-.7,r[1]),r,s,(s[0]+.55,s[1]),d]
        for t in list(b.GetTracks()):
            if t.GetNetname() in legs:
                b.RemoveNative(t)
        eng=engine(c,b,shield_for(b))
        blocked=[n for n,pts in legs.items() if not all(
            eng.clear(b.FindNet(n).GetNetCode(),F,.20,.208,a,d) for a,d in zip(pts,pts[1:]))]
        if blocked:
            added=[]
            count,_=reuse_routes(c,b,eng,added,original,set(legs))
            expected=sum(t.GetNetname() in legs for t in original.GetTracks())
            if len(added)!=expected:
                raise ValueError(f'CAN{i}: only restored {len(added)} of {expected} original routes')
            report[i]={'geometry':'preserved existing routes','blocked':blocked}
        else:
            for n,pts in legs.items():
                if not connect_line(c,b,eng,[],n,F,pts,width=.20):
                    raise ValueError(f'{n}: the partner copper crosses this pair')
            report[i]={'geometry':'paired top traces through both shunts','length_mm':{
                n:round(LineString(pts).length,3) for n,pts in legs.items()}}
        eng.close()
    return report


def remove_bad_session_copper(c,b,report):
    # The committed KiCad rules are authoritative. If SES imports a violating
    # item, discard only that new copper so the affected open stays visible.
    if not (RESULT/'fallback-import.json').exists():
        return {}
    archived=pcb.LoadBoard(str(RESULT/'before-fallback.kicad_pcb'))
    keep={copper_key(t) for t in archived.GetTracks()}
    items=copper_items(b)
    errors={}
    for violation in report['violations']:
        if violation['severity']!='error':
            continue
        for i in violation['items']:
            x=items.get(i['uuid'])
            if not x or x.Type() not in (pcb.PCB_VIA_T,pcb.PCB_TRACE_T):
                continue
            if copper_key(x) not in keep and not x.IsLocked():
                errors.setdefault(i['uuid'],[]).append(violation)
    eng=engine(c,b,shield_for(b))
    outcome=Counter()
    for uid,violations in errors.items():
        track=items[uid]
        if all(v['type']=='track_width' for v in violations):
            width=max(float(re.search(r'min width ([\d.]+) mm',v['description'])[1]) for v in violations)
            clr=c.classes[track.GetNetname()]['clearance']
            if eng.clear(track.GetNetCode(),LAYERS.index(track.GetLayer()),width,clr+.008,*segment(track)):
                track.SetWidth(pcb.FromMM(width))
                eng.add_track(track)
                outcome['widened']+=1
                continue
        b.RemoveNative(track)
        outcome[violations[0]['type']]+=1
    eng.close()
    return dict(outcome)


def short_power_lands(c,b):
    p=pinmap(b)
    # The fuse pads are horizontal strips separated by 0.20 mm. Leave each
    # through its right end and widen only after the input and output diverge.
    for net, pin, ys, path, width in (
        ('+12V_ORIN_OUT','U_EFUSE_ORIN.6',(14.55,14.93),[(25.85,14.53),(26.2,12.0),(28.2,9.15),(29.8,7.9)],3.15),
        ('+12V_ORIN_IN','U_EFUSE_ORIN.5',(15.07,15.45),[(25.9,15.55),(27.75,17.4),(30.3,20.2),(32.75,22.95)],3.15),
    ):
        exit_land=box(24.22,ys[0],25.98,ys[1])
        grown=LineString(path).buffer(width/2,join_style=2)
        sense=unary_union([exit_land, grown.intersection(box(25.43,8.0,34.5,24.0))])
        add_zone(b,c,net,F,sense,60,minw=.16)
    for i,points in (
        (1,[(21.46,75.0),(23.25,75.0),(25.3,76.7),(27.0,78.65),(29.23,80.25)]),
        (2,[(23.78,95.9),(25.8,95.9),(27.85,97.65),(29.4,99.1),(31.53,101.15)]),
    ):
        n=f'BUCK5_B{i}_SW'
        neck=LineString(points).buffer(2.15,join_style=2).intersection(box(points[0][0]-.58,71,35,104.8))
        add_zone(b,c,n,F,neck,55,minw=.18)
    # At the Pi eFuse VBUS exits straight north along the pad axis before
    # widening into the 12-via collector. The bottom bridge spans the full
    # collector so parallel vias participate in the same current path.
    n='USB_HOST_VBUS_RAW'
    throat=LineString([(13.95,30.12),(13.95,29.54),(13.18,28.77),(12.22,28.77)]).buffer(.14,join_style=2)
    add_zone(b,c,n,F,throat.union(box(9.78,26.62,13.36,29.03)),65,minw=.16)
    land(b,c,n,B,[(11.25,27.95),(11.25,31.4),(10.4,33.65)],2.55,54)

    # Low-current VBUS references get separate local drops. The pair keepout
    # forbids drilling them close enough to disturb the In1 return.
    eng=engine(c,b,shield_for(b))
    results={}
    for ref,site,collector in (
        ('U_USB_ESD.5',(13.45,36.0),(9.8,36.0)),
        ('R_UP_VBUS_BLEED.1',(1.275,41.45),(10.7,38.65)),
    ):
        pad=p[ref]; at=position(pad); nc=c.classes[n]
        if not via_ok(eng,pad.GetNetCode(),nc,*site) or not eng.clear(pad.GetNetCode(),F,.26,.168,at,site):
            results[ref]='open, planned branch blocked'
            continue
        new_via(b,eng,n,nc,*site,[])
        land(b,c,n,F,[at,site],.26,66)
        land(b,c,n,B,[site,(site[0]+.85,site[1]),collector],1.0,54)
        results[ref]='local VBUS drop'
    for ref,site in (
        ('U_EFUSE_SBC_HDR.8',(12.55,30.875)),
        ('U_EFUSE_SBC_HDR.2',(15.90,31.325)),
    ):
        pad=p[ref]; nc=c.classes[GND]
        if via_ok(eng,pad.GetNetCode(),nc,*site) and connect_line(c,b,eng,[],GND,F,[position(pad),site],width=.30):
            new_via(b,eng,GND,nc,*site,[])
            results[ref]='direct ground drop'
        else:
            results[ref]='open, no clear return via at the selected lead exit'
    eng.close()
    return results


def close_supply_junctions(c,b):
    p=pinmap(b)
    n='ORIN_DVDT'
    crossing=LineString([(24.60,15.25),(25.85,15.25)]).buffer(.27)
    for t in list(b.GetTracks()):
        if t.Type()==pcb.PCB_TRACE_T and t.GetLayer()==pcb.F_Cu and t.GetNetname()==n and not t.IsLocked():
            if crossing.intersects(LineString(segment(t))):
                b.RemoveNative(t)

    # Join the exposed source strips to the broad lands through their two
    # open ends. The gate-regulator timing capacitor uses a different layer
    # to cross the Orin input exit.
    land(b,c,'+12V_ORIN_OUT',F,[(23.6,14.75),(22.45,14.75),(21.25,14.975)],.27,66)
    land(b,c,'+12V_ORIN_IN',F,[(24.6,15.25),(25.88,15.25),(26.61,16.16)],.27,67)

    # Route Pi output north of the ILM pad before turning west into the via
    # array. This separates its exit from the VIN and delay-set pins.
    n='USB_HOST_VBUS_RAW'
    land(b,c,n,F,[(13.95,30.12),(13.95,29.62),(14.17,29.29),(14.17,27.29),
                  (13.94,27.06),(12.75,27.06),(12.4,26.7)],.245,67)
    land(b,c,n,B,[(10.5,26.85),(12.85,26.85),(12.85,28.7),(12.0,30.4),(10.65,33.6)],2.8,54)
    add_zone(b,c,n,B,box(9.55,26.22,13.5,30.15),54,minw=.16)

    eng=engine(c,b,shield_for(b))
    out={}
    legs=[(19.65,36.3),position(p['U_USB_HUB_1.11'])]
    out['USB upstream pair landing']=connect_line(c,b,eng,[],'HUB1_UP_DP',F,legs,width=.25)
    out['Orin delay capacitor']=signal_link(b,eng,[],p['U_EFUSE_ORIN.7'],p['C_ORIN_DVDT.1'],
                                          .16,mask=(1<<F)|(1<<IN2)|(1<<IN3)) or 'connected'
    # The last open 3.3 V expansion lead sits directly over the In3 branch.
    for ref,site,width in (
        ('J_EXP_A_3.2',(67.475,97.30),.55),
    ):
        pad=p[ref]; n=pad.GetNetname(); nc=c.classes[n]
        if via_ok(eng,pad.GetNetCode(),nc,*site) and connect_line(c,b,eng,[],n,F,[position(pad),site],width=width):
            new_via(b,eng,n,nc,*site,[])
            out[ref]='planned plane drop'
        else:
            out[ref]='planned plane drop blocked'
    eng.close()
    return out


def close_contacts(c,b,report):
    from route_cuts import R
    pins=pinmap(b)
    eng=engine(c,b,shield_for(b))
    done={}
    n='USB_HOST_VBUS_RAW'
    for ref,front,back in (
        ('U_USB_ESD.5',[(13.20,36.0),(13.0,36.5)],[(13.0,36.5),(10.6,36.5),(9.8,36.0)]),
        ('R_UP_VBUS_BLEED.1',[(1.275,43.30)],[(1.275,43.30),(5.5,43.30),(9.8,38.8)]),
    ):
        pad=pins[ref]
        coords=[position(pad),*front]
        if via_ok(eng,pad.GetNetCode(),c.classes[n],*front[-1]) and all(
                eng.clear(pad.GetNetCode(),F,.24,.168,a,d) for a,d in zip(coords,coords[1:])):
            new_via(b,eng,n,c.classes[n],*front[-1],[])
            land(b,c,n,F,coords,.24,66)
            land(b,c,n,B,back,1.0,54)
            done[ref]='local drop placed'
        else:
            done[ref]='blocked at local launch'
    ref='J_EXP_A_3.2'; pad=pins[ref]; n=pad.GetNetname(); site=(67.475,97.3)
    if via_ok(eng,pad.GetNetCode(),c.classes[n],*site) and connect_line(c,b,eng,[],n,F,[position(pad),site],width=.55):
        new_via(b,eng,n,c.classes[n],*site,[])
        done[ref]='direct In3 drop'

    # Repair the named final contact stubs only. The path endpoints are the
    # actual KiCad islands and the layout retains all established routes.
    items=copper_items(b)
    local={'XIAO_INTERNAL_CANFD2_L','USB_UP_DP_CONN','USBC_DATA_15W_2_CC1'}
    named=[u for u in report['unconnected_items'] if (a:=items.get(u['items'][0]['uuid']))
           and a.GetNetname() in local]
    done['open contact stubs before closure']=len(named)
    done['failed contact stubs']=R.route_open(c,b,eng,{'unconnected_items':named},time.monotonic()+40,[])
    eng.close()
    return done


def rear_legends(c,b):
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        if not ref.startswith('J_EXP_'):
            continue
        for line in range(4):
            numbers=(str(2*line+1),str(2*line+2))
            names=[]
            for n in numbers:
                p=c.pins[ref,n]
                text=p['pin_name'] if p['net'] else 'NC'
                text={'D7_RX_PEER_TX':'D7/RX','D6_TX_PEER_RX':'D6/TX'}.get(text,text)
                names.append(f'{n} {text}')
            art=pcb.PCB_TEXT(fp)
            art.SetText('   '.join(names))
            art.SetLayer(pcb.B_SilkS)
            art.SetMirrored(True)
            art.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.82),pcb.FromMM(.82)))
            art.SetTextThickness(pcb.FromMM(.15))
            art.SetFPRelativePosition(pcb.VECTOR2I(0,pcb.FromMM((line-1.5)*1.28)))
            art.SetTextAngleDegrees(fp.GetOrientationDegrees())
            fp.Add(art)
    for ref,n in (('TP_SUP_D7','D7'),('TP_SUP_REC_P5','P5')):
        label(b,n,position(b.FindFootprintByReference(ref)),layer=pcb.B_SilkS,height=1.0)


def seed(c,b):
    if b.GetTracks():
        raise ValueError('Seed expects a newly placed board with no existing tracks.')
    for ref in ('XF_ORIN_1','XF_ORIN_2'):
        for pad in b.FindFootprintByReference(ref).Pads():
            pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    area=planes(c,b)
    eng=engine(c,b)
    added=[]
    pins=pinmap(b)
    old=pcb.LoadBoard(str(PRIOR))
    reuse={n for n in HIGH_SPEED if n not in CASCADE}
    reuse |= {n for n in c.classes if n.endswith(('_SW','_FB','_BOOT','_XI','_XO')) and n not in ('HUB2_XO','HUB2_XI')}
    retained, _=reuse_routes(c,b,eng,added,old,reuse,locked=True)
    lengths=cascade(c,b,eng,added,pins)
    print('Fast pair lanes:',retained,lengths,flush=True)
    eng.poly(shield_for(b),-1,IN1,0,kind=3)
    power=supply_fields(c,b,eng,added,pins,area)
    power+=vbus_fields(c,b,eng,added,pins)
    land(b,c,'+12V_ORIN_OUT',F,[position(pins['U_EFUSE_ORIN.6']),(25.3,12.9),(27.3,10.4),position(pins['J_ORIN_12V_XT60.1'])],2.75)
    land(b,c,'+12V_ORIN_IN',F,[position(pins['XF_ORIN_2.1']),(31,18.8),(26.8,17.2),position(pins['U_EFUSE_ORIN.5'])],2.6)
    signals=low_power(c,b,eng,added,pins)
    escapes=fanout(c,b,eng,added,HIGH_SPEED)
    eng.close()
    print('Collectors:',[(x['pin'],x['placed'],x['required']) for x in power],flush=True)
    print('Escapes:',Counter('via' if isinstance(x['escape'],list) else x['escape'] for x in escapes),flush=True)
    add_legends(b,c)
    merge_zones(b,c)
    save(b)
    dump(RESULT/'seed.json',dict(pair_length_mm=lengths,retained=retained,collectors=power,escapes=escapes,local_signals=signals))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('seed','route','close','finish','junctions','contacts'))
    parser.add_argument('--seconds',type=int,default=330)
    parser.add_argument('--report')
    args=parser.parse_args()
    c=Contract(E/'logic')
    b=c.board()
    base.RESULT=RESULT
    if args.stage=='seed':
        seed(c,b)
    elif args.stage=='route':
        base.route_pass(c,b,args.seconds)
    elif args.stage=='junctions':
        dump(RESULT/'junctions.json',close_supply_junctions(c,b))
        merge_zones(b,c)
        save(b)
    elif args.stage=='contacts':
        dump(RESULT/'contacts.json',close_contacts(c,b,json.loads((RESULT/args.report).read_text())))
        merge_zones(b,c)
        save(b)
    else:
        report=json.loads((RESULT/args.report).read_text())
        invalid=remove_bad_session_copper(c,b,report) if args.stage=='finish' else {}
        if invalid:
            save(b)
            report=drc(RESULT/'pruned-drc.json')
        result=closer(c,b,report)
        if args.stage=='finish':
            result['rejected_session_items']=invalid
            result['motor_pairs']=motor_pairs(c,b)
            eng=engine(c,b,shield_for(b))
            items=copper_items(b)
            open_nets={items[i['uuid']].GetNetname() for u in report['unconnected_items']
                       for i in u['items'] if i['uuid'] in items}
            if 'HUB1_UP_DP' in open_nets:
                result['upstream_pair_landing']=connect_line(c,b,eng,[],'HUB1_UP_DP',F,
                    [(19.65,36.3),(19.7,36.25),(20.55,36.25),position(pinmap(b)['U_USB_HUB_1.11'])],width=.25)
            result['critical_links']=low_power(c,b,eng,[],pinmap(b),open_nets)
            eng.close()
            result['power_links']=short_power_lands(c,b)
            rear_legends(c,b)
        dump(RESULT/(args.stage+'-closure.json'),result)
        merge_zones(b,c)
        save(b)
    report=drc(RESULT/({'route':'custom'}.get(args.stage,args.stage)+'-drc.json'))
    print(args.stage,len(report['unconnected_items']),'open',len(report['violations']),'DRC findings',flush=True)


if __name__=='__main__':
    main()
