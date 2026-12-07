"""D103 on the logic board: the two 12 V XT60s become XT30s with new names (run after xt30_sources.py).

  python xt30_board.py <work dir holding logic.kicad_pcb and the project files>     (edits the board in place)

Placement, from the plugs' own drawings and the edge they keep (north, mating face toward -y):
- J_UMBILICAL_LOGIC, XT30PW-M: mating face 0.5 mm past the north edge, as breakout6's male XT30s, because the female
  cable plug's nose reaches below the pin axis and no board lip may sit under it. The face is 13.05 mm ahead of the
  contacts (pegs 10.00 ahead, face 3.05 beyond them), so the contacts sit at y 12.55, x 8.6
  (the XT60's sat at y 8.1 with its front 7.7 mm past the edge).
- J_ORIN_12V, XT30PW-F: mating face 0.45 mm inside the edge, as pdn2's outlets; the face is 14.05 mm ahead of the
  contacts, so they sit at y 14.5, x 33.4 (the XT60's at y 7.9). Its rear is now 5.4 mm north of the
  Jetson fuse body and 0.45 mm into the corner of the RGB header's 10 mm finger space; both neighbours of a 5.2 mm
  body, below where a puller or fingers grip (verify.py D40 reports both).
Each new footprint takes the old one's schematic path; pins 1 and 2 join their pours solidly (12 V feed and return).
Copper of other nets on the new pads goes. Small parts under the new bodies move to the nearest free place
(free_spot.py) and the copper that served their old pads goes; motif_finish.py signal joins them again.
Fiducial 1 moves the same way if the outlet covers it (motif_fiducial.py <board> 1).
Two power joins follow the new pads (mend):
- +12V_ORIN_OUT: the outlet's pad 1 now sits 6.4 mm south of the old XT60 pad, at the end of the existing F.Cu pour
  from the eFuse; a F.Cu pour of the same net bridges the two.
- +12V_LOGIC: the 1.2 mm In2 run from the via at (26.99, 16.24) east to the bank-input landing passed under the new
  outlet's pad 2; it now passes south of both outlet pads at the same width.
- ORIN_EN: R_ORIN_EN_B's pin 1 rejoins the existing via to the eFuse.
Then: motif_finish.py unstub (against the board before this script), signal for Q_ORIN_REARM's ORIN_EN and
ORIN_REARM pins, and motif_fanout.py for the moved parts' ground pins.
"""
import copy, sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E/'tools')]
from common import Contract, pcb, LAYERS, pad_shape
from gen import schematic
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
import free_spot as fs

mm, nm = pcb.ToMM, pcb.FromMM
REPLACE = {'J_UMBILICAL_LOGIC_XT60': ('J_UMBILICAL_LOGIC', (8.6, 12.55, 0.0)),
           'J_ORIN_12V_XT60': ('J_ORIN_12V', (33.4, 14.5, 0.0))}

def item_shape(t):
    if t.Type() == pcb.PCB_VIA_T:
        p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    a, e = t.GetStart(), t.GetEnd()
    return LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)

def new_footprint(c, b, ref, xyr, path, nc_names):
    f = c.footprint(c.byref[ref])
    f.SetPosition(pcb.VECTOR2I(nm(xyr[0]), nm(xyr[1]))); f.SetOrientationDegrees(xyr[2])
    f.SetPath(pcb.KIID_PATH(path)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    b.Add(f)
    k = 0
    for p in f.Pads():
        num = p.GetNumber(); row = c.pins[ref, num]; net = row['net']
        p.SetPinFunction(row['pin_name']); p.SetPinType('passive' if net else 'no_connect')
        if not net:   # each peg its own no-connect net, as KiCad names them (_1, _2), so the two pegs are not reported apart
            k += 1; net = nc_names.get((ref, num), f'unconnected-({ref}-{num})') + f'_{k}'
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net, max(b.GetNetsByNetcode().keys()) + 1))
        if num in ('1', '2'): p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
        p.SetNet(b.FindNet(net))
    return f

def mend(b):
    v = lambda x, y: pcb.VECTOR2I(nm(x), nm(y))
    z = pcb.ZONE(b); z.SetLayer(pcb.F_Cu); z.SetNet(b.FindNet('+12V_ORIN_OUT')); z.SetZoneName('+12V_ORIN_OUT outlet bridge')
    z.SetAssignedPriority(400); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetMinThickness(nm(.2))
    z.SetLocalClearance(nm(.2)); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((28.2, 11.2), (32.6, 11.2), (32.6, 16.2), (29.2, 16.2), (28.2, 14.0)): o.Append(nm(x), nm(y))
    b.Add(z)
    net = b.FindNet('+12V_LOGIC')
    for a, e in (((26.99, 16.24), (28.2, 17.45)), ((28.2, 17.45), (36.69, 17.45)), ((36.69, 17.45), (37.9, 16.24))):
        t = pcb.PCB_TRACK(b); t.SetLayer(pcb.In2_Cu); t.SetWidth(nm(1.2)); t.SetStart(v(*a)); t.SetEnd(v(*e)); t.SetNet(net); b.Add(t)
    # ORIN_EN: R_ORIN_EN_B (now turned 270 at (16.59, 11.2), pin 1 at y 10.38) rejoins the via at (18.6, 11.9) that
    # carries the run on B.Cu to the eFuse's EN pin; its old top-layer link went with the old pad
    net = b.FindNet('ORIN_EN')
    for a, e in (((16.59, 10.38), (17.3, 10.38)), ((17.3, 10.38), (18.6, 11.68)), ((18.6, 11.68), (18.6, 11.9))):
        t = pcb.PCB_TRACK(b); t.SetLayer(pcb.F_Cu); t.SetWidth(nm(.16)); t.SetStart(v(*a)); t.SetEnd(v(*e)); t.SetNet(net); b.Add(t)

def main(work):
    work = Path(work)
    c = Contract(E/'logic'); draft = copy.copy(c); draft.out = work
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(work/'logic.kicad_pcb'))
    new = []
    for old, (ref, xyr) in REPLACE.items():
        f0 = b.FindFootprintByReference(old); b.RemoveNative(f0)
        new.append(new_footprint(c, b, ref, xyr, path(ref), draft.nc_names))
    # other nets' copper on the new pads
    blocks = []
    for f in new:
        for p in f.Pads():
            for li, l in enumerate(LAYERS):
                if p.IsOnLayer(l): blocks.append((li, p.GetNetname(), pad_shape(p, l).buffer(.35)))
    gone = 0
    for t in list(b.GetTracks()):
        g = item_shape(t); n = t.GetNetname()
        lis = range(len(LAYERS)) if t.Type() == pcb.PCB_VIA_T else [LAYERS.index(t.GetLayer())]
        if any(li in lis and pn != n and g.intersects(ps) for li, pn, ps in blocks):
            b.RemoveNative(t); gone += 1
    print('copper removed from the new pads', gone)
    # parts the new bodies cover
    body = unary_union([fs.courtyard(f) for f in new])
    moved = []
    for f in list(b.GetFootprints()):
        r = f.GetReference()
        if r in [x.GetReference() for x in new]: continue
        if fs.courtyard(f).intersects(body):
            p = f.GetPosition(); here = (mm(p.x), mm(p.y))
            old_pads = [(q.GetNetname(), pad_shape(q, l)) for q in f.Pads() for l in LAYERS if q.IsOnLayer(l)]
            # L50: a wire tap stays within 4 mm of a board edge, where the harness wire reaches it
            keep = (lambda x, y: min(x, y, 110 - x, 112 - y) <= 4) if r.startswith('TP_TAP_') else None
            spot = fs.find(b, r, here, reach=12, keep=keep)
            if not spot: print('no free place for', r); continue
            fs.move(b, r, spot); moved.append((r, here, spot))
            # the copper that ended on this part's old pads (other copper of those nets stays for the finisher)
            for t in list(b.GetTracks()):
                g = item_shape(t)
                if any(t.GetNetname() == n and g.intersects(s) for n, s in old_pads) and t.Type() != pcb.PCB_VIA_T:
                    b.RemoveNative(t)
    for m in moved: print('moved', m)
    # fiducial 1 under the outlet: its marks and rule area move together
    rule = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'Fiducial 1 clearance']
    if rule and fs.poly_set(rule[0].Outline()).intersects(body):
        print('fiducial 1 is under a plug: move it with motif_fiducial-style placement')
    mend(b)
    b.BuildConnectivity()        # the filler's island removal reads connectivity; stale, it keeps dead islands
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(work/'logic.kicad_pcb'), b)

if __name__ == '__main__':
    main(sys.argv[1])
