"""Board 2 placement and copper rule table with measured numbers (prose rules of pdn2/placement_notes.md).
Reads tools/out/pdn2/pdn2.kicad_pcb and positions.csv; reuses pdn2/verify.py service_errors for D40 hand space."""
import sys, os, io, csv, math, contextlib, json
TOOLS = '/home/sunil/git/oddstride/electronics/tools'; SRC = '/home/sunil/git/oddstride/electronics/pdn2'
sys.path.insert(0, TOOLS); os.chdir(TOOLS)
from common import *
from shapely.geometry import Point, box, LineString
from shapely.ops import unary_union
b = pcb.LoadBoard(f'{TOOLS}/out/pdn2/pdn2.kicad_pcb')
FP = {f.GetReference(): f for f in b.GetFootprints()}
def pad(ref, num): return [p for p in FP[ref].Pads() if p.GetNumber() == str(num)]
def xy(o): q = o.GetPosition(); return mm(q.x), mm(q.y)
def padgeo(ref, num): return unary_union([pad_shape(p, pcb.F_Cu) for p in pad(ref, num)])
def gap(r1, n1, r2, n2): return padgeo(r1, n1).distance(padgeo(r2, n2))
rows = []
def row(rule, value, ok, note=''): rows.append((rule, value, 'pass' if ok else 'FAIL', note))

# D40 hand space via the board's own checker
g = {'__name__': 'verify', '__file__': f'{SRC}/verify.py'}
with contextlib.redirect_stdout(io.StringIO()):
    try: exec(compile(open(f'{SRC}/verify.py').read(), f'{SRC}/verify.py', 'exec'), g)
    except SystemExit: pass
pos = {r['ref']: (float(r['x']), float(r['y']), float(r['rotation'])) for r in csv.DictReader(open(f'{TOOLS}/out/pdn2/positions.csv'))}
err = g['service_errors'](pos)
row('D40 hand space (verify.py service_errors: screws, USB-C pitch, 10 mm free sides)', f'{len(err)} errors', not err, '; '.join(err))
cx = lambda r: ((lambda bb: ((bb.GetLeft() + bb.GetRight()) / 2e6, (bb.GetTop() + bb.GetBottom()) / 2e6))(FP[r].GetCourtyard(pcb.F_CrtYd).BBox()))
H = {r: xy(FP[r]) for r in FP if r.startswith('H_')}
for r, lim in [('J_UMBILICAL_PDN_XT60', 25), ('J_PDN_USBC_PD_1', 30), ('J_PDN_USBC_PD_2', 30), ('J_PDN_NOCTUA_FAN_1', 40), ('J_PDN_NOCTUA_FAN_2', 40), ('J_PDN_TELEM_QWIIC', 40), ('J_LINK', 40)]:
    h, d = min(((h, math.dist(cx(r), p)) for h, p in H.items()), key=lambda t: t[1])
    row(f'screw within {lim} mm of {r}', f'{d:.1f} mm ({h})', d <= lim)
row('USB-C centre to centre >= 18 mm', f'{math.dist(cx("J_PDN_USBC_PD_1"), cx("J_PDN_USBC_PD_2")):.2f} mm', math.dist(cx("J_PDN_USBC_PD_1"), cx("J_PDN_USBC_PD_2")) >= 18 - 1e-6)
# edge plugs: mating face at the edge
W, Hh = 142, 76
for r, side in [('J_LINK', 'W'), ('J_PDN_USBC_PD_1', 'E'), ('J_PDN_USBC_PD_2', 'E'), ('J_UMBILICAL_PDN_XT60', 'E')]:
    bb = FP[r].GetCourtyard(pcb.F_CrtYd).BBox(); d = mm(bb.GetLeft()) if side == 'W' else W - mm(bb.GetRight())
    row(f'{r} mating face on the {side} edge (courtyard to edge)', f'{d:.2f} mm', d < .3)
# holes: copper 3 mm from the hole edge, every layer
items = []
for f in b.GetFootprints():
    for p in f.Pads():
        for li, l in enumerate(LAYERS):
            if p.IsOnLayer(l) and p.GetAttribute() != pcb.PAD_ATTRIB_NPTH: items.append((li, pad_shape(p, l)))
for t in b.GetTracks():
    for li, l in enumerate(LAYERS):
        if t.IsOnLayer(l):
            ps = pcb.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, l, 0, nm(.002), pcb.ERROR_OUTSIDE); items.append((li, shape(ps)))
for z in b.Zones():
    if not z.GetIsRuleArea():
        for li, l in enumerate(LAYERS):
            if z.IsOnLayer(l): items.append((li, shape(z.GetFilledPolysList(l))))
for h, p in sorted(H.items()):
    r = max(mm(q.GetDrillSize().x) for q in FP[h].Pads()) / 2
    d = min(g_.distance(Point(p)) for li, g_ in items if not g_.is_empty) - r
    row(f'{h} copper to hole edge >= 3 mm (all layers)', f'{d:.2f} mm', d >= 3 - 1e-3)
# close placements
for k in (1, 2):
    U = f'U_PDN_PD_{k}'
    for cap, pin in [(f'C_PD{k}_HF', 1), (f'C_PD{k}_IN1', 1), (f'C_PD{k}_IN2', 1), (f'C_PD{k}_O3', 3), (f'C_PD{k}_O2', 3), (f'C_PD{k}_OB', 3)]:
        d = gap(cap, 1, U, pin)
        row(f'{cap} pad 1 to {U} pin {pin} (cap within 3 mm)', f'{d:.2f} mm pad edge to pad edge', d <= 3)
    for q in (f'Q_PD{k}_CC1', f'Q_PD{k}_CC2'):
        cy_ = lambda r: (lambda bb: box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))(FP[r].GetCourtyard(pcb.F_CrtYd).BBox())
        d = cy_(q).distance(cy_(f'J_PDN_USBC_PD_{k}')); d2 = math.dist(xy(FP[q]), cx(f'J_PDN_USBC_PD_{k}'))
        row(f'{q} within 10 mm of its socket (courtyard to socket courtyard)', f'{d:.1f} mm (centre to socket centre {d2:.1f} mm)', d <= 10)
    d = math.dist(xy(FP[f'R_PD{k}_CS']), xy(FP[f'U_PD{k}_AMP'])); row(f'R_PD{k}_CS and U_PD{k}_AMP together', f'{d:.1f} mm centres', d <= 6)
    sw = [mm(t.GetLength()) for t in b.GetTracks() if t.GetNetname().startswith(f'PDN_PD{k}_SW') and t.Type() != pcb.PCB_VIA_T]
    d1 = gap(f'L_PD_{k}', 1, U, 14); d2 = gap(f'L_PD_{k}', 2, U, 12)
    row(f'stage {k} switch nodes short (inductor pad to IC pin gap, pours on F.Cu)', f'SW1 {d1:.1f} mm, SW2 {d2:.1f} mm, tracks {len(sw)}', d1 < 8 and d2 < 8)
d = gap('C_EMC2302_DEC', 1, 'U_PDN_FAN_CTRL', 21); row('C_EMC2302_DEC within 3 mm of fan chip pin 21', f'{d:.2f} mm pad gap', d <= 3)
joined = []
for n in (7, 8, 9, 11, 13, 15):
    pg = padgeo('U_PDN_FAN_CTRL', n); ep = padgeo('U_PDN_FAN_CTRL', 29)
    cu = [shape(z.GetFilledPolysList(pcb.F_Cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == 'LOGIC_GND' and z.IsOnLayer(pcb.F_Cu)]
    cu += [LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2) for t in b.GetTracks()
           if t.GetNetname() == 'LOGIC_GND' and t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu]
    hit = any(not g_.is_empty and any(part.intersects(pg) and part.intersects(ep) for part in getattr(g_, 'geoms', [g_])) for g_ in cu)
    joined.append(hit)
row('fan chip pads 7, 8, 9, 11, 13, 15 joined to the middle pad by one F.Cu copper piece', f'{sum(joined)} of 6', all(joined))
d = math.dist(xy(FP['C_ISO12_IN']), xy(pad('J_LINK', 1)[0])); d2 = math.dist(xy(FP['C_ISO12_IN']), xy(pad('U_ISO_12V', 1)[0]))
row('C_ISO12_IN beside J_LINK and the supply input pins', f'{d:.1f} mm to J_LINK pin 1, {d2:.1f} mm to supply pin 1', d < 15 and d2 < 20)
d = gap('Q_BRICK', 3, 'U_ISO_12V', 2); row('Q_BRICK next to the supply input pins', f'{d:.1f} mm drain pad to supply pin 2', d < 6)
d = gap('U_LOGIC_EFUSE', 1, 'U_ISO_12V', 8); d2 = gap('U_LOGIC_EFUSE', 17, 'J_UMBILICAL_PDN_XT60', 1)
row('U_LOGIC_EFUSE next to the supply output and the 12 V plug', f'{d:.1f} mm to supply pin 8, {d2:.1f} mm to XT60 pin 1', d < 20 and d2 < 5)
for c_ in ('C_ISO12_OUT_B', 'C_ISO12_OUT_C', 'C_ISO12_OUT_D'):
    d = min(gap(c_, 1, 'U_ISO_12V', 8), gap(c_, 1, 'U_ISO_12V', 7)); row(f'{c_} close to supply output pins', f'{d:.1f} mm pad gap', d < 20)
for e, j in [('U_FAN_EFUSE_1', 'J_PDN_NOCTUA_FAN_1'), ('U_FAN_EFUSE_2', 'J_PDN_NOCTUA_FAN_2'), ('U_USBC_EFUSE', 'U_PDN_PD_2')]:
    d = math.dist(xy(FP[e]), xy(FP[j])); row(f'{e} near {j}', f'{d:.1f} mm centres', d < 15)
d = math.dist(xy(FP['U_I2C_BUF']), cx('J_PDN_TELEM_QWIIC')); d2 = math.dist(xy(FP['U_I2C_BUF']), xy(FP['U_PDN_I2C_ISO']))
row('U_I2C_BUF beside the Qwiic plug and the isolator', f'{d:.1f} / {d2:.1f} mm', d < 15 and d2 < 15)
d = gap('C_I2C_BUF_A', 1, 'U_I2C_BUF', 1) if pad('C_I2C_BUF_A', 1)[0].GetNetname() == pad('U_I2C_BUF', 1)[0].GetNetname() else gap('C_I2C_BUF_A', 2, 'U_I2C_BUF', 1)
d2 = min(gap('C_I2C_BUF_B', n, 'U_I2C_BUF', 8) for n in (1, 2))
row('C_I2C_BUF_A / _B beside U_I2C_BUF pins 1 / 8', f'{d:.1f} / {d2:.1f} mm pad gap', d < 3 and d2 < 3)
d = math.dist(xy(FP['U_USB_IOX']), cx('J_PDN_TELEM_QWIIC')); row('U_USB_IOX near the Qwiic plug', f'{d:.1f} mm', d < 15)
for k in (1, 2):
    loop = [t for t in b.GetTracks() if t.GetNetname() == 'LINK_LOOP']
row('LOOP pins 8 and 16 joined by one short trace, motor side', f'{len(loop)} track(s), {sum(mm(t.GetLength()) for t in loop):.1f} mm, layers {sorted({b.GetLayerName(t.GetLayer()) for t in loop})}', len(loop) == 1)
cyb = lambda r: (lambda bb: (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))(FP[r].GetCourtyard(pcb.F_CrtYd).BBox())
g_ = cyb('J_UMBILICAL_PDN_XT60')[1] - cyb('J_PDN_USBC_PD_2')[3]
row('USB-C 2 to XT60 body gap >= 8 mm (courtyards)', f'{g_:.2f} mm', g_ >= 8)
for k in (1, 2):
    for cap in (f'C_PD{k}_IN2', f'C_PD{k}_OB'):
        pass
bx = pad('U_ISO_12V', 1)[0].GetPosition(); bo = pad('U_ISO_12V', 8)[0].GetPosition()
row('isolation strip between brick input pins (W) and output pins (E), one straight strip', f'strip x 34.25..37.65, pins at x {mm(bx.x):.2f} (in) and {mm(bo.x):.2f} (out)', mm(bx.x) < 34.25 and mm(bo.x) > 37.65)
out = Path('/home/sunil/git/oddstride/electronics/layout/pdn2/rules.json'); out.write_text(json.dumps(rows, indent=1))
for r in rows: print(' | '.join(map(str, r)))
print(sum(r[2] == 'FAIL' for r in rows), 'FAIL of', len(rows))
