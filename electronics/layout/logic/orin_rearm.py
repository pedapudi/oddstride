#!/usr/bin/env python3
"""Apply the Orin latch-off circuit to the existing logic-board copper."""
import argparse
import csv
import json
import shutil
import time

from shapely.geometry import Point, box

from common import vec
from gen import schematic
from patch_dec05 import lookup_net, pinmap, point_cells, remove_pad_conflicts
from route_cuts import E, OUT, Contract, pcb, R, F, IN2, IN3, B, LAYERS
from route_cuts import connect_line, dump, engine, position, segment, shield_for, save
from route_logic import new_via, search, via_ok
from power_check import polys

CHECKS = E/'layout/logic/orin-rearm-checks'
ARCHIVE = E/'layout/logic/ref/before-orin-rearm/project'
GENERATED = E/'tools/.work/logic-orin-rearm/generated'
CANDIDATE = CHECKS/'logic.kicad_pcb'
RENAMED = {'R_ORIN_REARM_PD':'R_REC_P6_PD', 'R_ORIN_FLT_PU':'R_REC_P7_PD'}
GND = 'LOGIC_GND'
SIGNAL = (1<<F)|(1<<IN2)|(1<<IN3)


def prepare(c):
    actual = c.out
    GENERATED.mkdir(parents=True, exist_ok=True)
    c.out = GENERATED
    root, paths = schematic(c)
    c.out = actual
    b = pcb.LoadBoard(str(ARCHIVE/'logic.kicad_pcb'))
    coords = {r['ref']:r for r in csv.DictReader((c.src/'positions.csv').open())}
    changed = []
    footprints = ('U_EFUSE_ORIN', 'U_RECOVERY', 'Q_ORIN_REARM', *RENAMED)
    for ref in footprints:
        fp = b.FindFootprintByReference(RENAMED.get(ref,ref))
        if fp is None:
            if ref != 'Q_ORIN_REARM':
                raise ValueError(f'missing footprint {ref}')
            fp = c.footprint(c.byref[ref])
            b.Add(fp)
        if ref in {*RENAMED, 'Q_ORIN_REARM'}:
            row = coords[ref]
            fp.SetOrientationDegrees(float(row['rotation']))
            fp.SetPosition(vec(float(row['x']),float(row['y'])))
        fp.SetReference(ref)
        fp.SetValue(c.byref[ref]['value'])
        meta = paths[ref]
        fp.SetPath(pcb.KIID_PATH(f"/{root}/{meta['sheet']}/{meta['uuid']}"))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            pin = c.pins[ref,pad.GetNumber()]
            if pin['net'] and (pin['net'] != pad.GetNetname() or ref in {*RENAMED, 'Q_ORIN_REARM'}):
                pad.SetNet(lookup_net(b,pin['net']))
                pad.SetPinType('passive')
                pad.SetPinFunction(pin['pin_name'])
                changed.append(pad)
    removed = remove_pad_conflicts(c,b,changed)
    if removed:
        raise ValueError(f'New placements intersect existing copper: {dict(removed)}')
    save(b,CANDIDATE)
    print(f'Schematic export verified for {len(c.parts)} parts, {len(c.pins)} pins and {len(c.nets)} nets')


def route(c):
    b = pcb.LoadBoard(str(CANDIDATE))
    pins = pinmap(b)
    # SCL crosses the inside of the two spare pad rows. Move just its
    # under-package branch inboard to clear both new signal vias.
    scl_branch = {
        frozenset(((59.95,100.35),(59.7,100.6))),
        frozenset(((59.7,100.6),(59.7,103.75))),
        frozenset(((59.7,103.75),(60.4,104.45))),
    }
    dvdt_branch = {
        frozenset(((25.5,14.5),(25.5,15.95))),
        frozenset(((25.5,15.95),(24.75,16.7))),
        frozenset(((24.75,16.9),(25.5,16.15))),
        frozenset(((24.75,16.7),(24.75,16.9))),
    }
    boot_branch = {
        frozenset(((61.1,96.7),(61.1,98.0))),
        frozenset(((61.1,98.0),(62.0,98.9))),
        frozenset(((62.0,98.9),(62.9,98.9))),
        frozenset(((62.9,98.9),(63.25,99.25))),
        frozenset(((63.25,99.25),(63.25,101.05))),
        frozenset(((63.25,101.05),(62.888,101.315))),
    }
    replaced = {'SUP_I2C_SCL': scl_branch, 'ORIN_DVDT': dvdt_branch,
                'SUP_REC_BOOT_EN_N': boot_branch}
    replaced[GND] = {
        frozenset(((59.95,93.1),(59.5,93.55))),
        frozenset(((60.65,93.5),(60.65,93.1))),
        frozenset(((63.35,93.15),(62.3,94.2))),
    }
    removed = {net:set() for net in replaced}
    for t in list(b.GetTracks()):
        net = t.GetNetname()
        if net in replaced and t.Type()==pcb.PCB_TRACE_T and t.GetLayer()==pcb.F_Cu:
            key=frozenset(tuple(round(v,3) for v in xy) for xy in segment(t))
            if key in replaced[net]:
                b.RemoveNative(t)
                removed[net].add(key)
    if removed!=replaced:
        raise ValueError('An archived recovery or DVDT branch has changed')
    en = engine(c,b,shield_for(b).buffer(.37))
    added = []
    # FLT is inside the original DVDT loop. Keep DVDT on top and move its
    # outer segment around one FLT via, outside the Orin power lands.
    dvdt=[(25.5,14.5),(26.25,15.25),(26.25,16.2),(25.8,16.65),(25.0,16.65),(24.75,16.9)]
    flt_via=(25.65,15.95)
    flt=b.FindNet('ORIN_FLT_N')
    flt_shape=c.classes['ORIN_FLT_N']
    if not connect_line(c,b,en,added,'ORIN_DVDT',F,dvdt):
        raise ValueError('The shifted Orin DVDT branch is blocked')
    if not via_ok(en,flt.GetNetCode(),flt_shape,*flt_via) or not connect_line(
            c,b,en,added,'ORIN_FLT_N',F,[position(pins['U_EFUSE_ORIN.4']),flt_via]):
        raise ValueError('The Orin FLT escape is blocked')
    new_via(b,en,'ORIN_FLT_N',flt_shape,*flt_via,added).SetLocked(True)
    gate_via=(13.8,11.85)
    gate=pins['Q_ORIN_REARM.1']
    gate_shape=c.classes['ORIN_REARM']
    if not via_ok(en,gate.GetNetCode(),gate_shape,*gate_via) or not connect_line(
            c,b,en,added,'ORIN_REARM',F,[position(gate),gate_via]):
        raise ValueError('The Orin re-arm gate escape is blocked')
    new_via(b,en,'ORIN_REARM',gate_shape,*gate_via,added).SetLocked(True)
    ground_area = next(polys(z.GetFilledPolysList(pcb.In1_Cu)) for z in b.Zones()
                       if z.GetNetname()==GND and z.IsOnLayer(pcb.In1_Cu))
    ground_net = b.FindNet(GND).GetNetCode()
    for src,site in (('Q_ORIN_REARM.2',(13.75,13.75)), ('R_ORIN_REARM_PD.2',(9.35,12.175))):
        if (not ground_area.covers(Point(*site).buffer(.29)) or
                not via_ok(en,ground_net,c.classes[GND],*site) or
                not connect_line(c,b,en,added,GND,F,[position(pins[src]),site])):
            raise ValueError(f'{src} has no direct return via')
        new_via(b,en,GND,c.classes[GND],*site,added).SetLocked(True)
    for z in b.Zones():
        n = z.GetNetname()
        if n in ('+12V_LOGIC','+12V_ORIN_IN','+12V_ORIN_OUT','BUCK5_B1_SW','BUCK5_B2_SW') and not z.GetIsRuleArea():
            layers = (F,IN2,IN3,B) if n=='+12V_ORIN_OUT' else (IN2,IN3,B)
            for li in layers:
                if z.IsOnLayer(LAYERS[li]):
                    en.poly(polys(z.GetFilledPolysList(LAYERS[li])),z.GetNetCode(),li,.16)
    def connect(src, dst, mask=SIGNAL, margin=6, corridor=(), start=None):
        p = pins[src]
        n = p.GetNetname()
        code = p.GetNetCode()
        seeds = start if start is not None else en.seeds(p,mask)
        targets = en.seeds(pins[dst],mask) if isinstance(dst,str) else dst
        shape = c.classes[n]
        waypoints = []
        for x, y in corridor:
            # The waypoint is a 2 mm cross section of the signal channel.
            # Leave either interior layer available through that section.
            nodes = set()
            for li in (IN2,IN3):
                for dx in (-1.0,-.5,0,.5,1.0):
                    xy=(x+dx,y)
                    if en.clear(code,li,shape['width'],shape['clearance']+.008,xy,xy):
                        nodes |= point_cells([xy],li)
            if not nodes:
                raise ValueError(f'{n} corridor occupied at {(x,y)}')
            waypoints.append(nodes)
        first = len(added)
        for index, end in enumerate([*waypoints, targets], 1):
            path, why = search(en,code,shape,seeds,end,mask,
                              deadline=time.monotonic()+18,paddings=(margin,))
            if not path:
                raise ValueError(f'{src} on {n} at corridor segment {index}: {why}')
            R.lay(b,en,n,shape,path,added)
            seeds={path[-1]}
        for item in added[first:]:
            item.SetLocked(True)
        return len(added)-first

    def existing(net, mask, limit_box=None):
        targets = set()
        for item in b.GetTracks():
            if item.GetNetname()!=net:
                continue
            if item.Type()==pcb.PCB_VIA_T:
                at=position(item)
                if not limit_box or limit_box.covers(Point(*at)):
                    for li in range(6):
                        if mask & (1<<li):
                            targets |= point_cells([at],li)
            else:
                li = LAYERS.index(item.GetLayer())
                if mask & (1<<li):
                    pts = [at for at in segment(item) if not limit_box or limit_box.covers(Point(*at))]
                    targets |= point_cells(pts,li)
        return targets

    scl=[(59.25,100.55),(58.42,101.38),(58.42,103.19),(59.68,104.45),(60.4,104.45)]
    if not connect_line(c,b,en,added,'SUP_I2C_SCL',F,scl):
        raise ValueError('The inboard SCL branch is blocked')
    for pin, bend, site in (
        ('11',(59.8,102.155),(59.45,102.34)),
        ('12',(59.8,101.505),(59.40,101.42)),
    ):
        pad = pins['U_RECOVERY.'+pin]
        n = pad.GetNetname()
        cls = c.classes[n]
        if not via_ok(en,pad.GetNetCode(),cls,*site) or not connect_line(c,b,en,added,n,F,[position(pad),bend,site]):
            raise ValueError(f'P{pin} under-package exit is blocked')
        new_via(b,en,n,cls,*site,added).SetLocked(True)

    report = {}
    report['Orin enable'] = connect('Q_ORIN_REARM.3',existing('ORIN_EN',SIGNAL,box(14,10,25,17)),margin=3)
    report['Re-arm gate pull-down'] = connect('Q_ORIN_REARM.1','R_ORIN_REARM_PD.1',margin=3)
    report['Remote re-arm'] = connect(
        'Q_ORIN_REARM.1',existing('ORIN_REARM',SIGNAL,box(58,100,61,103)),margin=5,
        corridor=((35.5,15.0),(38.0,43.0),(40.0,66.0),(50.0,82.0),(57.0,96.5)),
        start=point_cells([gate_via],IN2))
    report['Remote fault'] = connect(
        'U_EFUSE_ORIN.4',existing('ORIN_FLT_N',SIGNAL,box(58,100,61,103)),margin=5,
        corridor=((28.0,19.0),(35.0,19.0),(37.2,41.85),(39.2,65.15),(50.85,82.8),(57.8,95.6)),
        start=point_cells([flt_via],IN2))
    report['Fault pull-up signal'] = connect('R_ORIN_FLT_PU.1',existing('ORIN_FLT_N',SIGNAL,box(53,87,66,105)),margin=4)
    rail = 'XIAO_SUP_3V3_LOCAL'
    report['Fault pull-up supply'] = connect('R_ORIN_FLT_PU.2',existing(rail,SIGNAL,box(57,81,65,104)),margin=4)
    report['Expander bypass supply'] = connect('C_RECOVERY.1',existing(rail,SIGNAL,box(58.8,94,64,104)),margin=3)
    report['Expander supply'] = connect('U_RECOVERY.16','C_RECOVERY.1',margin=3)
    report['Boot pull-up'] = connect('R_REC_BOOT_PU.2','Q_REC_BOOT.1',mask=SIGNAL|(1<<B),margin=3)
    en.close()
    finish(c,b)
    dump(CHECKS/'routed.json',report)
    print(report)


def finish(c, board=None):
    b = board if board is not None else pcb.LoadBoard(str(CANDIDATE))
    # Replacing the P6/P7 straps leaves the two branches from P5 without
    # their original copper connection. Give the retained P5 strap its
    # own direct ground via and remove both stranded branches.
    branches = {
        frozenset(((62.3,94.2),(62.3,94.55))),
        frozenset(((60.65,93.5),(61.6,94.45))),
        frozenset(((61.6,94.45),(61.6,94.55))),
    }
    for track in list(b.GetTracks()):
        if track.Type()==pcb.PCB_TRACE_T and track.GetNetname()==GND and track.GetLayer()==pcb.F_Cu:
            key = frozenset(segment(track))
            if key in branches:
                b.RemoveNative(track)
                branches.remove(key)
    if branches:
        raise ValueError('A P5 bias ground branch has changed')
    site = (62.3,93.7)
    ground_area = next(polys(z.GetFilledPolysList(pcb.In1_Cu)) for z in b.Zones()
                       if z.GetNetname()==GND and z.IsOnLayer(pcb.In1_Cu))
    en = engine(c,b,shield_for(b).buffer(.37))
    added = []
    p = pinmap(b)['R_REC_P5_PD.2']
    if (not ground_area.covers(Point(*site).buffer(.29)) or
            not via_ok(en,p.GetNetCode(),c.classes[GND],*site) or
            not connect_line(c,b,en,added,GND,F,[position(p),site])):
        raise ValueError('The retained expander P5 bias has no direct return via')
    new_via(b,en,GND,c.classes[GND],*site,added).SetLocked(True)
    en.close()
    place_labels(c,b)
    save(b,CANDIDATE)


def place_labels(c,b):
    label = c.config['service']['labels']['J_UMBILICAL_LOGIC_XT60']
    for item in b.GetDrawings():
        if item.GetClass()=='PCB_TEXT' and item.GetText()==label['text']:
            item.SetPosition(vec(label['x'],label['y']))
    polarity = {'+': (15.05,11.48), '-': (2.35,11.7)}
    for item in b.FindFootprintByReference('J_UMBILICAL_LOGIC_XT60').GraphicalItems():
        if item.GetClass()=='PCB_TEXT' and item.GetText() in polarity:
            item.SetPosition(vec(*polarity[item.GetText()]))


def publish(c):
    for path in GENERATED.iterdir():
        if path.suffix=='.kicad_sch' or path.name in ('schematic.net','schematic-check.json','nc-map.json'):
            shutil.copy2(path,OUT/path.name)
    shutil.copy2(c.src/'positions.csv',OUT/'positions.csv')
    manifest=json.loads(c.manifest.read_text())
    manifest.update(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),pins=len(c.pins))
    dump(c.manifest,manifest)
    shutil.copy2(CANDIDATE,OUT/'logic.kicad_pcb')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=('prepare','route','finish','publish'))
    globals()[ap.parse_args().stage](Contract(E/'logic'))
