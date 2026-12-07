#!/usr/bin/env python3
"""Copper preparation, the single native pass and scripted closure for L49–L56."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import time

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from route_logic import (
    E, R, pcb, Contract, F, IN1, IN2, IN3, IN4, B, LAYERS, GRID,
    TRACK_KEEPOUT, HAND, GROUPS, BLADE, KEEP, HOLE_KEEP, ZONES,
    add_zone, merge_zones, new_via, via_ok, pad_xy, pname, nm, mm, vec, run,
)
from route_once import copper_keepout, local_axes, min_vias, trace

OUT = E / 'tools/out/logic'
RESULT = E / 'layout/logic/owner-cuts-checks'
REF = E / 'layout/logic/ref'
LOGIC_REGION = Polygon([(0,0),(88,0),(88,102),(90.65,102),(90.65,112),(0,112)])
CAN_REGION = Polygon([(96,0),(110,0),(110,112),(93.35,112),(93.35,102),(96,102)])
HIGH_SPEED = {'HUB1_UP_DM','HUB1_UP_DP','HUB_CASCADE2_DM','HUB_CASCADE2_DP',
              'USB_EXP1_DM','USB_EXP1_DP','USB_EXP2_DM','USB_EXP2_DP'}
ISOLATED = ('CAN_ISO_GND','+5V_CAN_ISO_BUS')
SIGNAL_LAYERS = (F, IN2, IN3, B)


def dump(path, data):
    path.write_text(json.dumps(data,indent=2)+'\n')


def position(item):
    v = item.GetPosition()
    return mm(v.x), mm(v.y)


def segment(item):
    return ((mm(item.GetStart().x),mm(item.GetStart().y)),
            (mm(item.GetEnd().x),mm(item.GetEnd().y)))


def terminal_map(board, connected):
    pins = defaultdict(dict)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() in connected:
                key = pname(pad)
                at = position(pad)
                # Duplicated contacts retain their actual geometry.
                pins[pad.GetNetname()].setdefault(key, []).append(at)
    return {n:{p:sorted(points) for p,points in by_pin.items()} for n,by_pin in pins.items()}


def designed_zones(c, board):
    for zone in list(board.Zones()):
        if not zone.GetIsRuleArea():
            board.RemoveNative(zone)
    layers = defaultdict(list)
    for name, li, points, priority in ZONES:
        if name not in c.nets:
            continue
        region = CAN_REGION if name in ISOLATED else LOGIC_REGION
        if name in ISOLATED or (name == 'LOGIC_GND' and li in (IN1, IN4)):
            geom = region
        else:
            geom = Polygon(points).intersection(region)
        if name == '+5V_SYS' and li == B:
            # Extend the outer collector to the bank-1 output and its southwest wire tap.
            geom = geom.union(box(7.6, 105.4, 33.0, 111.5))
        if name == '+12V_LOGIC' and li == B:
            geom = geom.union(box(.4, 10.5, 9.0, 23.0))
        if name == '+5V_USBC_BANK2' and li == B:
            geom = geom.union(box(11.5,84,17.2,101))
        add_zone(board,c,name,li,geom,priority)
        if li != F:
            layers[name].append(geom)
    add_zone(board,c,'+3V3_CLEAN',B,box(8.5,101.7,21,111.6),5)
    layers['+3V3_CLEAN'].append(box(8.5,101.7,21,111.6))
    for name, points in BLADE:
        add_zone(board,c,name,F,points,30)
    for name, points, prio, _, _ in HAND:
        add_zone(board,c,name,F,points,prio)
    for fp in board.GetFootprints():
        if fp.GetReference().startswith('H_LOGIC'):
            copper_keepout(board,fp.GetReference()+' copper keepout',
                           Point(*position(fp)).buffer(HOLE_KEEP,quad_segs=32))
    return {n: unary_union(geoms) for n,geoms in layers.items()}


def engine(c, board, shield=None):
    # This KiCad 9 SWIG build names the getter differently from tools/route.py.
    if not hasattr(pcb.ZONE, 'IsRuleArea'):
        pcb.ZONE.IsRuleArea = pcb.ZONE.GetIsRuleArea
    eng = R.Engine(c,board)
    for li, poly in TRACK_KEEPOUT:
        eng.poly(Polygon(poly),-1,li,0,kind=4)
    if shield and not shield.is_empty:
        eng.poly(shield,-1,IN1,0,kind=3)
    return eng


def reuse_routes(c, board, eng, added, old, include, locked=False):
    """Retain connected traces whose exact old endpoints survive the circuit and placement."""
    count = Counter()
    minimum_width = {n:c.classes[n]['width'] for n in include}
    candidates = [t for t in old.GetTracks() if t.GetNetname() in include]
    accepted = set()
    for t in candidates:
        n = t.GetNetname()
        nc = c.classes[n]
        code = board.FindNet(n).GetNetCode()
        from_item = len(added)
        if t.Type() == pcb.PCB_VIA_T:
            x,y = position(t)
            if via_ok(eng,code,nc,x,y):
                new_via(board,eng,n,nc,x,y,added)
        elif t.Type() == pcb.PCB_TRACE_T:
            li = LAYERS.index(t.GetLayer())
            a,d = segment(t)
            w = mm(t.GetWidth())
            if w+1e-5 >= minimum_width[n] and li in SIGNAL_LAYERS and eng.clear(code,li,w,nc['clearance']+.008,a,d):
                trace(board,eng,n,w,li,a,d,added)
        if len(added) > from_item:
            count[n] += 1
            accepted.add(n)
            if locked:
                added[-1].SetLocked(True)
    return dict(count), accepted


def shield_for(board):
    return unary_union([LineString(segment(t)) for t in board.GetTracks()
                        if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() in HIGH_SPEED
                        and t.GetLayer() == pcb.F_Cu]).buffer(.40)


def via_collector(c, board, eng, added, pad, region, plane, amps):
    name = pad.GetNetname()
    nc = c.classes[name]
    code = pad.GetNetCode()
    center = position(pad)
    count = min_vias(amps)
    area = region.intersection(plane).buffer(-.48)
    if area.is_empty:
        return dict(pin=pname(pad),amps=amps,required=count,placed=0)
    x0,y0,x1,y1 = area.bounds
    step = .8
    lattice = [(round(x0+i*step,3),round(y0+j*step,3))
               for i in range(1+int((x1-x0)/step)) for j in range(1+int((y1-y0)/step))]
    placed = []
    for x,y in sorted(lattice,key=lambda p:math.dist(p,center)):
        if len(placed) == count:
            break
        if area.covers(Point(x,y)) and via_ok(eng,code,nc,x,y):
            new_via(board,eng,name,nc,x,y,added)
            added[-1].SetLocked(True)
            placed.append([x,y])
    if placed:
        add_zone(board,c,name,F,region,51,minw=.16)
    return dict(pin=pname(pad),amps=amps,required=count,placed=len(placed),vias=placed)


def row_info(fp, pad, family):
    x,y,ca,sa = local_axes(fp,pad)
    if family in ('GH','USB-C'):
        return (0,1), x, y, ca, sa
    if family in ('leaded','hub'):
        return (1 if x > 0 else -1,0), y, abs(x), ca, sa
    if abs(x) >= abs(y):
        return (1 if x > 0 else -1,0), y, abs(x), ca, sa
    return (0,1 if y > 0 else -1), x, abs(y), ca, sa


def first_layer_touch(pad, vias, wires):
    name = pad.GetNetname()
    p = Point(*position(pad))
    return any(p.distance(g) <= .035 for g in wires.get(name,())) or any(p.distance(g) <= .35 for g in vias.get(name,()))


def fanout(c, board, eng, added, direct_nets):
    result = []
    vias, wires = defaultdict(list), defaultdict(list)
    for item in board.GetTracks():
        name = item.GetNetname()
        if item.Type() == pcb.PCB_VIA_T:
            vias[name].append(Point(*position(item)))
        elif item.Type() == pcb.PCB_TRACE_T and item.GetLayer() == pcb.F_Cu:
            wires[name].append(LineString(segment(item)))
    for fp in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
        ref = fp.GetReference()
        pkg = c.byref[ref]['footprint'].split(':')[-1]
        if 'JST_GH' in pkg:
            family = 'GH'
        elif ref.startswith('J_USBC'):
            family = 'USB-C'
        elif ref.startswith('U_USB_HUB'):
            family = 'hub'
        elif pkg.startswith(('SOIC','TSSOP','SOT','VSSOP')):
            family = 'leaded'
        elif ref == 'U_USBC_UP_CC' or ref.startswith(('U_EFUSE','U_USBC_PORT','U_BUCK_')):
            family = 'QFN'
        else:
            continue
        rows = defaultdict(list)
        for pad in fp.Pads():
            if pad.GetAttribute() != pcb.PAD_ATTRIB_SMD or pad.GetNetname() not in c.classes:
                continue
            normal, tangent, radial, ca, sa = row_info(fp,pad,family)
            rows[normal].append((tangent,radial,ca,sa,pad))
        for (nx,ny), row in rows.items():
            ordered = sorted(row,key=lambda data:(data[0],data[1]))
            tangents = sorted({round(a,3) for a,_,_,_,_ in ordered})
            mid_line = (tangents[0]+tangents[-1])/2
            center_rank = (len(tangents)-1)/2
            for tangent,radial,ca,sa,pad in ordered:
                name = pad.GetNetname()
                nc = c.classes[name]
                at = position(pad)
                rec = dict(pin=pname(pad),net=name,family=family)
                result.append(rec)
                if name in direct_nets or first_layer_touch(pad,vias,wires):
                    rec['escape'] = 'retained local path or collector'
                    continue
                if family in ('USB-C','QFN') and (pad.GetSize().x >= nm(1.2) and pad.GetSize().y >= nm(1.2)):
                    rec['escape'] = 'wide shared land'
                    continue
                normal = (nx*ca+ny*sa,-nx*sa+ny*ca)
                tangent_vec = (sa,ca) if nx else (ca,-sa)
                rank = tangents.index(round(tangent,3))
                pitch = 1.25 if family == 'GH' else .85
                shift = mid_line+(rank-center_rank)*pitch-tangent
                if len(tangents) <= 2 and family != 'GH':
                    shift = 0
                depth = 1.3 + abs(shift)*.78
                tip = tuple(a+.48*n for a,n in zip(at,normal))
                dst = tuple(round((a+depth*n+shift*t)/GRID)*GRID
                            for a,n,t in zip(at,normal,tangent_vec))
                w = min(nc['width'],max(.16,min(mm(pad.GetSize().x),mm(pad.GetSize().y))-.07))
                code = pad.GetNetCode()
                if all(eng.clear(code,F,w,nc['clearance']+.012,*leg) for leg in ((at,tip),(tip,dst))) and via_ok(eng,code,nc,*dst):
                    if w < nc['width']-1e-6:
                        land = LineString([at,tip,dst]).buffer(w/2)
                        add_zone(board,c,name,F,land,70,minw=.16)
                        eng.poly(land,code,F,nc['clearance'])
                    else:
                        for a,d in ((at,tip),(tip,dst)):
                            trace(board,eng,name,w,F,a,d,added)
                            added[-1].SetLocked(True)
                    new_via(board,eng,name,nc,*dst,added)
                    added[-1].SetLocked(True)
                    rec['escape'] = list(dst)
                else:
                    rec['escape'] = 'blocked at planned lead row'
                    rec['target'] = list(dst)
    return result


def connect_line(c, board, eng, added, name, layer, points, width=None, lock=True):
    nc = c.classes[name]
    w = nc['width'] if width is None else width
    code = board.FindNet(name).GetNetCode()
    legs = [(a,d) for a,d in zip(points,points[1:]) if math.dist(a,d) > 1e-5]
    if not all(eng.clear(code,layer,w,nc['clearance']+.008,a,d) for a,d in legs):
        return False
    for a,d in legs:
        trace(board,eng,name,w,layer,a,d,added)
        added[-1].SetLocked(lock)
    return bool(legs)


def seed(c, board):
    if list(board.GetTracks()):
        raise SystemExit('Preparation expects a placed board without tracks')
    planes = designed_zones(c,board)
    snapshots = [pcb.LoadBoard(str(REF/name/'logic.kicad_pcb'))
                 for name in ('last-routed-project','before-owner-cuts-project')]
    now = terminal_map(board,c.classes)
    added = []
    eng = engine(c,board)
    source_info = []
    handled = set()
    direct_nets = set()
    for old in snapshots:
        then = terminal_map(old,c.classes)
        eligible = {n for n in now if n not in handled and now[n] == then.get(n)}
        critical = {n for n in eligible if n in HIGH_SPEED or n.endswith(('_XI','_XO','_SW','_FB','_BOOT'))}
        good, seen = reuse_routes(c,board,eng,added,old,critical,locked=True)
        handled |= seen
        direct_nets |= seen
        source_info.append([then,good])
    shield = shield_for(board)
    if not shield.is_empty:
        eng.poly(shield,-1,IN1,0,kind=3)
    positive = [
        ('TP_TAP_12V.1',17.5,(.7,10.8,10,22)),
        ('TP_TAP_GND_1.1',17.5,(.55,16.3,7.8,25.0)),
        ('TP_TAP_5V.1',17.5,(7.8,103,14.0,111.4)),
        ('TP_TAP_GND_2.1',17.5,(12.2,102.8,17.0,111.4)),
        ('TP_TAP_3V3.1',1.7,(16.0,105.9,20.0,111.3)),
        ('L_BUCK5_B1.2',17.5,(24.0,65.1,39.5,71.4)),
        ('L_BUCK5_B2.2',10.56,(25.1,85.8,39.1,94)),
        ('U_BUCK_5V_BANK1.2',1.1,(17.8,74.6,24,80.1)),
        ('U_BUCK_5V_BANK2.2',4.532,(19.1,96.3,24.7,102.3)),
        ('U_EFUSE_PORT_1.5',4.56,(12.95,83,16.85,88.6)),
        ('U_EFUSE_PORT_2.5',4.56,(3.95,80.65,8.05,85.9)),
        ('U_EFUSE_SBC_HDR.5',4.56,(11.2,88.55,14.9,92.8)),
        ('U_LDO_3V3_CLEAN.2',1.7,(72.9,58.1,76.4,62.5)),
        ('J_CAN5V_IN.1',.45,(95,103.0,98.25,105.8)),
        ('J_CAN5V_IN.3',.45,(95,106.8,98.25,108.35)),
        ('J_CAN5V_IN.2',.45,(95,105.2,98.25,106.75)),
        ('J_CAN5V_IN.4',.45,(95,108.7,98.25,111.5)),
    ]
    pins = {pname(p):p for f in board.GetFootprints() for p in f.Pads() if p.GetNetname() in c.classes}
    loads = []
    for key, amps, bounds in positive:
        p = pins[key]
        area = box(*bounds).union(Point(*position(p)).buffer(.55))
        loads.append(via_collector(c,board,eng,added,p,area,planes[p.GetNetname()],amps))
    p = pins['L_BUCK5_B2.2']
    bank2 = via_collector(c,board,eng,added,p,box(11.8,84.6,16,100.6),box(11.8,84,16.0,101),10.56)
    # The two saved plane collectors were fed from the inductor. Join the new board's
    # overlap directly to the bottom supply. The extra top overlap acts as current spreader.
    loads.append({**bank2,'pin':'bank-2 bottom/In3 bridge'})
    print('Collector vias:', [(r['pin'],r['placed'],r['required']) for r in loads],flush=True)
    # Orin output uses the short direct north path to its fixed XT60.
    a = position(pins['U_EFUSE_ORIN.6'])
    d = position(pins['J_ORIN_12V_XT60.1'])
    out = LineString([a,(25.3,12.9),(27.3,10.4),d]).buffer(1.25,join_style=2)
    add_zone(board,c,'+12V_ORIN_OUT',F,out,39,minw=.2)
    # The new Orin connection crosses the former shunt location on top.
    orin = [pins[r] for r in ('XF_ORIN_2.1','U_EFUSE_ORIN.5')]
    a,d = [position(p) for p in orin]
    area = LineString([a,(31.0,18.8),(26.8,17.2),d]).buffer(1.15,join_style=2)
    add_zone(board,c,'+12V_ORIN_IN',F,area,39,minw=.2)
    # Routes of unaffected signals remain available around the new fan-out rows.
    fan = fanout(c,board,eng,added,direct_nets)
    for i,old in enumerate(snapshots):
        then = source_info[i][0]
        eligible = {n for n in now if n not in handled and now[n] == then.get(n)
                    and c.classes[n]['method'] == 'track'}
        more, seen = reuse_routes(c,board,eng,added,old,eligible)
        handled |= seen
        source_info[i][1].update(more)
    eng.close()
    merge_zones(board,c)
    dump(RESULT/'fanout.json',dict(collectors=loads,fanout=fan,retained=[r for _,r in source_info]))
    print('Per-pin escape results:',Counter(r['escape'] if isinstance(r['escape'],str) else 'via' for r in fan),flush=True)


def save(board, target=None):
    R.fill(board)
    pcb.SaveBoard(str(target or OUT/'logic.kicad_pcb'),board)


def drc(path, board=None, parity=False):
    command=['kicad-cli','pcb','drc','--format','json','--severity-all']
    if parity:
        command.append('--schematic-parity')
    command.extend(['-o',str(path),str(board or OUT/'logic.kicad_pcb')])
    run(command)
    return json.loads(path.read_text())


def copper_items(board):
    return {o.m_Uuid.AsString():o for o in [*board.GetTracks(),*board.Zones(),
            *(p for f in board.GetFootprints() for p in f.Pads())]}


def area_near(zone, li):
    return R.shape(zone.GetFilledPolysList(LAYERS[li]))


def close_direct(c, board, notes):
    """Close near collinear ends and common-plane islands with straight copper only."""
    items = copper_items(board)
    eng = engine(c,board,shield_for(board))
    added = []
    results = []
    for entry in notes['unconnected_items']:
        ends = [items.get(o['uuid']) for o in entry['items']]
        if len(ends) != 2 or any(o is None for o in ends):
            continue
        a,d = ends
        name = a.GetNetname()
        if name not in c.classes or name != d.GetNetname() or name in HIGH_SPEED:
            continue
        nc = c.classes[name]
        # Use measured line endpoints. Make a branch off a track's endpoint rather than
        # relying on a rounded coordinate to connect along the middle of a segment.
        def points(item, li):
            if isinstance(item,pcb.ZONE):
                return ()
            if item.Type() == pcb.PCB_TRACE_T:
                return segment(item) if item.GetLayer() == LAYERS[li] else ()
            if isinstance(item,pcb.PAD) and not item.IsOnLayer(LAYERS[li]):
                return ()
            return (position(item),)
        for li in SIGNAL_LAYERS:
            feasible = [(p,q) for p in points(a,li) for q in points(d,li) if 1e-4 < math.dist(p,q) < 5]
            if any(connect_line(c,board,eng,added,name,li,[p,q],lock=False) for p,q in feasible):
                results.append((name,'straight',entry['items']))
                break
        else:
            if not isinstance(a,pcb.ZONE) or not isinstance(d,pcb.ZONE):
                continue
            layers = [next((i for i,x in enumerate(LAYERS) if z.IsOnLayer(x)),None) for z in (a,d)]
            if None in layers or layers[0] == layers[1]:
                continue
            area = area_near(a,layers[0]).intersection(area_near(d,layers[1])).buffer(-.4)
            if area.is_empty:
                continue
            xyz = area.representative_point()
            spot = (round(xyz.x,3),round(xyz.y,3))
            # Full-current loads already have their calculated fields; this adds only a bridge
            # within local plane copper for fragments with no native layer connection.
            if name in ('LOGIC_GND','CAN_ISO_GND') and via_ok(eng,a.GetNetCode(),nc,*spot):
                new_via(board,eng,name,nc,*spot,added)
                added[-1].SetLocked(True)
                results.append((name,'plane stitch',entry['items']))
    eng.close()
    return results


def route_pass(c, board, seconds):
    marker = RESULT/'custom.started'
    with marker.open('x') as f:
        f.write('One native full-board pass with keep_tracks\n')
    c.config['keep_tracks'] = True
    before = json.loads((RESULT/'seed-drc.json').read_text())
    before['unconnected_items'] = [v for v in before['unconnected_items']
                                   if not any(f'[{net}]' in i['description']
                                              for net in HIGH_SPEED for i in v['items'])]
    eng = engine(c,board,shield_for(board))
    added = []
    failed = R.route_open(c,board,eng,before,time.monotonic()+seconds,added)
    eng.close()
    dump(RESULT/'custom.json',dict(keep_tracks=True,added=len(added),failed=failed))
    save(board)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=('seed','route','close'))
    ap.add_argument('--seconds',type=int,default=300)
    ap.add_argument('--from-drc',type=Path)
    ap.add_argument('--to-drc',type=Path)
    args = ap.parse_args()
    RESULT.mkdir(exist_ok=True)
    c = Contract(E/'logic')
    b = c.board()
    if args.stage == 'seed':
        seed(c,b)
        save(b)
        result = drc(RESULT/'seed-drc.json')
    elif args.stage == 'route':
        route_pass(c,b,args.seconds)
        result = drc(RESULT/'custom-drc.json')
    else:
        initial = json.loads(args.from_drc.read_text())
        closed = close_direct(c,b,initial)
        dump(args.to_drc.with_suffix('.closure.json'),closed)
        save(b)
        result = drc(args.to_drc)
    print(args.stage,len(result['unconnected_items']),'open',len(result['violations']),'DRC findings',flush=True)


if __name__ == '__main__':
    main()
