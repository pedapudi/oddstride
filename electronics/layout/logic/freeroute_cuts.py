#!/usr/bin/env python3
"""Prepare and import the single protected Freerouting session."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import re

from route_cuts import E, OUT, RESULT, HIGH_SPEED, Contract, pcb, position, segment, save, drc, shield_for, R, LAYERS
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

WORK = E/'tools/.work/logic-cuts'
BOARD = OUT/'logic.kicad_pcb'
DSN = WORK/'protected.dsn'
SES = WORK/'protected.ses'
BASE = RESULT/'before-fallback.kicad_pcb'
PROTECTED = RESULT/'fallback-locked.json'


def signature(t):
    n = t.GetNetname()
    if t.Type() == pcb.PCB_VIA_T:
        return (n,'via',list(position(t)),t.GetWidth(pcb.F_Cu),t.GetDrillValue())
    a,d = sorted(segment(t))
    return (n,'wire',list(a),list(d),int(t.GetLayer()),t.GetWidth())


def key(t):
    return json.dumps(signature(t),separators=(',',':'))


def protect(c,b):
    for t in b.GetTracks():
        name=t.GetNetname()
        if name in HIGH_SPEED or c.classes.get(name,{}).get('method') in ('plane','pour'):
            t.SetLocked(True)
    for f in b.GetFootprints():
        f.SetLocked(True)
        if f.GetReference() in ('XF_ORIN_1','XF_ORIN_2'):
            for p in f.Pads():
                p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    # The power copper and the physical isolation gap stay defined by the KiCad board.
    # The DSN separately tells Freerouting to leave ground layers uncut by signal traces.
    return [key(t) for t in b.GetTracks() if t.IsLocked()]


def specctra_rules(c, data):
    pattern = re.compile(r'(?ms)^    \(class kicad_default (.*?)^    \)\n')
    match = pattern.search(data)
    if not match:
        raise ValueError('Unexpected class syntax in KiCad DSN')
    body = match[1].split('      (circuit',1)[0]
    names = re.findall(r'"[^"]*"|[^\s]+',body)
    by_rule = defaultdict(list)
    def rules(n):
        cls = c.classes.get(n.strip('"'))
        if cls is None:
            return (200, 200)
        # The board's committed global clearance is 0.16 mm and net classes
        # can require more. Keep an additional 10 um above the minimum in DSN.
        return (int(round(cls['width']*1000)), max(170,int(round(cls['clearance']*1000))+10))
    for n in names:
        by_rule[rules(n)].append(n)
    classes = []
    for (w, gap), nets in sorted(by_rule.items()):
        classes.append(f'    (class w{w}c{gap} '+ ' '.join(nets)
                       + f' (circuit (use_via "Via[0-5]_600:300_um")) (rule (width {w}) (clearance {gap})))')
    data = data[:match.start()]+'\n'.join(classes)+'\n'+data[match.end():]
    for li in ('In1.Cu','In4.Cu'):
        data = data.replace(f'(layer {li}\n      (type signal)',f'(layer {li}\n      (type power)',1)
    # Sanitize the design path embedded in the DSN header.
    return re.sub(r'^\(pcb "[^"]+"','(pcb "protected.dsn"',data,count=1)


def export(c, *, isolated=True):
    b = c.board()
    locked = protect(c,b)
    save(b,BASE)
    if not pcb.ExportSpecctraDSN(b,str(DSN)):
        raise RuntimeError('KiCad refused the protected DSN export')
    data = specctra_rules(c,DSN.read_text())
    guard = shield_for(b)
    polys = list(getattr(guard,'geoms',[guard]))
    restrict = []
    for area in polys:
        if area.is_empty:
            continue
        pts = ' '.join(f'{x*1000:.3f} {-y*1000:.3f}' for x,y in area.simplify(.015).exterior.coords)
        restrict.append(f'    (via_keepout "" (polygon In1.Cu 0 {pts}))')
    data = data.replace('    (boundary', '\n'.join(restrict)+'\n    (boundary',1)
    count = data.count('(type fix)') + data.count('(type protect)')
    if count < len(locked)*.82:
        raise ValueError(f'DSN exported only {count} fixed objects for {len(locked)} locked segments and vias')
    minimum_keepouts = 12 if isolated else sum(
        z.GetIsRuleArea() and z.GetZoneName().endswith('copper keepout') for z in b.Zones())
    if data.count('(keepout') < minimum_keepouts:
        raise ValueError('The board keepouts did not reach the routing session')
    DSN.write_text(data)
    PROTECTED.write_text(json.dumps(dict(track_keys=locked,dsn_fixed=count),indent=2)+'\n')
    print(len(locked),'locked tracks/vias;',count,'fixed DSN paths/vias')


def import_session(c):
    baseline = pcb.LoadBoard(str(BASE))
    candidate = pcb.LoadBoard(str(BASE))
    if not pcb.ImportSpecctraSES(candidate,str(SES)):
        raise RuntimeError('KiCad refused to import the Freerouting session')
    locked = Counter(json.loads(PROTECTED.read_text())['track_keys'])
    protected_names = set(HIGH_SPEED)
    before = Counter(key(t) for t in baseline.GetTracks())
    cap = shield_for(baseline)
    barriers = [z for z in baseline.Zones() if z.GetIsRuleArea()
                and (z.GetZoneName().startswith('Isolation ') or z.GetZoneName().endswith('copper keepout'))]
    via_barrier = unary_union([R.shape(z.Outline()) for z in barriers if z.GetDoNotAllowVias()])
    track_barrier = {li:unary_union([R.shape(z.Outline()) for z in barriers
                                     if z.IsOnLayer(li) and z.GetDoNotAllowTracks()]) for li in LAYERS}
    rejected = Counter()
    for item in list(candidate.GetTracks()):
        name = item.GetNetname()
        cls = c.classes.get(name)
        if not cls:
            candidate.RemoveNative(item)
            continue
        if before[key(item)]:
            continue
        is_via = item.Type() == pcb.PCB_VIA_T
        points = position(item) if is_via else segment(item)
        shape = Point(*points).buffer(.49) if is_via else LineString(points).buffer(item.GetWidth()/2e6)
        # Preserve the original high-speed nets and the In1 reference beneath them.
        in_barrier = shape.intersects(via_barrier if is_via else track_barrier[item.GetLayer()])
        if in_barrier:
            candidate.RemoveNative(item)
            rejected['isolation or mounting clearance'] += 1
        elif name in protected_names or (is_via and name != 'LOGIC_GND' and shape.intersects(cap)):
            candidate.RemoveNative(item)
            rejected['locked USB pair or return plane'] += 1
        elif not is_via and item.GetLayer() in (pcb.In1_Cu,pcb.In4_Cu) and name not in ('LOGIC_GND','CAN_ISO_GND'):
            candidate.RemoveNative(item)
            rejected['reserved ground layer'] += 1
    after = Counter(key(t) for t in candidate.GetTracks())
    # KiCad can reassemble collinear fixed segments when reading SES. Reinstate every
    # original fixed primitive exactly, including via dimensions, before the DRC.
    for item in baseline.GetTracks():
        sig = key(item)
        if locked[sig] <= after[sig]:
            continue
        same = candidate.FindNet(item.GetNetname())
        if item.Type() == pcb.PCB_VIA_T:
            copy = pcb.PCB_VIA(candidate)
            copy.SetPosition(item.GetPosition())
            copy.SetWidth(item.GetWidth(pcb.F_Cu))
            copy.SetDrill(item.GetDrillValue())
            copy.SetLayerPair(item.TopLayer(),item.BottomLayer())
        else:
            copy = pcb.PCB_TRACK(candidate)
            copy.SetStart(item.GetStart())
            copy.SetEnd(item.GetEnd())
            copy.SetWidth(item.GetWidth())
            copy.SetLayer(item.GetLayer())
        copy.SetNet(same)
        copy.SetLocked(True)
        candidate.Add(copy)
        after[sig] += 1
    if locked-after:
        raise RuntimeError(f'{sum((locked-after).values())} protected copper objects missing')
    # Import can clear the display lock bit even on fixed paths.
    for item in candidate.GetTracks():
        if key(item) in locked:
            item.SetLocked(True)
    target = OUT/'logic.kicad_pcb'
    save(candidate,target)
    result = drc(RESULT/'fallback-drc.json')
    (RESULT/'fallback-import.json').write_text(json.dumps(dict(
        locked=sum(locked.values()), rejected=dict(rejected), opens=len(result['unconnected_items'])),indent=2)+'\n')
    print('Imported',len(candidate.GetTracks()),'tracks and vias;',
          sum(locked.values()),'protected objects retained;',len(result['unconnected_items']),'opens')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=('export','import'))
    a=ap.parse_args()
    c=Contract(E/'logic')
    if a.stage=='export':
        export(c)
    else:
        import_session(c)


if __name__=='__main__':
    main()
