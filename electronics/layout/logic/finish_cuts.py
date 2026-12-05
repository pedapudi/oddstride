#!/usr/bin/env python3
"""Finish local copper and service legends on the owner-cuts layout."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
import re
import runpy

from shapely.geometry import LineString, Point, box
from shapely.ops import nearest_points

from route_cuts import (
    E, OUT, RESULT, Contract, pcb, F, IN1, IN4, LAYERS, HIGH_SPEED, position,
    segment, engine, shield_for, copper_items, connect_line, via_ok, new_via, min_vias,
    trace, save, drc, vec, nm, mm, add_zone, merge_zones, close_direct, area_near,
)


BOARD = OUT/'logic.kicad_pcb'
RETURN_NETS = {'LOGIC_GND','CAN_ISO_GND'}
TAP_FAULT = {'+12V_LOGIC':17.5,'+5V_SYS':17.5,'+5V_USBC_BANK2':10.56,
             '+5V_CAN_ISO_BUS':.9,'CAN_ISO_GND':.9,'+3V3_CLEAN':1.7}
BOARD_HOLES = (0.0,0.0,110.0,112.0)


def via_topology(c, b, eng, added, name, active, region, required):
    """Use one via row for a light pin or a rectangular collector for load current."""
    cls = c.classes[name]
    code = b.FindNet(name).GetNetCode()
    region = region.intersection(box(*BOARD_HOLES).buffer(-.65))
    if region.is_empty:
        return 0
    if required == 1:
        closest = nearest_points(Point(*active),region)[1]
        x,y = closest.x,closest.y
        directed = [tuple(round(q,3) for q in xy)
                    for xy in ((x,y),(x+.55,y),(x-.55,y),(x,y+.55),(x,y-.55))]
        for xy in directed:
            if not region.covers(Point(*xy)) or not via_ok(eng,code,cls,*xy):
                continue
            if not connect_line(c,b,eng,added,name,F,[active,xy],lock=False):
                continue
            new_via(b,eng,name,cls,*xy,added)
            return 1
        return 0
    x0,y0,x1,y1 = region.bounds
    grid = .8
    sites = [(round(x0+i*grid,3),round(y0+j*grid,3))
             for i in range(1+int((x1-x0)/grid)) for j in range(1+int((y1-y0)/grid))]
    sites = [p for p in sites if region.covers(Point(*p))]
    placed = []
    for xy in sorted(sites,key=lambda x:math.dist(x,active)):
        if via_ok(eng,code,cls,*xy):
            placed.append(xy)
        if len(placed) == required:
            break
    if len(placed) != required:
        return 0
    for xy in placed:
        new_via(b,eng,name,cls,*xy,added)
        added[-1].SetLocked(True)
    # No narrow derived conductor is substituted for a full-current pad/plane transition.
    return len(placed)


def closer(c,b,report):
    completed = close_direct(c,b,report)
    closed_pairs = {tuple(i['uuid'] for i in items) for _,_,items in completed}
    for fp in b.GetFootprints():
        if fp.GetReference() in ('XF_ORIN_1','XF_ORIN_2'):
            for pad in fp.Pads():
                pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    eng = engine(c,b,shield_for(b))
    items = copper_items(b)
    result = []
    added = []
    for v in report['unconnected_items']:
        ids = tuple(e['uuid'] for e in v['items'])
        if len(ids) != 2 or ids in closed_pairs or any(i not in items for i in ids):
            continue
        a,d = (items[i] for i in ids)
        if isinstance(a,pcb.ZONE):
            a,d = d,a
        name = a.GetNetname()
        if name not in c.classes or name != d.GetNetname() or name in HIGH_SPEED:
            continue
        if isinstance(d,pcb.ZONE) and isinstance(a,pcb.PAD) and a.IsOnLayer(pcb.F_Cu):
            li = next((i for i,l in enumerate(LAYERS) if d.IsOnLayer(l)),None)
            if li is None or li==F:
                continue
            at = position(a)
            pin = a.GetParentFootprint().GetReference()
            high = pin.startswith(('TP_TAP','XF_ORIN','U_BUCK','U_EFUSE','L_BUCK','J_CAN5V_IN')) and name not in RETURN_NETS
            # High-current package lands were laid out as calculated arrays. An isolated
            # signal-style via is suitable only for an ordinary decoupler or logic pin.
            if high or pin.startswith('TP_TAP') or name in RETURN_NETS and pin.startswith(('U_BUCK','J_ORIN','J_UMB','J_SBC')):
                continue
            copper = area_near(d,li).buffer(-.31)
            site = copper.intersection(Point(*at).buffer(2.2))
            if via_topology(c,b,eng,added,name,at,site,1):
                result.append(dict(net=name,mode='pin-to-plane',ends=v['items']))
        elif isinstance(a,pcb.ZONE) and isinstance(d,pcb.ZONE):
            if name not in TAP_FAULT:
                continue
            la,ld = [next((i for i,l in enumerate(LAYERS) if z.IsOnLayer(l)),None) for z in (a,d)]
            if None in (la,ld) or la == ld:
                continue
            overlap = area_near(a,la).intersection(area_near(d,ld)).buffer(-.5)
            if overlap.is_empty:
                continue
            q = overlap.representative_point()
            count = via_topology(c,b,eng,added,name,(q.x,q.y),overlap,min_vias(TAP_FAULT[name]))
            if count:
                result.append(dict(net=name,mode='overlapping plane collector',vias=count,ends=v['items']))
        elif a.Type() == d.Type() == pcb.PCB_TRACE_T and a.GetLayer()==d.GetLayer():
            li = LAYERS.index(a.GetLayer())
            if li in (IN1,IN4) or c.classes[name]['method']!='track':
                continue
            start,end = min(((pa,pb) for pa in segment(a) for pb in segment(d)),
                            key=lambda q:math.dist(*q))
            dx,dy = (end[0]-start[0],end[1]-start[1])
            if math.dist(start,end)>5 or not dx or not dy:
                continue
            xstep = math.copysign(min(abs(dx),abs(dy)),dx)
            ystep = math.copysign(min(abs(dx),abs(dy)),dy)
            corner = start[0]+xstep,start[1]+ystep
            if connect_line(c,b,eng,added,name,li,[start,corner,end],lock=False):
                result.append(dict(net=name,mode='45 degree elbow',ends=v['items']))
    eng.close()
    return dict(straight_or_stitch=len(completed),localized=result,new_items=len(added))


def add_legends(b,c):
    service = c.config['service']
    labels = dict(service['labels'])
    labels.update({'mark '+ref:label for ref,label in service['marks'].items()})
    for ref, label in labels.items():
        art = pcb.PCB_TEXT(b)
        art.SetText(label['text'])
        art.SetLayer(pcb.F_SilkS)
        art.SetPosition(vec(label['x'],label['y']))
        art.SetTextAngleDegrees(label.get('rot',0))
        height = label['h_mm']
        art.SetTextSize(vec(min(height,.8*label['w_mm']/len(label['text'])),height))
        art.SetTextThickness(nm(min(.2,height*.14)))
        b.Add(art)
    for fp in b.GetFootprints():
        r=fp.GetReference()
        if not r.startswith('TP_TAP_'):
            continue
        text = r.removeprefix('TP_TAP_').partition('_')[0]
        art = pcb.PCB_TEXT(b)
        art.SetText(text)
        art.SetLayer(pcb.B_SilkS)
        art.SetMirrored(True)
        art.SetPosition(fp.GetPosition())
        art.SetTextSize(vec(.95,.95))
        art.SetTextThickness(nm(.15))
        b.Add(art)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('report',type=str)
    args=ap.parse_args()
    c=Contract(E/'logic')
    b=c.board()
    report = json.loads(open(args.report).read())
    changes = closer(c,b,report)
    add_legends(b,c)
    merge_zones(b,c)
    save(b)
    # Back-side legends and the pin-1 mark are attached to the nine GH8 footprints.
    runpy.run_path(str(E/'layout/logic/expansion_silk.py'),run_name='__main__')
    b=c.board()
    for fp in b.GetFootprints():
        r = fp.GetReference()
        if not r.startswith('J_EXP_'):
            continue
        label = c.config['service']['labels'][r]['text']
        for item in list(fp.GraphicalItems()):
            if isinstance(item,pcb.PCB_TEXT) and item.GetLayer()==pcb.F_SilkS and item.GetText()==label:
                fp.Remove(item)
    pcb.SaveBoard(str(BOARD),b)
    (RESULT/'final-closure.json').write_text(json.dumps(changes,indent=2)+'\n')
    print(changes['straight_or_stitch']+len(changes['localized']),'scripted closure actions')


if __name__=='__main__':
    main()
