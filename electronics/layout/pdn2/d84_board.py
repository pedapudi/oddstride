"""Add the D84 protection circuit and thermal interface to the routed D81 board."""
from collections import defaultdict
import json
import math
from pathlib import Path
import shutil
import sys
import time

from shapely.affinity import translate
from shapely.geometry import LineString, Point, box
from shapely.ops import nearest_points, unary_union

from build_noiso import common, gen, pcb, refill, rectangle, vec, mm, nm, LAYERS, hashfile
from d84_circuit import OLD_SIGNAL_COPPER, OUTPUT, PCB_ARCHIVE, PLATE_WINDOWS, SRC, WORK, read
import route

STAGE = WORK / 'cad'
RULES = ('pdn2.kicad_pro', 'pdn2.kicad_dru')


def committed_rules():
    for name in RULES:
        assert (OUTPUT / name).read_bytes() == (OUTPUT / 'superseded' / name).read_bytes()
        shutil.copyfile(OUTPUT / name, STAGE / name)


def save(board):
    refill(board)
    pcb.SaveBoard(str(STAGE / 'pdn2.kicad_pcb'), board)
    committed_rules()


def drc():
    common.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-all',
                '--schematic-parity', '-o', STAGE / 'routing-drc.json', STAGE / 'pdn2.kicad_pcb'])
    info = json.loads((STAGE / 'routing-drc.json').read_text())
    print('DRC', sum(v['severity']=='error' for v in info['violations']),
          len(info['unconnected_items']), len(info['schematic_parity']), flush=True)
    return info


def use_contract(contract):
    STAGE.mkdir(exist_ok=True)
    committed_rules()
    shutil.copyfile(OUTPUT / 'fp-lib-table', STAGE / 'fp-lib-table')
    lib = STAGE / 'lib.pretty'
    if not lib.exists():
        lib.symlink_to(SRC / 'lib.pretty', target_is_directory=True)
    contract.out = STAGE
    contract.pcb = STAGE / 'pdn2.kicad_pcb'
    contract.manifest = STAGE / 'manifest.json'


def pad_copper(board, contract, root, metadata, new_positions=None):
    changed_lands = []
    places = {row['ref']: (float(row['x']), float(row['y']), float(row['rotation']))
              for row in read(OUTPUT / 'positions.csv')}
    places.update(new_positions or {})
    old = {fp.GetReference():fp for fp in board.GetFootprints()}
    for ref, footprint in old.items():
        if ref not in contract.byref:
            board.RemoveNative(footprint)
    for ref, part in contract.byref.items():
        fp = old.get(ref)
        if fp is None:
            fp = contract.footprint(part)
            x, y, degrees = places[ref]
            fp.SetPosition(vec(x, y))
            fp.SetOrientationDegrees(degrees)
            board.Add(fp)
        fp.SetValue(part['value'])
        fp.SetPath(pcb.KIID_PATH('/'+root+'/'+metadata[ref]['sheet']+'/'+metadata[ref]['uuid']))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        if part['populate']=='0':
            fp.SetAttributes(fp.GetAttributes() | pcb.FP_DNP)
        for pad in fp.Pads():
            pin = contract.pins[ref, pad.GetNumber()]
            pad.SetPinFunction(pin['pin_name'])
            if not common.electrical_pad(pad):
                continue
            net = pin['net'] or contract.nc_names[ref, pad.GetNumber()]
            prior = pad.GetNetname()
            if not pin['net'] and ref in old and prior not in contract.nets and prior != 'LOGIC_IMON':
                continue
            if prior in ('+12V_SUP', 'GND') and net != prior:
                changed_lands.append((prior, common.pad_shape(pad, pcb.F_Cu)))
            if not board.FindNet(net):
                board.Add(pcb.NETINFO_ITEM(board, net))
            pad.SetNet(board.FindNet(net))
            pad.SetPinType('passive' if pin['net'] else 'no_connect')
    return changed_lands


def remove_old_copper(board, changed_lands):
    for tr in list(board.GetTracks()):
        net = tr.GetNetname()
        if net in OLD_SIGNAL_COPPER:
            board.RemoveNative(tr)
        elif net == 'AUX_EN':
            coordinates = {round(mm(tr.GetStart().x),3),round(mm(tr.GetEnd().x),3)}
            if min(coordinates)>=41.75:
                tr.SetNet(board.FindNet('BUCK_EN'))
            elif coordinates == {28.55,41.75}:
                board.RemoveNative(tr)
        elif net in ('+12V_SUP','GND'):
            a, b = (mm(tr.GetStart().x), mm(tr.GetStart().y)), (mm(tr.GetEnd().x), mm(tr.GetEnd().y))
            geom = Point(a) if a==b else LineString([a, b])
            is_via = tr.Type()==pcb.PCB_VIA_T
            width = tr.GetWidth(pcb.F_Cu) if is_via else tr.GetWidth()
            if (is_via or tr.GetLayer()==pcb.F_Cu) and any(
                    g.distance(geom) < .2+mm(width)/2 for prior,g in changed_lands if prior==net):
                board.RemoveNative(tr)
    for item in board.GetDrawings():
        if isinstance(item, pcb.PCB_TEXT) and item.GetText().startswith(('FAN1 3A','FAN2 3A')):
            item.SetText(item.GetText().replace('3A','2A'))


def xy(item):
    return mm(item.GetPosition().x), mm(item.GetPosition().y)


def courtyard(fp):
    fp.BuildCourtyardCaches()
    return common.shape(fp.GetCourtyard(pcb.F_CrtYd))


def place_new(board, refs):
    """Find the nearest legal location in each circuit's local free area."""
    fixed = [fp for fp in board.GetFootprints() if fp.GetReference() not in refs]
    sides=(pcb.F_Cu,pcb.B_Cu)
    courtyards={side:[courtyard(fp) if side==pcb.F_Cu else common.shape(fp.GetCourtyard(pcb.B_CrtYd))
                      for fp in fixed if fp.GetLayer()==side] for side in sides}
    pad_geoms={side:[(p.GetNetname(),common.pad_shape(p,side))
                     for fp in fixed for p in fp.Pads() if p.IsOnLayer(side)] for side in sides}
    traces = []
    for tr in board.GetTracks():
        via = tr.Type() == pcb.PCB_VIA_T
        a = (mm(tr.GetStart().x), mm(tr.GetStart().y))
        b = (mm(tr.GetEnd().x), mm(tr.GetEnd().y))
        geom = Point(a) if via else LineString((a,b))
        radius = mm(tr.GetWidth(pcb.F_Cu) if via else tr.GetWidth())/2
        traces.append((tr.GetNetname(), geom.buffer(radius), None if via else tr.GetLayer()))
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        x,y = xy(fp)
        is_hole = ref.startswith('H_THERM')
        span = 13 if is_hole else (5 if ref in ('RT_BUCK', 'U_OUT_SENSE') else 10)
        region = box(max(3.4,x-span), max(3.4,y-span), min(138.6,x+span), min(72.6,y+span))
        side=fp.GetLayer()
        c=courtyard(fp) if side==pcb.F_Cu else common.shape(fp.GetCourtyard(pcb.B_CrtYd))
        left,top,right,bottom = c.bounds
        dx0,dy0,dx1,dy1 = x-left,y-top,right-x,bottom-y
        if is_hole:
            dx0,dy0,dx1,dy1 = (max(s, 2.4) for s in (dx0,dy0,dx1,dy1))
        excluded = []
        for wall in courtyards[side]:
            if not wall.is_empty and wall.intersects(region.buffer(6)):
                a,b,d,e = wall.bounds
                excluded.append(box(a-dx1-.12,b-dy1-.12,d+dx0+.12,e+dy0+.12))
        if is_hole:
            # Keep the finished drill clear through all six copper layers.
            drill_clearance = .34 + mm(list(fp.Pads())[0].GetDrillSize().x)/2
            excluded.extend(g.buffer(drill_clearance) for _,g,_ in traces if g.intersects(region.buffer(2)))
            excluded.extend(g.buffer(drill_clearance) for side_pads in pad_geoms.values() for _,g in side_pads if g.intersects(region.buffer(2)))
        else:
            front = [(net,g) for net,g,layer in traces if layer in (None,side)] + pad_geoms[side]
            for pad in fp.Pads():
                a,b,d,e = common.pad_shape(pad,side).bounds
                px,py = xy(pad)
                radius = max(((xx-px)**2+(yy-py)**2)**.5 for xx in (a,d) for yy in (b,e))
                for net,g in front:
                    if net == pad.GetNetname() or not g.intersects(region.buffer(4)):
                        continue
                    clearance = .64 if 'VBAT_AUX' in (net,pad.GetNetname()) else .24
                    excluded.append(translate(g.buffer(radius+clearance), x-px, y-py))
        legal = region.difference(unary_union(excluded))
        if legal.is_empty:
            raise RuntimeError(f'No placement for {ref} in its local circuit area')
        p = nearest_points(Point(x,y),legal)[1]
        fp.SetPosition(vec(round(p.x, 4), round(p.y, 4)))
        fp.BuildCourtyardCaches()
        courtyards[side].append(courtyard(fp) if side==pcb.F_Cu else common.shape(fp.GetCourtyard(pcb.B_CrtYd)))
        for pad in fp.Pads():
            if pad.IsOnLayer(side):
                pad_geoms[side].append((pad.GetNetname(),common.pad_shape(pad,side)))
        print(f'{ref} {xy(fp)}', flush=True)


def mask_windows(board):
    # Use a copper-backed mask opening for each net. Leave the solder mask
    # intact at the gap between electrically distinct copper lands.
    contact = unary_union([box(*rect) for rect in PLATE_WINDOWS])
    for zone in board.Zones():
        if zone.GetIsRuleArea() or not zone.IsOnLayer(pcb.B_Cu):
            continue
        face = common.shape(zone.GetFilledPolysList(pcb.B_Cu)).buffer(-.23)
        area = face.intersection(contact)
        if area.is_empty:
            continue
        xl,yl,xr,yr = area.bounds
        # Use half-millimetre strips so each mask aperture is wholly backed by
        # the corresponding net, including at holes and copper clearances.
        for y in range(int(2*yl)+1, int(2*yr)):
            run = None
            for x in range(int(2*xl)+1, int(2*xr)+1):
                if x < int(2*xr) and area.covers(box(x/2,y/2,(x+1)/2,(y+1)/2)):
                    if run is None:
                        run = x
                elif run is not None:
                    mask = pcb.PCB_SHAPE(board)
                    mask.SetShape(pcb.SHAPE_T_RECT)
                    mask.SetStart(vec(run/2,y/2))
                    mask.SetEnd(vec(x/2,(y+1)/2))
                    mask.SetLayer(pcb.B_Mask)
                    mask.SetFilled(True)
                    mask.SetWidth(0)
                    board.Add(mask)
                    run = None


def drill_keepouts(board):
    # Pours clear the largest non-plated drill plus the committed 0.30 mm
    # hole clearance. The polygon is circumscribed around the finished hole.
    layers = pcb.LSET()
    for layer in LAYERS:
        layers.AddLayer(layer)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute()!=pcb.PAD_ATTRIB_NPTH:
                continue
            drill = pad.GetDrillSize()
            r = (.31 + max(mm(drill.x),mm(drill.y))/2)/math.cos(math.pi/32)
            x,y = xy(pad)
            zone = pcb.ZONE(board)
            zone.SetIsRuleArea(True)
            zone.SetLayerSet(layers)
            zone.SetZoneName(f'{fp.GetReference()} drill copper clearance')
            zone.SetDoNotAllowCopperPour(True)
            zone.SetDoNotAllowTracks(False)
            zone.SetDoNotAllowVias(False)
            zone.SetDoNotAllowPads(False)
            zone.SetDoNotAllowFootprints(False)
            zone.Outline().NewOutline()
            for k in range(32):
                t = 2*math.pi*k/32
                zone.Outline().Append(nm(x+r*math.cos(t)), nm(y+r*math.sin(t)))
            board.Add(zone)


def start():
    contract = common.Contract(SRC)
    use_contract(contract)
    root, metadata = gen.schematic(contract)
    board = pcb.LoadBoard(str(PCB_ARCHIVE / 'pdn2.kicad_pcb'))
    for net in contract.nets:
        if not board.FindNet(net):
            board.Add(pcb.NETINFO_ITEM(board, net))
    changed_lands = pad_copper(board, contract, root, metadata)
    remove_old_copper(board, changed_lands)
    old_refs = {row['ref'] for row in read(SRC/'superseded/d81-before-d84/parts.csv')}
    new_refs = [ref for ref in contract.byref if ref not in old_refs]
    component_order = ('U_OUT_SENSE','U_OTP','RT_BUCK','D_USB_SHED','Q_OTP')
    priority = [ref for ref in new_refs if ref.startswith('H_THERM')] + list(component_order)
    place_new(board, priority + [ref for ref in new_refs if ref not in priority])
    saved_positions = read(OUTPUT / 'positions.csv')
    for row in saved_positions:
        if row['ref'] in new_refs:
            row['x'],row['y'] = xy(board.FindFootprintByReference(row['ref']))
    from d84_circuit import write
    write(OUTPUT/'positions.csv', saved_positions)
    drill_keepouts(board)
    save(board)
    drc()


def route_signals():
    contract = common.Contract(SRC)
    use_contract(contract)
    board = pcb.LoadBoard(str(contract.pcb))
    report = drc()
    # Honour the additional outer-layer clearance applied by the committed rules.
    contract.classes['VBAT_AUX']['clearance'] = .61
    contract.config['max_expansions'] = 6_000_000
    for net in ('PROT_5V','CUT_REF','THERM_SENSE','TOTAL_MONITOR','BUCK_EN'):
        contract.classes[net]['method'] = 'plane'  # permit escapes on all six copper layers
    eng = route.Engine(contract, board)
    try:
        misses = route.route_open(contract, board, eng, report, time.monotonic()+210, [])
    finally:
        eng.close()
    print('Route results', misses, flush=True)
    save(board)
    drc()


def finish_signals():
    contract = common.Contract(SRC)
    use_contract(contract)
    board = pcb.LoadBoard(str(contract.pcb))
    contract.classes['VBAT_AUX']['clearance'] = .61
    contract.config['max_expansions'] = 8_000_000
    # The old USB CC gate track crosses directly under the reference-supply
    # pad. Bend it around the via escape while preserving the rest of the route.
    old = next(tr for tr in board.GetTracks() if tr.GetNetname()=='USB_CCG' and tr.GetLayer()==pcb.B_Cu
               and {tuple(mm(v) for v in tr.GetStart()),tuple(mm(v) for v in tr.GetEnd())}
               == {(64.1,35.05),(85.35,35.05)})
    board.RemoveNative(old)
    class FilledPadEngine(route.Engine):
        def poly(self, geom, net, layer, clearance, pad=False, kind=0):
            super().poly(geom, net, layer, clearance, pad and net not in filled_nets, kind)

    filled_nets = {board.FindNet(name).GetNetCode() for name in ('PROT_5V','CUT_REF','TOTAL_MONITOR')}
    eng = FilledPadEngine(contract, board)
    cc_gate = contract.classes['USB_CCG']
    points = [(64.1,35.05),(72.9,35.05),(73.85,36.0),(75.15,36.0),(76.1,35.05),(85.35,35.05)]
    for a,b in zip(points,points[1:]):
        assert eng.clear(board.FindNet('USB_CCG').GetNetCode(),5,cc_gate['width'],cc_gate['clearance'],a,b)
        route.trace(board,eng,'USB_CCG',cc_gate,5,a,b,[])

    def pad_at(key):
        ref,number=key.split('.')
        return next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber()==number)

    def escape(key, layer, bias=(0.,0.)):
        pad=pad_at(key)
        name=pad.GetNetname()
        nc=contract.classes[name]
        code=pad.GetNetCode()
        a=xy(pad)
        anchor=(a[0]+bias[0],a[1]+bias[1])
        # Pick a nearby manufacturable through-via and a clear straight escape
        # from the land. Tight inputs may use the approved filled via-in-pad.
        grid=.1
        candidates=[(x*grid,y*grid) for x in range(round((a[0]-2.4)/grid),round((a[0]+2.4)/grid)+1)
                    for y in range(round((a[1]-2.4)/grid),round((a[1]+2.4)/grid)+1)]
        for p in sorted(candidates,key=lambda p:math.dist(p,anchor)):
            if not eng.clear(code,0,nc['width'],nc['clearance'],a,p):
                continue
            if not eng.lib.router_clear_via(eng.ptr,code,nc['via'],nc['clearance'],nc['drill'],*p):
                continue
            route.trace(board,eng,name,nc,0,a,p,[])
            v=pcb.PCB_VIA(board)
            v.SetPosition(vec(*p))
            v.SetLayerPair(pcb.F_Cu,pcb.B_Cu)
            v.SetWidth(nm(nc['via']))
            v.SetDrill(nm(nc['drill']))
            v.SetNet(board.FindNet(name))
            v.SetIsFree(True)
            board.Add(v)
            eng.add_track(v)
            print('Escape',key,p,flush=True)
            return tuple(round(c/route.GRID) for c in p)+(layer,)
        raise RuntimeError(f'No via escape from {key}')

    def bridge(name, a, b, layer):
        nc = contract.classes[name]
        code = board.FindNet(name).GetNetCode()
        aa,bb=tuple(v*route.GRID for v in a[:2]),tuple(v*route.GRID for v in b[:2])
        if eng.clear(code,layer,nc['width'],nc['clearance'],aa,bb):
            route.trace(board,eng,name,nc,layer,aa,bb,[])
            return
        path,why=eng.search(code,nc,{a},{b},1<<layer)
        if path is None:
            path,why=eng.search(code,nc,{a},{b},63)
        if path is None:
            raise RuntimeError(f'{name}: {why} between {aa} and {bb}')
        route.lay(board,eng,name,nc,path,[])

    try:
        plane=3
        center=escape('R_CUT_REF.1',plane)
        for key in ('U_OTP.8','U_USB_CUT.8','U_OUT_SENSE.3','R_PROT_FEED.2'):
            bridge('PROT_5V',center,escape(key,plane),plane)
        bridge('CUT_REF',escape('R_CUT_REF.2',2),escape('RT_BUCK.1',2),2)
        bridge('TOTAL_MONITOR',escape('R_IMON_S.1',4),escape('U_OUT_SENSE.6',4,(-1.1,0.)),4)
    finally:
        eng.close()
    save(board)
    drc()


def connect_thermal_vias():
    contract = common.Contract(SRC)
    use_contract(contract)
    board = pcb.LoadBoard(str(contract.pcb))
    contract.classes['VBAT_AUX']['clearance'] = .61
    # The high-side drain needs a bottom land on its quiet battery net.
    # Keep the switch-node land local to the low-side exposed drain.
    for name, bounds, clearance in (
        ('VBAT_AUX', (40.3,47.4,51.5,55.0), .61),
        ('BUCK_SW', (48.7,57.6,54.0,63.1), .23),
        ('BUCK_LS_SOURCE', (45.7,63.1,50.5,69.0), .23),
    ):
        if not any(z.GetZoneName() == f'{name} thermal land' for z in board.Zones()):
            rectangle(board,name,'B.Cu',bounds,44,clearance)
            list(board.Zones())[-1].SetZoneName(f'{name} thermal land')
    if not any(z.GetZoneName()=='High-side drain spreading copper' for z in board.Zones()):
        rectangle(board,'VBAT_AUX','F.Cu',(40.3,47.4,51.5,55.0),44,.61)
        list(board.Zones())[-1].SetZoneName('High-side drain spreading copper')
    if not any(z.GetZoneName()=='12 V north branch copper bridge' for z in board.Zones()):
        rectangle(board,'+12V_SUP','In2.Cu',(81.8,24.8,91.5,39.9),37,.21)
        list(board.Zones())[-1].SetZoneName('12 V north branch copper bridge')
    # The intersected inner supply pour had an unpopulated remnant held by
    # these stitches. Remove the dangling barrels before rebuilding the pour.
    orphan_field = {(x,y) for x in (81.8,83.0,84.2,85.4) for y in (45.4,46.45)}
    for via in list(board.GetTracks()):
        if via.Type()==pcb.PCB_VIA_T and via.GetNetname()=='+12V_SUP' and xy(via) in orphan_field:
            board.RemoveNative(via)
    for item in list(board.GetDrawings()):
        if isinstance(item,pcb.PCB_SHAPE) and item.GetLayer()==pcb.B_Mask and item.IsFilled():
            board.RemoveNative(item)
    refill(board)
    # Use through barrels only where the front and back copper already share the
    # same net. An 0.8 mm land and 0.4 mm drill on 1 mm pitch leave 0.2 mm between
    # annuli and 0.6 mm between drills, before the router checks nearby features.
    fields = {
        'VBAT_AUX': (40.2, 45, 53.6, 55.2), 'GND': (31.5, 53, 53.6, 69.5),
        'BUCK_SW': (44., 54., 65., 64.3), 'BUCK_RAW': (63.1, 43., 101.6, 62.0),
        'BUCK_LS_SOURCE': (44.3, 59., 54., 69.5), 'OVP_SENSE': (100., 51., 108.5, 60.5),
        '+12V_SUP': (103., 50.6, 111., 62.5),
    }
    zones = defaultdict(list)
    for z in board.Zones():
        for lay in LAYERS:
            if z.IsOnLayer(lay) and not z.GetIsRuleArea():
                g = common.shape(z.GetFilledPolysList(lay))
                if not g.is_empty:
                    zones[z.GetNetname(),lay].append(g)
    added = defaultdict(int)
    filled_nets = {board.FindNet(name).GetNetCode() for name in fields}

    class FilledPadEngine(route.Engine):
        def poly(self, geom, net, layer, clearance, pad=False, kind=0):
            super().poly(geom, net, layer, clearance, pad and net not in filled_nets, kind)

    eng = FilledPadEngine(contract, board)

    def stitch(name, rect, a, b, step):
        first = unary_union(zones[name,a]).buffer(-.33)
        second = unary_union(zones[name,b]).buffer(-.33)
        allowed = first.intersection(second).intersection(box(*rect))
        if allowed.is_empty:
            return
        x0,y0,x1,y1 = allowed.bounds
        code = board.FindNet(name).GetNetCode()
        nc = contract.classes[name]
        for xr in range(math.ceil(x0/step),math.floor(x1/step)+1):
            for yr in range(math.ceil(y0/step),math.floor(y1/step)+1):
                x,y=xr*step,yr*step
                if not allowed.covers(Point(x,y)):
                    continue
                if not eng.lib.router_clear_via(eng.ptr,code,.8,nc['clearance'],.4,x,y):
                    continue
                via=pcb.PCB_VIA(board)
                via.SetPosition(vec(x,y))
                via.SetLayerPair(pcb.F_Cu,pcb.B_Cu)
                via.SetWidth(nm(.8))
                via.SetDrill(nm(.4))
                via.SetNet(board.FindNet(name))
                via.SetIsFree(True)
                board.Add(via)
                eng.add_track(via)
                added[name]+=1

    try:
        # This ground island includes the lower pad of R_TOTAL_GND. A
        # 0.30 mm filled barrel at its east copper edge joins the In1 plane.
        gnd=board.FindNet('GND')
        if not any(t.Type()==pcb.PCB_VIA_T and t.GetPosition()==vec(83,37.5) for t in board.GetTracks()):
            assert eng.lib.router_clear_via(eng.ptr,gnd.GetNetCode(),.6,.2,.3,83.,37.5)
            via=pcb.PCB_VIA(board)
            via.SetPosition(vec(83.,37.5))
            via.SetLayerPair(pcb.F_Cu,pcb.B_Cu)
            via.SetWidth(nm(.6))
            via.SetDrill(nm(.3))
            via.SetNet(gnd)
            via.SetIsFree(True)
            board.Add(via)
            eng.add_track(via)
            added['GND']+=1
        # Stitch the two top ground islands to the continuous In1 return.
        for rect in ((64.88,28.31,68.09,30.99),(79.29,36.32,85.29,37.95)):
            stitch('GND',rect,pcb.F_Cu,pcb.In1_Cu,.8)
        for rect in ((82.4,25.1,88.6,28.0),(82.4,35.4,91.1,39.6)):
            stitch('+12V_SUP',rect,pcb.In2_Cu,pcb.In3_Cu,1.0)
        # The narrow portion of the south feed has usable copper at these
        # two confirmed clear sites. Parallel barrels carry the 4 A fan load.
        for x in (85.,86.5):
            stitch('+12V_SUP',(x-.02,39.48,x+.02,39.52),pcb.In2_Cu,pcb.In3_Cu,.5)
        for name, field in fields.items():
            for window in PLATE_WINDOWS:
                region=box(*field).intersection(box(*window))
                if not region.is_empty:
                    stitch(name,region.bounds,pcb.F_Cu,pcb.B_Cu,.8 if name=='VBAT_AUX' else 1.0)
    finally:
        eng.close()
    print('Thermal vias', dict(added), flush=True)
    refill(board)
    mask_windows(board)
    save(board)
    drc()


def refresh_values():
    contract = common.Contract(SRC)
    use_contract(contract)
    gen.schematic(contract)
    board = pcb.LoadBoard(str(contract.pcb))
    for fp in board.GetFootprints():
        fp.SetValue(contract.byref[fp.GetReference()]['value'])
    pcb.SaveBoard(str(contract.pcb),board)
    committed_rules()
    drc()


def kelvin_pickoff():
    """Move the amplifier's positive pickup to the inside of the shunt land."""
    contract=common.Contract(SRC)
    use_contract(contract)
    board=pcb.LoadBoard(str(contract.pcb))
    points={(103.7,51.7),(105.,50.4)}
    spur=next(t for t in board.GetTracks() if t.Type()!=pcb.PCB_VIA_T
              and t.GetNetname()=='OVP_SENSE'
              and {tuple(mm(v) for v in t.GetStart()),tuple(mm(v) for v in t.GetEnd())}==points)
    board.RemoveNative(spur)
    eng=route.Engine(contract,board)
    try:
        a,b,c=(105.,50.4),(105.5,50.9),(105.5,53.5)
        code=board.FindNet('OVP_SENSE').GetNetCode()
        nc=contract.classes['OVP_SENSE']
        for p,q in ((a,b),(b,c)):
            assert eng.clear(code,0,nc['width'],nc['clearance'],p,q)
            route.trace(board,eng,'OVP_SENSE',nc,0,p,q,[])
    finally:
        eng.close()
    save(board)
    drc()


if __name__ == '__main__':
    {'start':start,'route':route_signals,'finish':finish_signals,
     'vias':connect_thermal_vias,'refresh':refresh_values,'kelvin':kelvin_pickoff}[sys.argv[1]]()
