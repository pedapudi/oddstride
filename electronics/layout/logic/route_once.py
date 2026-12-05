#!/usr/bin/env python3
"""Prepare the logic-board escapes and complete its native ratsnest in one routing pass."""
from __future__ import annotations

import argparse
import collections
import json
import math
import time

from route_logic import (
    E, R, pcb, Contract, F, IN1, IN2, IN3, IN4, B, LAYERS, GRID, TRACK_KEEPOUT,
    ZONES, BLADE, HAND, HOLE_KEEP, KEEP, SCRIPTED, SIGNAL_LAYERS, FONLY,
    add_zone, merge_zones, script_pair, route_group, pad_xy, pname, via_ok,
    new_via, nm, mm, vec, pad_shape, dump, run, via_field2,
)
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

OUT = E / 'tools/out/logic'
REFERENCE = E / 'layout/logic/ref/last-routed-project/logic.kicad_pcb'
WIDTH_MARGIN = .025
THROUGH_VIA_AMPS = .5
SHARING_MARGIN = 1.25


def min_vias(amps):
    return math.ceil(SHARING_MARGIN * amps / THROUGH_VIA_AMPS)


def copper_keepout(board, name, polygon, *, tracks=True, vias=True, pours=True):
    zone = pcb.ZONE(board)
    zone.SetIsRuleArea(True)
    zone.SetZoneName(name)
    zone.SetLayerSet(pcb.LSET.AllCuMask())
    zone.SetDoNotAllowTracks(tracks)
    zone.SetDoNotAllowVias(vias)
    zone.SetDoNotAllowCopperPour(pours)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in list(polygon.exterior.coords)[:-1]:
        outline.Append(nm(x), nm(y))
    board.Add(zone)
    KEEP.append(zone)


def trace(board, eng, name, width, layer, a, d, added):
    R.trace(board, eng, name, {**eng.c.classes[name], 'width': width}, layer, a, d, added)


def saved_drc(board, path):
    R.fill(board)
    pcb.SaveBoard(str(OUT / 'logic.kicad_pcb'), board)
    args = ['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity',
            '--severity-all', '-o', str(path), str(OUT / 'logic.kicad_pcb')]
    run(args)
    return json.loads(path.read_text())


def retained_paths(c, board, eng, added, names):
    """Use the existing engineered ends and critical paths for stationary packages."""
    ref = pcb.LoadBoard(str(REFERENCE))
    counts = collections.Counter()
    for item in ref.GetTracks():
        name = item.GetNetname()
        if name not in names:
            continue
        nc = c.classes[name]
        code = board.FindNet(name).GetNetCode()
        a = (mm(item.GetStart().x), mm(item.GetStart().y))
        if item.Type() == pcb.PCB_VIA_T:
            if via_ok(eng, code, nc, *a):
                new_via(board, eng, name, nc, *a, added)
                counts[name] += 1
        elif item.Type() == pcb.PCB_TRACE_T:
            d = (mm(item.GetEnd().x), mm(item.GetEnd().y))
            layer, width = LAYERS.index(item.GetLayer()), mm(item.GetWidth())
            if eng.clear(code, layer, width, nc['clearance'] + WIDTH_MARGIN, a, d):
                trace(board, eng, name, width, layer, a, d, added)
                counts[name] += 1
    return dict(counts)


def near_layout_zones(c, b):
    for name, layer, points, priority in ZONES:
        # Bank-2 bottom collector overlaps the In3 strip between x=12 and x=16.
        # Keep a straight belt of overlap near the output and out of the blade.
        if name == '+5V_USBC_BANK2' and layer == B:
            points = [(12, 84), (43, 84), (43, 101), (12, 101)]
        add_zone(b, c, name, layer, points, priority)
    for name, points, priority, _, _ in HAND:
        add_zone(b, c, name, F, points, priority)
    for name, points in BLADE:
        add_zone(b, c, name, F, points, 30)
    for fp in b.GetFootprints():
        if fp.GetReference().startswith('H_LOGIC'):
            p = fp.GetPosition()
            copper_keepout(b, fp.GetReference()+' copper keepout',
                           Point(mm(p.x), mm(p.y)).buffer(HOLE_KEEP, quad_segs=32))


def bank2_bridge(c, b, eng, added):
    name = '+5V_USBC_BANK2'
    code, nc = b.FindNet(name).GetNetCode(), c.classes[name]
    legal = [tuple(round(v, 3) for v in (x,84.8+.8*i))
             for i in range(20) for x in (12.55,13.35,14.15,14.95,15.75)]
    positions = []
    target = min_vias(9.0)
    for xy in sorted(legal, key=lambda p: math.dist(p,(14.15,92.4))):
        if via_ok(eng, code, nc, *xy):
            new_via(b, eng, name, nc, *xy, added)
            positions.append(xy)
            if len(positions) == target:
                break
    return {'required':target,'placed':positions}


def load_fields(c,b,eng,added,byn):
    """Attach the high-current via banks before low-current row escapes."""
    pins={pname(p):p for nets in byn.values() for p in nets}
    specs=(
        ('L_BUCK5_B1.2', 2.352, (29.23,68.75), (4.1,2.25), .80),
        ('L_BUCK5_B2.2', 9.0, (31.53,89.65), (5.5,3.3), 2.0),
        ('U_BUCK_5V_BANK1.2', 1.185, (20.0,77.7), (3.0,1.4), .50),
        ('U_BUCK_5V_BANK2.2', 4.532, (21.4,99.2), (3.2,2.0), .70),
        ('U_EFUSE_PORT_1.5', 4.56, (14.9,85.8), (1.95,2.8), .65),
        ('U_EFUSE_PORT_2.5', 4.56, (6.0,83.25), (2.05,2.6), .65),
        ('U_EFUSE_SBC_USB.5', 4.56, (14.0,28.9), (1.85,2.3), .65),
        ('U_EFUSE_SBC_HDR.5', 4.56, (13.05,90.65), (1.85,2.15), .65),
        ('U_EFUSE_SCREW.5', .762, (16.8,96.8), (1.8,2.0), .50),
        ('U_LDO_3V3_CLEAN.2', 1.1, (74.75,60.3), (1.1,2.1), .55),
        ('J_CAN5V_IN.1', .45, (97.1,104.35), (1.15,1.4), .40),
        ('J_CAN5V_IN.3', .45, (97.1,107.55), (1.15,1.0), .40),
        ('J_CAN5V_IN.2', .45, (97.1,106.0), (1.15,1.0), .30),
        ('J_CAN5V_IN.4', .45, (97.1,109.6), (1.15,1.0), .30),
    )
    records=[]
    for ref,amps,at,half,width in specs:
        p=pins[ref]; name=p.GetNetname()
        nc=c.classes[name];code=b.FindNet(name).GetNetCode()
        a=pad_xy(p);d=at
        # A bank has its own continuous top collector. Its throat may be no
        # wider than the fixed IC contact. DRC and the current solve see the actual fill.
        hx,hy=half
        area=box(d[0]-hx,d[1]-hy,d[0]+hx,d[1]+hy)
        center=Point(*a)
        if not area.covers(center):
            # Make this land only if a straight exit to the collector preserves other pad clearances.
            if not eng.clear(code,F,width,nc['clearance'],a,d):
                records.append({'pin':ref,'amps':amps,'required':min_vias(amps),'placed':0,'reason':'collector throat obstructed'})
                continue
            area=area.union(LineString((a,d)).buffer(width/2))
        before=len(added)
        count=via_field2(b,c,eng,name,area,min_vias(amps),at,added)
        if count:
            add_zone(b,c,name,F,area,45)
            for t in added[before:]:
                x,y=mm(t.GetPosition().x),mm(t.GetPosition().y)
                eng.segment(code,F,nc['clearance'],.35,(x,y),(x,y))
        records.append({'pin':ref,'amps':amps,'required':min_vias(amps),'placed':count})
    return records


def local_axes(foot, pad):
    origin = foot.GetPosition()
    dx, dy = mm(pad.GetPosition().x-origin.x), mm(pad.GetPosition().y-origin.y)
    angle = math.radians(foot.GetOrientationDegrees())
    ca, sa = math.cos(angle), math.sin(angle)
    return dx*ca-dy*sa, dx*sa+dy*ca, ca, sa


def fanout(b, c, eng, added, pairs):
    """Lay the outward, pitch-ordered escapes without prioritizing nets by supply class."""
    results = {}
    for fp in sorted(b.GetFootprints(), key=lambda f:f.GetReference()):
        ref = fp.GetReference()
        lead_pads = [p for p in fp.Pads() if p.GetAttribute() == pcb.PAD_ATTRIB_SMD
                     and p.GetNetname() in c.classes]
        if not (ref.startswith(('U_', 'J_', 'Y_')) and lead_pads):
            continue
        pkg = c.byref[ref]['footprint'].split(':',1)[1]
        gh = 'JST_GH_BM' in pkg
        usb = ref.startswith('J_USBC')
        straight_rows = 'SOIC' in pkg or 'TSSOP' in pkg or 'SOT-' in pkg
        fine = 'QFN' in pkg or 'TPS56' in pkg or straight_rows
        plans = []
        for pad in lead_pads:
            dx, dy, ca, sa = local_axes(fp,pad)
            if gh:
                nx, ny, tangential, pitch = 0,1,dx,1.25
            elif usb:
                sign = 1 if dy >= 0 else -1
                nx, ny, tangential, pitch = 0,sign,dx,.50
            else:
                # SOIC/TSSOP leads exit along local X. On a QFN use the closest side.
                side_x = straight_rows or abs(dx) > abs(dy)
                nx, ny = ((1 if dx>=0 else -1,0) if side_x else (0,1 if dy>=0 else -1))
                tangential, pitch = (dy if side_x else dx),(.50 if fine else .80)
            plans.append((nx,ny,tangential,pitch,ca,sa,pad))
        footprints = []
        for nx,ny,tangent,pitch,ca,sa,p in plans:
            refpad, name = pname(p), p.GetNetname()
            nc = c.classes[name]
            if name in pairs or name.endswith(('_XI','_XO','_SW')) or name.startswith('ORIN_SNS_'):
                footprints.append([refpad,name,'local or controlled-impedance path'])
                continue
            if p.GetSize().x >= nm(1.4) and p.GetSize().y >= nm(1.4) and not gh and not usb:
                footprints.append([refpad,name,'wide land, attach via group outside the lead rows'])
                continue
            row=sorted(t for ax,ay,t,*_ in plans if (ax,ay)==(nx,ny))
            index=min(range(len(row)), key=lambda i:abs(row[i]-tangent))
            # Alternate two depths at a half-millimetre pin pitch. Move diagonally only after
            # clearing the neighbouring lead tips. GH pitch permits a single transverse row.
            depth = 1.45 + (0.80 if not gh and index % 2 else 0.0)
            x,y = pad_xy(p)
            normal=(nx*ca+ny*sa,-nx*sa+ny*ca)
            tangent_axis=(-normal[1],normal[0])
            side=0 if gh else .13 * (1 if index >= len(row)/2 else -1)
            mid=(x+.6*normal[0],y+.6*normal[1])
            d=tuple(round((u+depth*n+side*t)/GRID)*GRID
                    for u,n,t in zip((x,y),normal,tangent_axis))
            code=b.FindNet(name).GetNetCode()
            width=min(nc['width'],max(.20,min(mm(p.GetSize().x), mm(p.GetSize().y))-.06))
            if (via_ok(eng, code, nc, *d)
                    and eng.clear(code, F, width, nc['clearance']+WIDTH_MARGIN, (x,y), mid)
                    and eng.clear(code, F, width, nc['clearance']+WIDTH_MARGIN, mid, d)):
                if nc['method'] in ('plane','pour') and width < nc['width']:
                    # Board-level pad neck stays a copper land through the track body.
                    land=LineString([(x,y),mid,d]).buffer(width/2,quad_segs=8)
                    add_zone(b,c,name,F,land,70,minw=.16)
                    eng.poly(land,code,F,nc['clearance'])
                else:
                    trace(b,eng,name,width,F,(x,y),mid,added)
                    trace(b,eng,name,width,F,mid,d,added)
                new_via(b,eng,name,nc,*d,added)
                footprints.append([refpad,name,'escape',d])
            else:
                footprints.append([refpad,name,'blocked planned via'])
        results[ref]=footprints
    return results


def seed(c,b):
    near_layout_zones(c,b)
    eng=R.Engine(c,b)
    for layer, poly in TRACK_KEEPOUT:
        eng.poly(Polygon(poly), -1, layer, 0, kind=4)
    added=[]
    byn=collections.defaultdict(list)
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() in c.classes:
                byn[pad.GetNetname()].append(pad)
    pairs={name for p in c.pairs for name in p['nets']}
    # Keep the fixed high-speed hub exits and the existing Kelvin and crystal paths.
    # The two camera routes are explicitly reevaluated where the new GH8 enters their lane.
    wanted={n for n in c.nets if n.startswith(('HUB1_UP_', 'HUB_CASCADE2_', 'USB_EXP1_','USB_EXP2_'))}
    wanted|={n for n in c.nets if n.endswith(('_XI','_XO')) or 'KELVIN' in n or n.startswith('ORIN_SNS_')}
    wanted|={'+12V_ORIN_IN','+12V_ORIN_SNS','+12V_ORIN_OUT','BUCK5_B1_SW','BUCK5_B2_SW'}
    # Place the stationary high-speed lanes first. Camera 2 needs a new coupled
    # path because the GH8 signal row now spans the original launch corridor.
    wanted -= {'USB_EXP2_DM','USB_EXP2_DP'}
    result={'retained_critical_segments':retained_paths(c,b,eng,added,wanted)}
    camera2=next(p for p in c.pairs if 'USB_EXP2_DM' in p['nets'])
    result['camera2_pair']=R.route_pair(c,b,eng,{**camera2,'launch_mm':1.5},byn,added,time.monotonic()+25)
    print('camera 2 pair',result['camera2_pair'],flush=True)
    # Simple two-terminal USB FS and CAN links also get adjacent F.Cu lanes.
    coupled=[]
    for cname in ('USBS','CAN'):
        names=[n for n,nc in c.classes.items() if nc['name'].partition('_')[0]==cname]
        for name in sorted(names):
            if name.endswith(('_DM','_DN')):
                peer=name[:-2]+'DP'
            elif '_H_' in name:
                peer=name.replace('_H_','_L_',1)
            elif name.endswith('_H'):
                peer=name[:-1]+'L'
            else:
                continue
            if peer in names and len(byn[name])==len(byn[peer])==2:
                result_pair=R.route_pair(c,b,eng,{'nets':[name,peer],'gap_mm':.20,'tolerance_mm':1.25,
                                                   'launch_mm':1.4},byn,added,time.monotonic()+4)
                coupled.append(result_pair)
                if result_pair['ok']:
                    pairs.update((name,peer))
    result['low_speed_pairs']=coupled
    for name,destinations in [('LOGIC_GND',[(34.3,40.8),(37.0,42.2)])]:
        for xy in destinations:
            if via_ok(eng,b.FindNet(name).GetNetCode(),c.classes[name],*xy):
                new_via(b,eng,name,c.classes[name],*xy,added)
    result['bank2_bridge']=bank2_bridge(c,b,eng,added)
    print('bank 2 via bridge',len(result['bank2_bridge']['placed']),'of',result['bank2_bridge']['required'],flush=True)
    # Preserve the reference under the four high-speed lanes while placing unrelated vias.
    pair_segments=[LineString([(mm(t.GetStart().x),mm(t.GetStart().y)),(mm(t.GetEnd().x), mm(t.GetEnd().y))])
                   for t in added if t.Type()==pcb.PCB_TRACE_T and t.GetNetname() in pairs and t.GetLayer()==pcb.F_Cu]
    if pair_segments:
        pair_shield=unary_union(pair_segments).buffer(.38)
        for geom in getattr(pair_shield,'geoms',[pair_shield]):
            eng.poly(geom,-1,IN1,0,kind=3)
    result['load_via_fields']=load_fields(c,b,eng,added,byn)
    print('loaded via groups',result['load_via_fields'],flush=True)
    result['per_footprint']=fanout(b,c,eng,added,pairs)
    eng.close()
    merge_zones(b,c)
    dump(OUT/'fanout-plan.json',result)
    print('planned escapes',sum(slot[2]=='escape' for a in result['per_footprint'].values() for slot in a),flush=True)
    return result


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--seed',action='store_true',help='prepare copper and capture the full native ratsnest')
    args.add_argument('--keep-tracks',action='store_true',help='run the full router once with the planned escapes kept')
    args.add_argument('--seconds',type=int,default=1200)
    opts=args.parse_args()
    if opts.seed==opts.keep_tracks:
        args.error('select --seed or --keep-tracks')
    c=Contract(E/'logic')
    b=c.board()
    if not json.loads((OUT/'placement.json').read_text())['ok']:
        raise ValueError('Placement has errors')
    if opts.seed:
        if list(b.GetTracks()):
            raise ValueError('Fan-out requires the placed board before copper')
        seed(c,b)
        d=saved_drc(b,OUT/'seed-drc.json')
        print('native unrouted items after preparation',len(d['unconnected_items']),flush=True)
        return
    c.config['keep_tracks']=True
    routed=OUT/'single-route.json'
    marker=OUT/'single-route.started'
    if routed.exists() or marker.exists():
        raise ValueError('A full routing pass has already been started for this layout')
    marker.write_text('Full board routing with keep_tracks enabled\n')
    initial=json.loads((OUT/'seed-drc.json').read_text())
    eng=R.Engine(c,b)
    for layer,poly in TRACK_KEEPOUT:
        eng.poly(Polygon(poly),-1,layer,0,kind=4)
    t0=time.monotonic()
    added=[]
    failed=R.route_open(c,b,eng,initial,t0+opts.seconds,added)
    eng.close()
    R.fill(b)
    pcb.SaveBoard(str(OUT/'logic.kicad_pcb'),b)
    dump(routed,dict(keep_tracks=True,missing_endpoints_before_router=len(initial['unconnected_items']),
                     failures=failed,seconds=round(time.monotonic()-t0,1),new_copper=len(added)))
    print(f'{len(added)} copper objects added, {len(failed)} connections unresolved by the router',flush=True)


if __name__=='__main__':
    main()
