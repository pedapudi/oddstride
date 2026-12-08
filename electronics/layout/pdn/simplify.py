#!/usr/bin/env python3
"""Simpler motor core circuits (pdn), 2026-12-07.

Owner: "Continue simplifying the circuits too, because it's possible you need extended parts because the circuit
itself is over engineered and can be simplified because it's solving problems that don't exist." JLC charges about
$3 for each Extended part type per order; on 1-2 robot orders such fixed charges are most of the cost.

Proposals from the core audit (2026-12-07), each adopted only if verify.py, sim.py and the board checks pass:
  1  The precharge stall comparator goes: U_SOFT_CMP (TLV1702), R_PCH_BIAS 47M, R_PCH_SCORE, R_PCH_STALL_PU,
     Q_PCH_LATCH and C_SOFT_BYP. It cut a stalled ramp within 10 ms to keep Q_PCH inside its 10 ms pulse curve.
     Instead the precharge current falls until Q_PCH's hot DC SOA line covers a shorted rail for the whole arm
     window: R_PCH_SENSE_TOP 39 -> 47 ohm (Basic). The slower ramp needs a longer window: R_CW_DIS 100k -> 150k
     (Basic). The TPS2490 fault timer then only has to outlast a normal ramp: C_PCH_TIMER 10 uF X7R 1210 -> the
     board's 22 uF X5R 1206 (Basic).
  3  Q_OV_14S and Q_OFF_SENSE (2N7002DW, both halves used independently) become two 2N7002 each (Basic): dropped.
     A legality search on the stripped board finds one SOT-23 site where Q_OV_14S stands and no second within 14 mm.
  4  R_CB_T2 8.87k 0.1 % -> 10k 0.1 % (the R_CB_B type), with a 100 ohm 1 % Basic R_CB_B2 under R_CB_B: dropped.
     verify.py and sim.py pass, but no 0603 site exists within 8 mm of R_CB_B without re-placing the brake sense block.
  5  R_CHOP_G, R_CHOP_G_A, R_CHOP_G_B (CRGP0603 10 ohm, 6.67 ohm together) -> one 1206 10 ohm 0.25 W (Basic). Three
     1206 parts do not fit between U_CHOP_DRV and Q_CHOP; one does, and the parallel pair is no longer needed: it cut
     overlap loss at the 25.8-34.3 kHz brake rates of PI/SI round 4, and with 10 ohm the hottest case is 6.1 W at
     today's rates and 11.7 W at 25.8 kHz against the 12.5 W budget, with a lower drain peak (slower edges).
  6  R_CHOP_HYS 6.2M -> 4.7M + 1.5M (R_CHOP_HYS2) in series, both Preferred: dropped for the same reason as 4
     (no 0603 site within 10 mm of R_CHOP_HYS).
  7  C_CB 820 pF C0G 2 % -> 1 nF X7R (Basic): dropped. The filter sets how far the rail overshoots the fixed brake
     level; with 25 A returned and nominal parts the rail peak was 59.955 V against the motors' 60 V trip. The X7R
     nominal adds 23 mV, and its +10 % / +15 % high side alone takes the peak to 60.006 V (sim.py brake model).
     CHANGES[3], [4], [6] and [7] are kept for the record.

usage (from electronics/): tools/.venv/bin/python layout/pdn/simplify.py [--sources] [--adopt]
  --sources  rewrite pdn/parts.csv and pdn/netlist.csv from pdn/superseded/before-simplify/
  --strip [REF:x:y:rot ...]  save the stripped board (with trial placements) for a placement search
  (none)     build the board in tools/out/pdn/simplify-work/ and run DRC with schematic parity
  --adopt    copy the work board, sheets and nets into tools/out/pdn/ (needs DRC 0/0/0)
"""
import copy, csv, json, math, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump
from gen import schematic
mm, nm = pcb.ToMM, pcb.FromMM

SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
BEFORE = SRC / 'superseded/before-simplify'
WORK = OUT / 'simplify-work'
ADOPT = (1, 5)                   # proposals applied; 3, 4, 6 and 7 dropped (see above)

R0603, R1206 = 'Resistor_SMD:R_0603_1608Metric', 'Resistor_SMD:R_1206_3216Metric'
SOT23 = 'Package_TO_SOT_SMD:SOT-23'
FB_2N7002 = 'Fallback (PARTS-ALTERNATIVES.csv): C16338 2N7002LT1G (Extended, 264,927 in stock; 2N7002LT1G: same SOT-23)'


def part(ref, value, mpn, lcsc, footprint, subsystem, klass, notes):
    return dict(ref=ref, value=value, mpn=mpn, lcsc=lcsc, footprint=footprint, subsystem=subsystem, populate='1',
                **{'class': klass}, notes=notes)


# proposal -> (removed refs, {ref: new or changed part row}, {ref: [(pad, pin_name, net)]} replacing that ref's pins)
CHANGES = {
    1: (('U_SOFT_CMP', 'R_PCH_BIAS', 'R_PCH_SCORE', 'R_PCH_STALL_PU', 'Q_PCH_LATCH', 'C_SOFT_BYP'),
        {'R_PCH_SENSE_TOP': part('R_PCH_SENSE_TOP', '47ohm 1%', '0603WAF470JT5E', 'C23182', R0603, 'PRECHARGE', 'Basic',
             'Attenuates the PAC05 drop to the TPS2490 current-sense range: 0.92-1.30 A, so the hot DC SOA line of Q_PCH '
             'covers a shorted rail for the whole arm window (1.25x). Fallback (JLC catalogue 2026-12-07): C114623 '
             'RC0603FR-0747RL (Extended, 1,073,949 in stock; same value, size and 1 %; drop-in)'),
         'C_PCH_TIMER': part('C_PCH_TIMER', '22uF 25V X5R', 'CL31A226KAHNNNE', 'C12891', 'Capacitor_SMD:C_1206_3216Metric',
             'PRECHARGE', 'Basic',
             'TPS2490 fault timer: outlasts the slowest normal ramp at its smallest biased value; the arm window ends a '
             'stalled ramp first. Fallback (PARTS-ALTERNATIVES.csv): C6119968 CGA1206X5R226M250NT (Extended, 218,088 '
             'in stock; Same value, size, tolerance and dielectric; drop-in)'),
         'R_CW_DIS': part('R_CW_DIS', '150kohm 1%', '0603WAF1503T5E', 'C22807', R0603, 'SEQ', 'Basic',
             'Arm window discharge: the window outlasts the slowest 47 ohm precharge ramp. Fallback '
             '(PARTS-ALTERNATIVES.csv): C114660 RC0603FR-07150KL (Extended, 1,041,475 in stock; Same value, size, '
             'tolerance and dielectric; drop-in)')},
        {}),
    3: (('Q_OV_14S', 'Q_OFF_SENSE'),
        {'Q_OV_14S_A': part('Q_OV_14S_A', '2N7002 60V', '2N7002', 'C8545', SOT23, 'SEQ', 'Basic',
             '12S to 14S (MODE14) shorts R_OV_10S. With Q_OV_14S_B, the 10S limit is a start test only (B1-3). ' + FB_2N7002),
         'Q_OV_14S_B': part('Q_OV_14S_B', '2N7002 60V', '2N7002', 'C8545', SOT23, 'SEQ', 'Basic',
             'Motors on (DONE) shorts R_OV_10S. ' + FB_2N7002),
         'Q_OFF_SENSE_A': part('Q_OFF_SENSE_A', '2N7002 60V', '2N7002', 'C8545', SOT23, 'AUX', 'Basic',
             'Level shifts the button for P6. ' + FB_2N7002),
         'Q_OFF_SENSE_B': part('Q_OFF_SENSE_B', '2N7002 60V', '2N7002', 'C8545', SOT23, 'AUX', 'Basic',
             'Shorts the long-press timing capacitor through R_BTN_DIS while the button is released (gate on the '
             'contact). ' + FB_2N7002)},
        {'Q_OV_14S_A': [('1', 'G', 'MODE14'), ('2', 'S', 'PWR_GND'), ('3', 'D', 'OV_LOW')],
         'Q_OV_14S_B': [('1', 'G', 'DONE'), ('2', 'S', 'PWR_GND'), ('3', 'D', 'OV_LOW')],
         'Q_OFF_SENSE_A': [('1', 'G', 'BUTTON_SENSE'), ('2', 'S', 'PWR_GND'), ('3', 'D', 'BUTTON_PRESSED')],
         'Q_OFF_SENSE_B': [('1', 'G', 'BUTTON_SENSE'), ('2', 'S', 'PWR_GND'), ('3', 'D', 'BUTTON_DIS')]}),
    4: ((),
        {'R_CB_T2': part('R_CB_T2', '10kohm 0.1%', 'RT0603BRD0710KL', 'C95204', R0603, 'CHOPPER', 'Extended',
             'Fixed brake level divider, the R_CB_B type. Fallback (PARTS-ALTERNATIVES.csv): C25804 0603WAF1002T5E '
             '(Basic, 48,631,153 in stock; Basic 1 % fails the same windows; only for the legs listed under T2)'),
         'R_CB_B2': part('R_CB_B2', '100ohm 1%', '0603WAF1000T5E', 'C22775', R0603, 'CHOPPER', 'Basic',
             'Trim under R_CB_B: 10.1k against 110k sets the fixed brake level with the 10k 0.1 % R_CB_T2; its 1 % '
             'moves the level by 0.01 %. Fallback (PARTS-ALTERNATIVES.csv): C105588 RC0603FR-07100RL (Extended, '
             '7,130,947 in stock; Same value, size, tolerance and dielectric; drop-in)')},
        {'R_CB_B': [('1', '1', 'VBUS_SNS'), ('2', '2', 'CB_B')],
         'R_CB_B2': [('1', '1', 'CB_B'), ('2', '2', 'PWR_GND')]}),
    5: (('R_CHOP_G_A', 'R_CHOP_G_B'),
        {'R_CHOP_G': part('R_CHOP_G', '10ohm 1% 0.25W', '1206W4F100JT5E', 'C17903', R1206, 'CHOPPER', 'Basic',
             'Brake gate resistor, the only one (P35 fitted one 10 ohm; the 20 ohm pair in parallel cut overlap loss at '
             'the 25.8-34.3 kHz rates modelled then; at today\'s rates 10 ohm alone stays under the 12.5 W switch budget, '
             'sim.py). Takes all the gate-drive heat: at most 86 mW at 34.3 kHz against 138 mW derated at the 108 C '
             'site; about 1.3 uJ per edge. Fallback (JLC catalogue 2026-12-07): C108080 RC1206FR-0710RL (Extended, '
             '1,043,738 in stock; same value, size and 1 %; drop-in)')},
        {}),
    6: ((),
        {'R_CHOP_HYS': part('R_CHOP_HYS', '4.7Mohm 1%', '0603WAF4704T5E', 'C23163', R0603, 'CHOPPER', 'Preferred',
             'Brake comparator hysteresis, 6.2M with R_CHOP_HYS2 in series. Fallback (JLC catalogue 2026-12-07): '
             'C123423 RC0603FR-074M7L (Extended, 67,663 in stock; same value, size and 1 %; drop-in)'),
         'R_CHOP_HYS2': part('R_CHOP_HYS2', '1.5Mohm 1%', '0603WAF1504T5E', 'C4172', R0603, 'CHOPPER', 'Preferred',
             'Brake comparator hysteresis, 6.2M with R_CHOP_HYS in series. Fallback (JLC catalogue 2026-12-07): '
             'C137773 RC0603FR-071M5L (Extended, 71,516 in stock; same value, size and 1 %; drop-in)')},
        {'R_CHOP_HYS': [('1', '1', 'CHOP_DRV_OUT'), ('2', '2', 'CHOP_HYS_MID')],
         'R_CHOP_HYS2': [('1', '1', 'CHOP_HYS_MID'), ('2', '2', 'VBUS_SNS')]}),
    7: ((),
        {'C_CB': part('C_CB', '1nF 50V X7R', 'CL10B102KB8NNNC', 'C1588', 'Capacitor_SMD:C_0603_1608Metric', 'CHOPPER',
             'Basic',
             'Brake sense filter; sets the chopper rate. X7R: 0.74-1.27 nF over tolerance, temperature, 5 V bias and '
             'ageing, in sim.py. Fallback (PARTS-ALTERNATIVES.csv): C3012379 CSA0603X7R102K500JT (Extended, 2,802,636 '
             'in stock; Same value, size, tolerance and dielectric; drop-in)')},
        {}),
}


def rows(path):
    with path.open(newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def write(path, head, data):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(data)


# a new ref goes after this one, in parts.csv and netlist.csv
ANCHOR = {'Q_OV_14S_A': 'Q_OV_14S', 'Q_OV_14S_B': 'Q_OV_14S_A', 'Q_OFF_SENSE_A': 'Q_OFF_SENSE',
          'Q_OFF_SENSE_B': 'Q_OFF_SENSE_A', 'R_CB_B2': 'R_CB_B', 'R_CHOP_HYS2': 'R_CHOP_HYS'}


def sources():
    parts, nets = rows(BEFORE / 'parts.csv'), rows(BEFORE / 'netlist.csv')
    phead, nhead = list(parts[0]), list(nets[0])
    for k in ADOPT:
        gone, new, pins = CHANGES[k]
        for ref, row in new.items():
            at = [i for i, p in enumerate(parts) if p['ref'] == ref]
            if at: parts[at[0]] = row
            else: parts.insert(next(i for i, p in enumerate(parts) if p['ref'] == ANCHOR[ref]) + 1, row)
        for ref, pl in pins.items():
            new_rows = [dict(ref=ref, pad=p, pin_name=n, net=net) for p, n, net in pl]
            at = [i for i, n in enumerate(nets) if n['ref'] == ref]
            if not at:
                i0 = max(i for i, n in enumerate(nets) if n['ref'] == ANCHOR[ref]) + 1; at = [i0, i0 - 1]
            nets[at[0]:at[-1] + 1] = new_rows
        parts = [p for p in parts if p['ref'] not in gone]
        nets = [n for n in nets if n['ref'] not in gone]
    write(SRC / 'parts.csv', phead, parts); write(SRC / 'netlist.csv', nhead, nets)
    print('sources: proposals', ADOPT, '| parts', len(parts), '| netlist rows', len(nets))


# ---------------------------------------------------------------------------------------------------------- board
REMOVED = ('U_SOFT_CMP', 'R_PCH_BIAS', 'R_PCH_SCORE', 'R_PCH_STALL_PU', 'Q_PCH_LATCH', 'C_SOFT_BYP',   # 1
           'R_CHOP_G_A', 'R_CHOP_G_B')                                                              # 5
VALUE_ONLY = ('R_PCH_SENSE_TOP', 'R_CW_DIS')
# R_CHOP_G: one 1206 upright where the three 0603s stood (legality search on the stripped board: the only 1206 site
# between U_CHOP_DRV and Q_CHOP); gate pad north towards the Q_CHOP gate, driver pad south.
NEW = {'R_CHOP_G': ((32.0, 36.5), 90.0)}
FAILS = 3
TOL = .02


def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))
def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


def key(t):
    if t.Type() == pcb.PCB_VIA_T: return ('via', t.GetNetname(), P(t.GetPosition()))
    return ('trk', t.GetNetname(), t.GetLayer(), P(t.GetStart()), P(t.GetEnd()))


def prune(b, nets, boxes, boxed=('PWR_GND',), protect=frozenset()):
    """Remove copper of nets left dangling: tracks with a free end and vias that join fewer than two items (tracks,
    pads, filled zone layers). Nets in boxed are pruned only inside boxes (ground has many legitimate pour links).
    Items in protect (keys of copper already dangling on the before board) are left as they were."""
    inside = lambda q: any(x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for x0, y0, x1, y1 in boxes)
    pads, zones = {}, {}
    for f in b.GetFootprints():
        for q in f.Pads(): pads.setdefault(q.GetNetname(), []).append(q)
    for zn in b.Zones():
        if not zn.GetIsRuleArea(): zones.setdefault(zn.GetNetname(), []).append(zn)
    in_zone = lambda net, lay, q: any(zn.IsOnLayer(lay) and zn.HitTestFilledArea(lay, vec(q)) for zn in zones.get(net, ()))
    n = 0
    while True:
        tracks = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and t.GetNetname() in nets]
        vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() in nets]
        def joined(t, q):
            net, lay = t.GetNetname(), t.GetLayer()
            if any(q2.IsOnLayer(lay) and q2.HitTest(vec(q)) for q2 in pads.get(net, ())): return True
            if any(v.GetNetname() == net and math.dist(P(v.GetPosition()), q) < mm(v.GetWidth(pcb.F_Cu)) / 2 for v in vias): return True
            if any(u is not t and u.GetNetname() == net and u.GetLayer() == lay and u.HitTest(vec(q), 0) for u in tracks): return True
            return in_zone(net, lay, q)
        ok = lambda t, q: (t.GetNetname() not in boxed or inside(q)) and key(t) not in protect
        gone = [t for t in tracks if ok(t, P(t.GetStart())) and ok(t, P(t.GetEnd()))
                and not (joined(t, P(t.GetStart())) and joined(t, P(t.GetEnd())))]
        for v in vias:
            q = P(v.GetPosition())
            if not ok(v, q): continue
            k = sum(1 for t in tracks if t.GetNetname() == v.GetNetname() and t not in gone and
                    (math.dist(P(t.GetStart()), q) < .05 or math.dist(P(t.GetEnd()), q) < .05))
            k += sum(1 for q2 in pads.get(v.GetNetname(), ()) if q2.HitTest(vec(q)))
            k += sum(1 for lay in pcb.LSET.AllCuMask().CuStack() if in_zone(v.GetNetname(), lay, q))
            if k < 2: gone.append(v)
        if not gone: return n
        for t in gone:
            if t.Type() != pcb.PCB_VIA_T and shorten(t, tracks, vias): n += 1; continue
            b.RemoveNative(t); n += 1


def shorten(t, tracks, vias):
    """A dangling track that something joins in its middle keeps the part up to the farthest such joint."""
    a_, c_ = P(t.GetStart()), P(t.GetEnd())
    pts = [P(u.GetStart()) for u in tracks if u is not t and u.GetNetname() == t.GetNetname() and u.GetLayer() == t.GetLayer()]
    pts += [P(u.GetEnd()) for u in tracks if u is not t and u.GetNetname() == t.GetNetname() and u.GetLayer() == t.GetLayer()]
    pts += [P(v.GetPosition()) for v in vias if v.GetNetname() == t.GetNetname()]
    mid = [q for q in pts if min(math.dist(q, a_), math.dist(q, c_)) > .01 and t.HitTest(vec(q), 0)]
    if not mid: return False
    tracks_ = [u for u in tracks if u is not t and u.GetNetname() == t.GetNetname() and u.GetLayer() == t.GetLayer()]
    end_joined = lambda q: any(u.HitTest(vec(q), 0) for u in tracks_) or any(math.dist(P(v.GetPosition()), q) < .05 for v in vias if v.GetNetname() == t.GetNetname())
    keep, free = (a_, c_) if end_joined(a_) else (c_, a_)
    far = max(mid, key=lambda q: math.dist(q, keep))
    if end_joined(a_) and end_joined(c_): return False
    if keep == a_: t.SetEnd(vec(far))
    else: t.SetStart(vec(far))
    return True



def fanout(b, net, p):
    """Remove the F.Cu fan-out of a removed pad at p: the track chain to its via, and the via when nothing else uses
    it (ground pads reach the planes this way; the via served only that pad)."""
    n = 0
    while True:
        tr = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == net and t.GetLayer() == pcb.F_Cu
              and min(math.dist(P(t.GetStart()), p), math.dist(P(t.GetEnd()), p)) < .02]
        vi = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net and math.dist(P(t.GetPosition()), p) < .02]
        pads = [q for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == net and q.HitTest(vec(p))]
        if pads: return n
        if vi:
            others = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == net
                      and min(math.dist(P(t.GetStart()), p), math.dist(P(t.GetEnd()), p)) < .02]
            if not others: b.RemoveNative(vi[0]); n += 1
            return n
        if len(tr) != 1: return n
        t = tr[0]; q = P(t.GetEnd()) if math.dist(P(t.GetStart()), p) < .02 else P(t.GetStart())
        b.RemoveNative(t); n += 1; p = q


def refoot(c, b, ref, path=None):
    """Replace ref's footprint by its parts.csv land at the same place and rotation; pads keep their nets."""
    old = b.FindFootprintByReference(ref)
    f = c.footprint(c.byref[ref])
    f.SetPosition(old.GetPosition()); f.SetOrientation(old.GetOrientation()); f.SetPath(old.GetPath())
    f.SetReference(ref); f.SetValue(c.byref[ref]['value'])
    f.Reference().SetVisible(old.Reference().IsVisible()); f.Value().SetVisible(old.Value().IsVisible())
    b.RemoveNative(old); b.Add(f)
    for q in f.Pads():
        row = c.pins[ref, q.GetNumber()]
        q.SetPinFunction(row['pin_name']); q.SetPinType('passive'); q.SetNet(b.FindNet(row['net']))
    return f


def strip(c):
    """The before board with the replaced parts and their copper removed; the pads that change net freed;
    C_PCH_TIMER on its 1206 land in place."""
    b = pcb.LoadBoard(str(BEFORE / 'pdn.kicad_pcb'))
    new_nets = set(c.nets)
    ref_b = pcb.LoadBoard(str(BEFORE / 'pdn.kicad_pcb'))             # copper already dangling before stays as it was
    before = {key(t) for t in ref_b.GetTracks()}
    prune(ref_b, set(new_nets), [], boxed=())
    protect = before - {key(t) for t in ref_b.GetTracks()}
    boxes, hold, nets = [], [], set()
    box = lambda f, m=2: (lambda bb: (mm(bb.GetX()) - m, mm(bb.GetY()) - m, mm(bb.GetRight()) + m, mm(bb.GetBottom()) + m))(f.GetBoundingBox())
    ground = []
    for ref in REMOVED + tuple(NEW):
        f = b.FindFootprintByReference(ref); boxes.append(box(f))
        nets |= {q.GetNetname() for q in f.Pads()}
        ground += [P(q.GetPosition()) for q in f.Pads() if q.GetNetname() == 'PWR_GND']
        hold.append(f); b.RemoveNative(f)
    fan = sum(fanout(b, 'PWR_GND', q) for q in ground)
    refoot(c, b, 'C_PCH_TIMER')
    for t in list(b.GetTracks()):                       # nets that no longer exist (PCH_STALL, PCH_SCORE, CHOP_GATE_MID)
        if t.GetNetname() and t.GetNetname() not in new_nets: b.RemoveNative(t)
    nets = {n_ for n_ in nets if n_ in new_nets}
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    return b, boxes, fan + prune(b, nets, boxes, protect=protect)


def place(c, b, ref, xy, rot, path=None):
    """Add ref's parts.csv footprint at xy (mm) and rot (degrees), pads on their netlist nets."""
    f = c.footprint(c.byref[ref])
    f.SetPosition(vec(xy)); f.SetOrientationDegrees(rot); f.SetReference(ref); f.SetValue(c.byref[ref]['value'])
    if path: f.SetPath(pcb.KIID_PATH(path))
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    b.Add(f)
    for q in f.Pads():
        row = c.pins[ref, q.GetNumber()]
        q.SetPinFunction(row['pin_name']); q.SetPinType('passive')
        q.SetNet(b.FindNet(row['net']) or _net(b, row['net']))
    return f


def _net(b, name):
    b.Add(pcb.NETINFO_ITEM(b, name)); return b.FindNet(name)


def drc(tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(WORK / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def build():
    import route
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n_ in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(BEFORE / n_, WORK / n_)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b, boxes, n = strip(c); print('stripped: pruned', n, 'items', flush=True)
    for ref in VALUE_ONLY: b.FindFootprintByReference(ref).SetValue(c.byref[ref]['value'])
    b.FindFootprintByReference('C_PCH_TIMER').SetPath(pcb.KIID_PATH(path('C_PCH_TIMER')))
    for ref, (xy, rot) in NEW.items():
        f = place(c, b, ref, xy, rot, path(ref))
        if ref == 'R_CHOP_G' and P(next(q for q in f.Pads() if q.GetNumber() == '1').GetPosition())[1] < xy[1]:
            f.SetOrientationDegrees(rot + 180)      # driver pad (1) to the south
    # R_CHOP_G: the gate pad meets the Q_CHOP gate on F.Cu; the driver pad takes the CHOP_DRV_OUT copper that fed
    # R_CHOP_G_A (driver pin 5 to its pad, and on to R_CHOP_HYS through the In3 feedback run).
    from finish_pdn import Copper
    cu = Copper(c, b)
    g2, d1 = cu.at('R_CHOP_G', 2), cu.at('R_CHOP_G', 1)
    cu.track('CHOPPER_GATE', 0, [(g2[0], 35.45), cu.at('Q_CHOP', 1)])
    cu.track('CHOP_DRV_OUT', 0, [(30.795, 36.46), (d1[0] - .6, 37.0), (d1[0] - .6, d1[1]), d1])
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    tag = 'placed'; rep = drc(tag)
    print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    if '--place-only' in sys.argv: return rep
    c.out = WORK; c.config['max_expansions'] = 80_000_000
    for attempt in range(FAILS):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(WORK / 'pdn.kicad_pcb')); eng = route.Engine(c, b); added = []
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 600, added); eng.close()
        print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed, flush=True)
        pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
        tag = f'routed{attempt}'; rep = drc(tag); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    shutil.copy2(WORK / f'drc-{tag}.json', WORK / 'drc-final.json')
    return rep


def adopt():
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [WORK / 'pdn.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json',
                WORK / 'schematic-check.json']:
        shutil.copy2(src, OUT / src.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'checks-drc.json')
    b = pcb.LoadBoard(str(OUT / 'pdn.kicad_pcb'))
    p = OUT / 'positions.csv'
    with p.open(newline='') as f: rows = list(csv.DictReader(f))
    rows = [r for r in rows if r['ref'] not in REMOVED]
    for r in rows:
        if r['ref'] in NEW:
            f = b.FindFootprintByReference(r['ref'])
            r.update(x=round(mm(f.GetPosition().x), 3), y=round(mm(f.GetPosition().y), 3), rotation=f.GetOrientationDegrees())
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted')


if __name__ == '__main__':
    if '--sources' in sys.argv: sources()
    elif '--adopt' in sys.argv: adopt()
    elif '--strip' in sys.argv:
        c = Contract(SRC); b, boxes, n = strip(c); WORK.mkdir(exist_ok=True)
        for arg in sys.argv[2:]:                        # trial placements: REF:x:y:rot
            ref, x, y, r = arg.split(':'); place(c, b, ref, (float(x), float(y)), float(r))
        pcb.SaveBoard(str(WORK / 'stripped.kicad_pcb'), b); print('stripped; pruned', n, 'items')
    else: build()
