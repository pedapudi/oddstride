#!/usr/bin/env python3
"""Build the usbpd board: the pdn2 USB-C PD section with its copper, plus a 12 V input and an ESP32-C3; rerunnable.

1. contract.py writes usbpd/*.csv from the pdn2 start state (layout/pdn2/ref-before-ext).
2. gen.py writes the project, schematic and an unplaced board.
3. This script replaces every moved footprint that sat in the pdn2 PD region (x >= 91.5, y <= 46.6) with a
   duplicate of the pdn2 footprint moved by DX, so pad edits survive, and copies the tracks, vias, pours,
   keepouts, rear mask windows and silk of that region by the same DX. Copper is copied only on nets that
   exist here and only when both ends lie in the region; nets re-homed by contract.NETMAP are not copied.
4. New parts and the moved parts outside the region are placed from POS and the shelf rectangle SAFE_RECT.
5. route.py (keep_tracks) joins the rest; copper left dangling by the clip is pruned; DRC with parity.

usage (from electronics/): tools/.venv/bin/python layout/usbpd/build.py
"""
import csv, json, math, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'layout/pdn2')]
import contract
from common import Contract, pcb, dump, write_csv, electrical_pad
import place
from copper_prune import prune

REF = E / 'layout/pdn2/ref-before-ext/pdn2.kicad_pcb'
OUT = E / 'tools/out/usbpd'
DX = -31.5        # PD section keeps its pdn2 copper; its right edge stays the pdn2 USB-C edge (146 + DX = 114.5 mm)
REGION = (91.5, -1.0, 147.0, 46.6)          # pdn2 coordinates
mm, nm = pcb.ToMM, pcb.FromMM
NOT_COPIED = {'CUT_REF', 'PROT_5V', 'USBC_EN'}

# ref: (x, y, rotation, side). Rotations put each plug's mating face at the left edge and the antenna at the top edge.
POS = {
    'J_PROG': (4.2, 8.5, 270, 'top'), 'U_PROG_ESD': (12.3, 4.6, 0, 'top'),
    'R_PROG_CC1': (11.4, 8.4, 0, 'top'), 'R_PROG_CC2': (11.4, 10.4, 0, 'top'),
    'U_MCU': (26.0, 11.2, 0, 'top'),
    # Strap and pull-up row 8 mm below the module's bottom pads: the pad row escapes straight down into a free channel.
    'C_MCU': (18.0, 9.0, 90, 'top'), 'R_MCU_IO2': (18.0, 24.5, 0, 'top'), 'R_MCU_EN': (21.5, 24.5, 0, 'top'),
    'C_MCU_EN': (25.0, 24.5, 0, 'top'), 'R_I2C_SDA': (28.5, 24.5, 0, 'top'), 'R_I2C_SCL': (32.0, 24.5, 0, 'top'),
    'R_MCU_IO8': (35.5, 24.5, 0, 'top'), 'R_MCU_IO9': (39.0, 24.5, 0, 'top'),
    'D_PWR': (44.0, 2.2, 0, 'top'), 'C_3V3_IN': (47.4, 5.0, 90, 'top'), 'U_3V3': (40.2, 7.0, 0, 'top'),
    'C_3V3_HF': (43.6, 7.0, 90, 'top'), 'C_3V3_CB': (40.2, 4.0, 0, 'top'), 'L_3V3': (40.8, 12.6, 0, 'top'),
    'C_3V3_OUT': (46.2, 11.0, 0, 'top'), 'R_3V3_FBT': (46.2, 13.4, 0, 'top'), 'R_3V3_FBB': (46.2, 15.4, 0, 'top'),
    'J_IN': (13.55, 38.0, 90, 'top'), 'Q_IN_RP': (21.6, 30.2, 180, 'top'), 'R_IN_G': (21.6, 34.4, 0, 'top'),
    'C_IN_BULK': (22.0, 42.4, 180, 'top'),    # + pad under the PMOS sources, clear of the +12V_IN pour
    'H_MOUNT_1': (114.0 + DX, 4.0, 0, 'top'), 'H_MOUNT_2': (4.6, 21.0, 0, 'top'),   # H_MOUNT_1: the pdn2 H_MOUNT_5 position
}
SAFE = ['U_USB_TEMP', 'C_USB_TEMP', 'D_USB_TEMP', 'R_USB_TEMP_REF_T', 'R_USB_TEMP_REF_B', 'R_USB_TEMP_T_1', 'R_USB_TEMP_H_1',
        'R_USB_TEMP_PU_1', 'R_USB_TEMP_T_2', 'R_USB_TEMP_H_2', 'R_USB_TEMP_PU_2', 'C_USB_HB', 'D_USB_P1', 'D_USB_P2',
        'C_USB_ALIVE', 'R_USB_ALIVE', 'Q_USB_CC1', 'Q_USB_CC2', 'R_USB_CCOFF', 'R_USB_CCG', 'R_PD2_EN']
SAFE_RECT = (40.0, 27.5, 59.0, 51.5)        # new-part region ends where the PD section starts (91.5 + DX = 60)
FIDUCIALS = ((99.0 + DX, 5.0), (2.0, 50.7), (110.5, 49.5))   # [0] is the copied pdn2 fiducial


def inside(x, y, r=REGION):
    return r[0] <= x <= r[2] and r[1] <= y <= r[3]


def shift(item):
    item.Move(pcb.VECTOR2I(nm(DX), 0))


def courtyard_box(fp):
    bb = fp.GetCourtyard(pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd).BBox()
    if bb.GetWidth() <= 0: bb = fp.GetBoundingBox(False)
    return mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())


def shelf(b, refs, rect, gap=.45):
    """Fill rect row by row in the given order; returns {ref: (x, y)}."""
    x, y, row, out = rect[0], rect[1], 0., {}
    for ref in refs:
        f = b.FindFootprintByReference(ref); f.SetOrientationDegrees(0); f.SetPosition(pcb.VECTOR2I(0, 0))
        x0, y0, x1, y1 = courtyard_box(f); w, h = x1 - x0, y1 - y0
        if x + w > rect[2]: x, y, row = rect[0], y + row + gap, 0.
        if y + h > rect[3]: raise ValueError(f'shelf rectangle full at {ref}')
        out[ref] = (round(x - x0, 3), round(y - y0, 3)); x += w + gap; row = max(row, h)
    return out


def set_nets(c, b, meta, root, fp):
    ref = fp.GetReference(); m = meta[ref]
    fp.SetPath(pcb.KIID_PATH('/' + root + '/' + m['sheet'] + '/' + m['uuid']))
    counts, seen = {}, {}
    for p in fp.Pads(): counts[p.GetNumber()] = counts.get(p.GetNumber(), 0) + 1
    for p in fp.Pads():
        if not electrical_pad(p): continue
        row = c.pins[ref, p.GetNumber()]; net = row['net']
        if not net:
            k = p.GetNumber(); seen[k] = seen.get(k, 0) + 1
            net = c.nc_names[(ref, k)] + (f'_{seen[k]}' if counts[k] > 1 else '')
        if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net))
        p.SetNet(b.FindNet(net)); p.SetPinFunction(row['pin_name'])


def zone_rect(b, net, layer, r, prio, name):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(name)
    z.SetLocalClearance(nm(.2)); z.SetMinThickness(nm(.2)); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])): o.Append(nm(x), nm(y))
    b.Add(z)


def pad_box(b, ref, pads, grow):
    ps = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() in pads]
    xs = [mm(p.GetBoundingBox().GetLeft()) for p in ps] + [mm(p.GetBoundingBox().GetRight()) for p in ps]
    ys = [mm(p.GetBoundingBox().GetTop()) for p in ps] + [mm(p.GetBoundingBox().GetBottom()) for p in ps]
    return min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow


def hull(*boxes):
    return min(r[0] for r in boxes), min(r[1] for r in boxes), max(r[2] for r in boxes), max(r[3] for r in boxes)


def finisher_report(b, rep, path):
    """Hand route.py's finisher pairs it can search: a zone more than 7 mm from its pad becomes the nearest
    same-net pad or via inside that zone's fill, and a GND pour island with no via (zone-zone pair) is joined
    from one of its pads to the In1 ground plane."""
    pads = {p.m_Uuid.AsString(): p for f in b.GetFootprints() for p in f.Pads()}
    items = dict(pads); items.update({t.m_Uuid.AsString(): t for t in b.GetTracks()}); items.update({z.m_Uuid.AsString(): z for z in b.Zones()})
    cu = [pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu]
    def fill_dist(z, pos):
        d = [z.GetFilledPolysList(l).SquaredDistance(pos) for l in cu if z.IsOnLayer(l) and z.GetFilledPolysList(l).OutlineCount()]
        return math.sqrt(min(d)) / 1e6 if d else 1e9
    def in_fill(z, pos):
        return any(z.IsOnLayer(l) and z.HitTestFilledArea(l, pos) for l in cu)
    out, islands = [], set()
    for u in rep['unconnected_items']:
        o = [items.get(i['uuid']) for i in u['items']]
        if None in o: continue
        zs = [x for x in o if isinstance(x, pcb.ZONE)]
        if len(zs) == 2:
            islands.add(zs[0].GetNetname()); continue
        if len(zs) == 1:
            z = zs[0]; a = o[0] if o[1] is z else o[1]; pos = a.GetPosition()
            if fill_dist(z, pos) > 7:
                cand = [x for x in list(pads.values()) + [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
                        if x.GetNetname() == z.GetNetname() and x is not a and in_fill(z, x.GetPosition())]
                if cand:
                    best = min(cand, key=lambda x: (x.GetPosition() - pos).EuclideanNorm())
                    u = dict(u, items=[{'uuid': a.m_Uuid.AsString()}, {'uuid': best.m_Uuid.AsString()}])
        out.append(u)
    plane = next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == 'GND' and z.IsOnLayer(pcb.In1_Cu))
    vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'GND']
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() not in islands or z.GetNetname() != 'GND': continue
        for l in (pcb.F_Cu, pcb.B_Cu):
            if not z.IsOnLayer(l): continue
            fp = z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()):
                inside_ = lambda q: fp.Outline(i).PointInside(q.GetPosition())
                if any(inside_(v) for v in vias): continue
                own = [p for p in pads.values() if p.GetNetname() == 'GND' and p.IsOnLayer(l) and inside_(p)]
                if any(p.GetAttribute() == pcb.PAD_ATTRIB_PTH for p in own) or not own: continue
                out.append({'items': [{'uuid': own[0].m_Uuid.AsString()}, {'uuid': plane.m_Uuid.AsString()}]})
    path.write_text(json.dumps(dict(rep, unconnected_items=out), indent=1))
    return len(out)


def drc(path, tag):
    rep = OUT / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all', '-o', str(rep), str(path)],
                   check=True, capture_output=True)
    return json.loads(rep.read_text())


def main():
    contract.main()
    py = sys.executable
    subprocess.run([py, str(E / 'tools/gen.py'), str(E / 'usbpd')], check=True)
    c = Contract(E / 'usbpd'); b = c.board()
    from gen import schematic
    work = OUT / 'sch-meta'; work.mkdir(exist_ok=True); out0 = c.out; c.out = work
    root, meta = schematic(c); c.out = out0             # same deterministic ids as gen.py wrote
    ref = pcb.LoadBoard(str(REF))
    nets = set(c.nets); moved = set(contract.moved())
    region_refs = []
    for f in ref.GetFootprints():
        r = f.GetReference()
        if r in moved and inside(*courtyard_box(f)[:2]):
            region_refs.append(r)
            old = b.FindFootprintByReference(r); b.RemoveNative(old)
            g = pcb.FOOTPRINT(f); b.Add(g); shift(g); set_nets(c, b, meta, root, g)
    # Copper and graphics of the region.
    for t in ref.GetTracks():
        n = contract.NETMAP.get(t.GetNetname(), t.GetNetname())
        if t.GetNetname() in NOT_COPIED or n not in nets: continue
        if not all(inside(mm(q.x), mm(q.y)) for q in (t.GetStart(), t.GetEnd())): continue
        d = t.Duplicate().Cast(); b.Add(d); shift(d); d.SetNet(b.FindNet(n))
        if n == 'GND' and d.Type() != pcb.PCB_VIA_T and d.GetWidth() < nm(.2): d.SetWidth(nm(.2))   # GNDMAIN minimum here
    for z in ref.Zones():
        bb = z.GetBoundingBox(); box_ = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        if not (inside(box_[0], box_[1]) and inside(box_[2], box_[3])): continue
        name = z.GetZoneName()
        if z.GetIsRuleArea():
            if name.startswith('H_MOUNT_6') or name == 'H_MOUNT_5 copper keepout': continue   # layout.json has the H_MOUNT_1 keepout
            d = z.Duplicate().Cast(); b.Add(d); shift(d)
            if name.startswith('H_MOUNT_5'): d.SetZoneName(name.replace('H_MOUNT_5', 'H_MOUNT_1'))
            continue
        if z.GetNetname() not in nets or z.GetNetname() == 'GND': continue
        d = z.Duplicate().Cast(); b.Add(d); shift(d); d.SetNet(b.FindNet(z.GetNetname()))
    for d in ref.GetDrawings():
        bb = d.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
        if d.GetLayer() == pcb.Edge_Cuts or not (inside(x0, y0) and inside(x1, y1)): continue
        if d.GetLayer() in (pcb.F_Cu, pcb.F_Mask) and not (97 < x0 < 101): continue
        g = d.Duplicate().Cast(); b.Add(g); shift(g)
    # Two more fiducials, as copies of the pdn2 one now at FIDUCIALS[0].
    fid = [d for d in b.GetDrawings() if d.GetLayer() in (pcb.F_Cu, pcb.F_Mask)]
    fidz = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith('Fiducial')]
    for i, (x, y) in enumerate(FIDUCIALS[1:], 3):
        for item in fid + fidz:
            g = item.Duplicate().Cast(); b.Add(g); g.Move(pcb.VECTOR2I(nm(x - FIDUCIALS[0][0]), nm(y - FIDUCIALS[0][1])))
            if isinstance(g, pcb.ZONE): g.SetZoneName(f'Fiducial {i} clearance')
    # Mounting and antenna keepouts exclude copper, not the hole pads (as in pdn2).
    for z in b.Zones():
        if z.GetIsRuleArea() and 'keepout' in z.GetZoneName():
            z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    # Placement of the remaining parts.
    pos = dict(POS)
    for r, (x, y) in shelf(b, SAFE, SAFE_RECT).items(): pos[r] = (x, y, 0, 'top')
    for r, (x, y, rot, side) in pos.items():
        f = b.FindFootprintByReference(r)
        f.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); f.SetOrientationDegrees(rot)
    rows = []
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        rows.append([f.GetReference(), round(mm(f.GetPosition().x), 4), round(mm(f.GetPosition().y), 4),
                     f.GetOrientationDegrees(), 'bottom' if f.IsFlipped() else 'top'])
    write_csv(OUT / 'positions.csv', ['ref', 'x', 'y', 'rotation', 'side'], rows)
    shutil.copy2(OUT / 'positions.csv', HERE / 'positions.csv')
    # Power pours of the input path: plug + to the PMOS drains, PMOS sources to the bulk, and an In3.Cu run to the PD stages.
    jin = pad_box(b, 'J_IN', {'1'}, .3); qd = pad_box(b, 'Q_IN_RP', {'5', '6', '7', '8'}, .3)
    qs = pad_box(b, 'Q_IN_RP', {'1', '2', '3'}, .3); cb = pad_box(b, 'C_IN_BULK', {'1'}, .3)
    zone_rect(b, '+12V_IN', pcb.F_Cu, hull(jin, qd), 45, '+12V_IN F.Cu')
    zone_rect(b, '+12V_IN', pcb.B_Cu, hull(jin, qd), 45, '+12V_IN B.Cu')
    zone_rect(b, '+12V_USBC', pcb.F_Cu, hull(qs, cb), 45, '+12V_USBC input F.Cu')
    zone_rect(b, '+12V_USBC', pcb.In3_Cu, (cb[0], cb[1], 122.9 + DX, 51.4), 39, '+12V_USBC input In3.Cu')
    # ESD ground: pad 2 sits between the D+ and D- pads, with the PROG plug pins to its left, so its via is part of
    # the placement: 1.56 mm out from the pad centre on the plug side, clear of the plug GND pins (>= 0.3 mm) and the
    # shell, joined by a straight stub. The router then cannot wrap PROG_VBUS around this pad.
    gp = next(p for p in b.FindFootprintByReference('U_PROG_ESD').Pads() if p.GetNumber() == '2')
    vx, vy = mm(gp.GetPosition().x) - 1.56, mm(gp.GetPosition().y)
    v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(vx), nm(vy))); v.SetDrill(nm(.4)); v.SetWidth(nm(.8))
    v.SetNet(b.FindNet('GND')); b.Add(v)
    t = pcb.PCB_TRACK(b); t.SetStart(gp.GetPosition()); t.SetEnd(pcb.VECTOR2I(nm(vx), nm(vy))); t.SetWidth(nm(.25))
    t.SetLayer(pcb.F_Cu); t.SetNet(b.FindNet('GND')); b.Add(t)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(c.pcb), b)
    result = place.evaluate(c, b); result.update(manual_positions=len(rows), region_footprints=len(region_refs))
    dump(OUT / 'placement.json', result)
    print('placement', 'ok' if result['ok'] else result['errors'][:12])
    if not result['ok'] or '--place-only' in sys.argv: return 0 if result['ok'] else 1
    # The copied region is already routed: join only what DRC reports open (route.py finisher), so the
    # router never re-fans the PD stages. The rear thermal windows (B.Mask) are route-only keepouts, so no
    # new via or B.Cu track lands in an exposed aperture; they are removed again before the final DRC.
    rep = drc(c.pcb, 'preroute')
    b = pcb.LoadBoard(str(c.pcb))
    for i, d in enumerate([d for d in b.GetDrawings() if d.GetLayer() == pcb.B_Mask]):
        bb = d.GetBoundingBox(); g = .35
        z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(f'route-only mask window {i}')
        ls = pcb.LSET(); ls.AddLayer(pcb.B_Cu); z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        poly = z.Outline(); poly.NewOutline()
        x0, y0, x1, y1 = mm(bb.GetLeft()) - g, mm(bb.GetTop()) - g, mm(bb.GetRight()) + g, mm(bb.GetBottom()) + g
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): poly.Append(nm(x), nm(y))
        b.Add(z)
    pcb.SaveBoard(str(c.pcb), b)
    for k in range(3):        # new tracks can split a pour, so a later pass joins what the previous one left
        b = pcb.LoadBoard(str(c.pcb)); pcb.ZONE_FILLER(b).Fill(b.Zones())
        n = finisher_report(b, rep, OUT / 'finisher-pairs.json'); print('finisher pass', k + 1, 'pairs', n)
        if not n: break
        subprocess.run([py, str(E / 'tools/route.py'), str(E / 'usbpd'), '--open-from', str(OUT / 'finisher-pairs.json'),
                        '--seconds', '900'])
        rep = drc(c.pcb, f'finisher{k + 1}')
    b = pcb.LoadBoard(str(c.pcb)); copied = {n for n in nets}
    for z in [z for z in b.Zones() if z.GetZoneName().startswith('route-only')]: b.RemoveNative(z)
    print('pruned', prune(b, copied))
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(c.pcb), b)
    rep = drc(c.pcb, 'final')
    print('DRC', sum(v['severity'] == 'error' for v in rep['violations']), 'errors,', len(rep['unconnected_items']), 'unconnected,',
          len(rep['schematic_parity']), 'parity,', sum(v['severity'] == 'warning' for v in rep['violations']), 'warnings')
    return 0


if __name__ == '__main__':
    sys.exit(main())
