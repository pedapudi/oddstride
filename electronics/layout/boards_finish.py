#!/usr/bin/env python3
"""Readiness should-fix edits on the routed pdn2, logic and breakout6 boards (2026-12-08).

Each edit is the smallest change that clears one item of reviews/readiness/REPORT.md. It runs on a work copy
(tools/out/<board>/finish-work/), refills the zones and runs KiCad DRC with schematic parity. --adopt copies the
work board over the committed one when DRC is 0 errors, 0 unconnected, 0 parity, keeps the previous board in
tools/out/<board>/superseded/before-<edit>/, copies any changed footprint into tools/out/<board>/lib.pretty, and
refreshes the manifest input hashes.

usage (from electronics/): tools/.venv/bin/python layout/boards_finish.py <edit> [--adopt]
edits: see EDITS at the end of the file.
"""
import csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, dump, electrical_pad
from gen import schematic

mm, nm = pcb.ToMM, pcb.FromMM
SRC = {'pdn2': E / 'pdn2', 'logic': E / 'logic', 'breakout6': E / 'pdn' / 'breakout6'}


def v(x, y): return pcb.VECTOR2I(nm(x), nm(y))


def work(board):
    out = E / 'tools/out' / board; w = out / 'finish-work'; w.mkdir(exist_ok=True)
    for f in [f'{board}.kicad_pcb', f'{board}.kicad_pro', f'{board}.kicad_dru', 'fp-lib-table', *[p.name for p in out.glob('*.kicad_sch')]]:
        if (out / f).exists(): shutil.copy2(out / f, w / f)
    shutil.copytree(out / 'lib.pretty', w / 'lib.pretty', dirs_exist_ok=True)
    for f in (SRC[board] / 'lib.pretty').glob('*.kicad_mod'): shutil.copy2(f, w / 'lib.pretty' / f.name)
    return w / f'{board}.kicad_pcb'


def drc(path):
    rep = path.parent / 'drc.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--all-track-errors',
                    '--severity-all', '-o', str(rep), str(path)], check=True, capture_output=True)
    d = json.loads(rep.read_text())
    return (sum(x['severity'] == 'error' for x in d['violations']), len(d['unconnected_items']),
            len(d['schematic_parity']), sum(x['severity'] == 'warning' for x in d['violations'])), d


def save(b, path, refill=True, regenerate=None):
    if refill: pcb.ZONE_FILLER(b).Fill(b.Zones())
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    if regenerate is not None: schematic(regenerate)
    s, d = drc(path)
    print(f'{path.parent.parent.name} work board: errors %d, unconnected %d, parity %d, warnings %d' % s)
    for x in d['violations']:
        if x['severity'] == 'error': print('  ', x['type'], x['description'], [i['description'] for i in x['items']][:2])
    return s


def adopt(board, tag):
    out = E / 'tools/out' / board; w = out / 'finish-work'
    s, _ = drc(w / f'{board}.kicad_pcb')
    if s[:3] != (0, 0, 0): raise SystemExit(f'{board} not adopted: DRC {s}')
    keep = out / 'superseded' / f'before-{tag}'; keep.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out / f'{board}.kicad_pcb', keep / f'{board}.kicad_pcb')
    shutil.copy2(w / f'{board}.kicad_pcb', out / f'{board}.kicad_pcb')
    for f in [*w.glob('*.kicad_sch'), *(w / n for n in ('schematic.net', 'schematic-check.json', 'nc-map.json', 'positions.csv'))]:
        if f.exists() and (not (out / f.name).exists() or (out / f.name).read_bytes() != f.read_bytes()):
            if (out / f.name).exists(): shutil.copy2(out / f.name, keep / f.name)
            shutil.copy2(f, out / f.name)
    for f in (SRC[board] / 'lib.pretty').glob('*.kicad_mod'):
        o = out / 'lib.pretty' / f.name
        if not o.exists() or o.read_bytes() != f.read_bytes():
            if o.exists(): shutil.copy2(o, keep / f.name)
            shutil.copy2(f, o)
    c = Contract(SRC[board]); m = json.loads(c.manifest.read_text()); m.update(inputs=c.input_hashes()); dump(c.manifest, m)
    print(f'{board}: adopted ({tag}); DRC errors %d, unconnected %d, parity %d, warnings %d' % s)


def rcsv(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def wcsv(path, rows, fields):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def add_parts(board, parts, pins, places, layout_positions=None):
    """Add parts to the contract (parts.csv, netlist.csv, positions), regenerate the schematic into the work folder
    and place the new footprints on the work board; every footprint gets its schematic path and pad nets from the
    regenerated contract, as gen.py assigns them. Rerunnable: rows of the same refs are replaced."""
    src = SRC[board]; new = {p['ref'] for p in parts}
    rows = rcsv(src / 'parts.csv'); wcsv(src / 'parts.csv', [r for r in rows if r['ref'] not in new] + parts, list(rows[0]))
    rows = rcsv(src / 'netlist.csv')
    wcsv(src / 'netlist.csv', [r for r in rows if r['ref'] not in new] + [dict(ref=r, pad=p, pin_name=n, net=s) for r, p, n, s in pins], list(rows[0]))
    path = work(board); w = path.parent
    for pp in [E / 'tools/out' / board / 'positions.csv', *([layout_positions] if layout_positions else [])]:
        rows = [r for r in rcsv(pp) if r['ref'] not in new] + [dict(ref=r, x=x, y=y, rotation=a, side='top') for r, x, y, a in places]
        wcsv(pp if pp != E / 'tools/out' / board / 'positions.csv' else w / 'positions.csv', rows, ['ref', 'x', 'y', 'rotation', 'side'])
    c = Contract(src); c.out = w
    loaded = {ref: c.footprint(c.byref[ref]) for ref, *_ in places}   # before the schematic pass: pcbnew's loader can fail after many loads
    root, meta = schematic(c)
    b = pcb.LoadBoard(str(path))
    old = {fp.GetReference(): fp for fp in b.GetFootprints() if fp.GetReference() in new}
    for ref, x, y, rot in places:
        f = loaded[ref]
        if ref in old:
            f.SetPath(old[ref].GetPath())
            for m in old[ref].Models(): f.Models().append(m)
        b.Add(f)
        f.SetPosition(v(x, y)); f.SetOrientationDegrees(rot)
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
        if c.byref[ref]['populate'] == '0': f.SetAttributes(f.GetAttributes() | pcb.FP_DNP)
    for fp in old.values(): b.Remove(fp)   # after the new ones are in (as rgy_land.py); removing first upset pcbnew's wrappers
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref not in c.byref: continue
        m = meta[ref]; f.SetPath(pcb.KIID_PATH('/' + root + '/' + m['sheet'] + '/' + m['uuid']))
        counts = {}
        for p in f.Pads(): counts[p.GetNumber()] = counts.get(p.GetNumber(), 0) + 1
        seen = {}
        for p in f.Pads():
            if not electrical_pad(p): continue
            row = c.pins[ref, p.GetNumber()]; net = row['net']
            if not net:
                k = p.GetNumber(); seen[k] = seen.get(k, 0) + 1
                net = c.nc_names[(ref, k)] + (f'_{seen[k]}' if counts[k] > 1 else '')
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net))
            if p.GetNetname() != net: p.SetNet(b.FindNet(net))
            p.SetPinFunction(row['pin_name'])
    return b, path


def track(b, net, pts, w=0.2, layer=None):
    for a, c in zip(pts, pts[1:]):
        t = pcb.PCB_TRACK(b); t.SetStart(v(*a)); t.SetEnd(v(*c)); t.SetWidth(nm(w)); t.SetLayer(layer or pcb.F_Cu)
        t.SetNet(b.FindNet(net)); b.Add(t)


def silk(b, text, x, y, h=0.8, layer=None, angle=0):
    t = pcb.PCB_TEXT(b); t.SetText(text); t.SetPosition(v(x, y)); t.SetLayer(layer or pcb.F_SilkS)
    t.SetTextSize(pcb.VECTOR2I(nm(h), nm(h))); t.SetTextThickness(nm(0.15)); t.SetTextAngleDegrees(angle); b.Add(t)
    return t


# ---------------------------------------------------------------- item 2: XT30(2+2) signal holes
# Amass XT30PW(2+2)-M (LCSC C19268030) p.3, installation: signal pins 0.60 x 0.60 mm square, diagonal 0.85 mm. The maker
# gives no hole for them. A 0.9 mm drill finishes at 0.82 mm at JLC's -0.08 mm plated-hole tolerance, under the
# diagonal; 1.0 mm finishes at 0.92 mm or more. The pad grows from 1.42 to 1.52 mm so the copper ring stays 0.26 mm,
# over the 0.254 mm the board checks ask for 2 oz and plated part holes (tools/check.py, pdn2 verify LAY-3).
XT30_FP = 'XT30PW-2P2-M'; XT30_DRILL, XT30_PAD = 1.0, 1.52


def xt30_footprint():
    for d in (E / 'pdn2/lib.pretty', E / 'pdn/breakout6/lib.pretty'):
        f = d / f'{XT30_FP}.kicad_mod'; t = f.read_text()
        if '(size 1.42 1.42) (drill 0.9)' in t:
            t = t.replace('(size 1.42 1.42) (drill 0.9)', f'(size {XT30_PAD} {XT30_PAD}) (drill {XT30_DRILL})')
            t = t.replace('signal holes 0.6 square', 'signal pins 0.6 square (holes 1.0, pads 1.52: the pin diagonal is 0.85)')
            f.write_text(t)
        assert t.count(f'(size {XT30_PAD} {XT30_PAD}) (drill {XT30_DRILL})') == 2, f


def xt30_holes(board):
    xt30_footprint()
    path = work(board); b = pcb.LoadBoard(str(path)); n = 0
    for fp in b.GetFootprints():
        if str(fp.GetFPID().GetLibItemName()) != XT30_FP: continue
        for p in fp.Pads():
            if p.GetNumber() in ('3', '4'):
                if abs(mm(p.GetDrillSize().x) - XT30_DRILL) < 1e-6: continue   # already done
                assert abs(mm(p.GetDrillSize().x) - .9) < 1e-6 and abs(mm(p.GetSize().x) - 1.42) < 1e-6, (fp.GetReference(), p.GetNumber())
                p.SetDrillSize(pcb.VECTOR2I(nm(XT30_DRILL), nm(XT30_DRILL))); p.SetSize(pcb.VECTOR2I(nm(XT30_PAD), nm(XT30_PAD))); n += 1
    print(f'{board}: {n} signal pads set to {XT30_DRILL} mm drill, {XT30_PAD} mm pad')
    return save(b, path)


# ---------------------------------------------------------------- item 3: pdn2 test pads on BUCK_EN and OVP_INP
# The two logic nodes that decide whether the buck and the output switch are on (REPORT.md pdn2 should-fix). Stock
# 1.5 mm test pads like TP_12V_LOGIC, not fitted by JLC. Places from a free-space search: outside every courtyard
# (the pad's own is 1.25 mm), 0.35 mm from other-net copper, in the F.Cu ground pour, with a straight F.Cu link.
#   TP_BUCK_EN  (9.6, 38.3): north-east of R_BUCK_EN_PD, linked to its pad 1 (BUCK_EN, the enable divider node).
#   TP_OVP_INP  (61.0, 36.0): north of the OVP_INP track west of U_OV_CMP, linked straight down to it.
TP = dict(value='test pad', mpn='', lcsc='', footprint='TestPoint:TestPoint_Pad_D1.5mm', subsystem='POWER', populate='0',
          notes='Bring-up probe pad (readiness review)', **{'class': 'none'})


def pdn2_testpads(board):
    parts = [dict(TP, ref='TP_BUCK_EN'), dict(TP, ref='TP_OVP_INP')]
    pins = [('TP_BUCK_EN', '1', '1', 'BUCK_EN'), ('TP_OVP_INP', '1', '1', 'OVP_INP')]
    places = [('TP_BUCK_EN', 9.6, 38.3, 0.0), ('TP_OVP_INP', 61.0, 36.0, 0.0)]
    b, path = add_parts(board, parts, pins, places, HERE / 'pdn2/positions.csv')
    track(b, 'BUCK_EN', [(9.6, 38.3), (8.9, 40.25)])   # ends inside pad 1, east of the H_MOUNT_4 keepout square (x 8.6)
    track(b, 'OVP_INP', [(61.0, 36.0), (61.0, 36.8)])
    silk(b, 'EN', 11.25, 38.3); silk(b, 'INP', 61.0, 34.45)
    return save(b, path)


# ---------------------------------------------------------------- item 3: 12V EXT polarity
# Amass's XT30PW-F drawing (V1.2) marks no polarity. LCSC's listing photos of C2913282 show + and - moulded on the
# PCB-side face of the flange (the face the pegs leave; Amass's 3D view shows the top face blank). Seen from the
# board's top with the mating face toward -y, the + is at the +x contact. KiCad's AMASS_XT30PW-F marks + at the
# same contact. The board had +12V_EXT on the -x contact. 12V EXT feeds third-party leads wired to the moulded
# marks, so J_PDN_EXT_XT30 takes XT30PW-F_EXT, whose pad 1 is the +x contact. The +12V_EXT pour on F.Cu covers both
# contacts, so the refill joins the +x pad and clears the -x pad, which joins the ground planes through its barrel:
# no track or zone outline changes. The umbilical keeps XT30PW-F: both its ends are mirrored the same way (the
# logic board's XT30PW-M), so a straight lead still joins +12V_LOGIC to +12V_LOGIC.
def pdn2_ext_polarity(board):
    """In place: the placed footprint takes XT30PW-F_EXT's pad places, pad shapes and +/- legend (check_footprints.py
    compares every placed instance with its library file). Replacing the footprint object upset pcbnew's wrappers."""
    src = SRC[board]; rows = rcsv(src / 'parts.csv')
    for r in rows:
        if r['ref'] == 'J_PDN_EXT_XT30': r['footprint'] = 'board:XT30PW-F_EXT'
    wcsv(src / 'parts.csv', rows, list(rows[0]))
    path = work(board); c = Contract(src); c.out = path.parent
    schematic(c)
    b = pcb.LoadBoard(str(path))
    f = next(x for x in b.GetFootprints() if x.GetReference() == 'J_PDN_EXT_XT30')
    lib = pcb.FootprintLoad(str(src / 'lib.pretty'), 'XT30PW-F_EXT')
    want = {p.GetNumber(): p for p in lib.Pads() if p.GetNumber() in ('1', '2')}
    for pd in f.Pads():
        if pd.GetNumber() in want:
            w = want[pd.GetNumber()]
            pd.SetFPRelativePosition(w.GetFPRelativePosition()); pd.SetShape(w.GetShape()); pd.SetSize(w.GetSize())
    for g in f.GraphicalItems():
        if g.GetClass() == 'PCB_TEXT' and g.GetText() in ('+', '-'):
            g.SetFPRelativePosition(v(2.5 if g.GetText() == '+' else -2.5, 3.25))
    f.SetFPID(pcb.LIB_ID('board', 'XT30PW-F_EXT'))
    for pd in f.Pads(): print('  J_PDN_EXT_XT30 pad', pd.GetNumber(), pd.GetNetname(), round(mm(pd.GetPosition().x), 3), round(mm(pd.GetPosition().y), 3))
    return save(b, path)


# ---------------------------------------------------------------- item 5: breakout6 link-post polarity
# The three link posts are 15 mm exposed rings on one line (x 12.6). A reversed lug puts -58.8 V on six motor ports.
# Each label sits 8.4 mm from its post centre, in the free band toward its neighbour, 1.2 mm text so its edge stays
# 0.3 mm outside the 7.5 mm ring. The two ground labels share the band between the two ground posts; the band
# between P_IN_MINUS and P_IN_PLUS holds only + VBUS, next to P_IN_PLUS, so no band mixes polarities.
def breakout6_post_silk(board):
    b = pcb.LoadBoard(str(work(board)))
    for text, ref, dy in (('+ VBUS', 'P_IN_PLUS', -8.4), ('- GND', 'P_IN_MINUS', -8.4), ('- GND', 'P_IN_MINUS_2', 8.4)):
        f = b.FindFootprintByReference(ref); x, y = mm(f.GetPosition().x), mm(f.GetPosition().y)
        silk(b, text, x, y + dy, h=1.2); print(f'  {text!r} at ({x}, {y + dy:.1f}) for {ref}')
    return save(b, E / 'tools/out' / board / 'finish-work' / f'{board}.kicad_pcb')


# ---------------------------------------------------------------- item 4: TPS25810 exposed-pad paste
# Thermal pad 1.6 x 2.6 mm with six 0.3 mm vias at x +-0.5, y -1/0/+1, open on both sides. The old six paste
# windows covered four via holes, and TI asks for vias under paste to be filled, plugged or tented (SLVSCR1C
# p.37 note 5); TI's p.38 stencil covers the corner vias on that assumption. This board has no filled vias, so the
# paste moves between the vias: a 0.5 mm column on x = 0 and four 0.5 mm squares at x +-0.5, y +-0.5. Every
# window edge stays 0.25 mm from a via centre (0.10 mm from the hole edge). 2.25 mm2, 54 % of the pad.
RVC_PASTE = [(0, 0, 0.5, 2.5), (-0.5, -0.5, 0.5, 0.5), (0.5, -0.5, 0.5, 0.5), (-0.5, 0.5, 0.5, 0.5), (0.5, 0.5, 0.5, 0.5)]
RVC_LIB = SRC['logic'] / 'lib.pretty' / 'WQFN-20_RVC0020A_3x4mm_P0.5mm.kicad_mod'


def rvc_lib_text():
    import re
    t = RVC_LIB.read_text()
    t = re.sub(r'  \(pad "21" smd rect \(at [-0-9. ]+\) \(size 0.65 0.7\) \(layers "F.Paste"\)\)\n', '', t)
    new = ''.join(f'  (pad "21" smd rect (at {x:g} {y:g}) (size {w:g} {h:g}) (layers "F.Paste"))\n' for x, y, w, h in RVC_PASTE)
    anchor = '  (pad "21" thru_hole circle (at -0.5000 -1.0000)'
    return t if '(size 2.5' in t or '(size 0.5 2.5)' in t else t.replace(anchor, new + anchor, 1)


def logic_rvc_paste(board):
    """Text edit of the three placed footprints (pcbnew's wrapper failed intermittently on this board). Paste is not
    copper, so no refill is needed; DRC runs on the result."""
    import re
    RVC_LIB.write_text(rvc_lib_text())
    path = work(board); s = path.read_text()
    for ref in ('U_USBC_PORT_1', 'U_USBC_PORT_2', 'U_USBC_UP_CC'):   # the three RVC0020A parts (parts.csv)
        a = s.index(f'(property "Reference" "{ref}"'); a = s.rindex('\n\t(footprint ', 0, a); e = s.index('\n\t(footprint ', a + 1)
        blk = s[a:e]
        pads = list(re.finditer(r'\t\t\(pad "" smd rect\n\t\t\t\(at ([-0-9.]+) ([-0-9.]+)( [-0-9.]+)?\)\n\t\t\t\(size 0\.65 0\.7\)\n\t\t\t\(layers "F\.Paste"\)\n.*?\n\t\t\)\n', blk, re.S))
        assert len(pads) == 6, (ref, len(pads))
        out, last = [], 0
        for k, m in enumerate(pads):
            out.append(blk[last:m.start()]); last = m.end()
            if k < len(RVC_PASTE):
                x, y, w, h = RVC_PASTE[k]; g = m.group(0)
                g = g.replace(f'(at {m[1]} {m[2]}{m[3] or ""})', f'(at {x:g} {y:g}{m[3] or ""})', 1).replace('(size 0.65 0.7)', f'(size {w:g} {h:g})', 1)
                out.append(g)
        out.append(blk[last:]); s = s[:a] + ''.join(out) + s[e:]
        print('  ', ref, '6 -> 5 paste windows')
    path.write_text(s)
    st, d = drc(path)
    print(f'{board} work board: errors %d, unconnected %d, parity %d, warnings %d' % st)
    return st


# ---------------------------------------------------------------- item 4: CAN pogo contacts (MCU-PINS S1)
# Seeed's module PCB puts TP19 (CANH) and TP20 (CANL) at (-9.248, -4.276) and (-9.248, -5.778) in the XIAO frame (a
# translation: the six centred pogos land on their pads to 0.001 mm), 2.032 x 1.016 mm, long along x. Three limits:
# - each contact inside its pad, as far from the pad edge as possible (the module floats in its socket);
# - pogo centres 2.35 mm apart (2.1 mm carrier pads, 0.25 mm gap);
# - the CANL pogo base (courtyard r 1.0) clear of the socket-row courtyard corner (-9.1, -6.35).
# The symmetric pair (0.308 mm) puts CANL's base 0.08 mm into the socket row. The best placement inside all three
# keeps 0.279 mm on every edge (CANH 0.281 end, 0.279 side; CANL 0.281 end, 0.406 side); CANL was 0.214 mm.
CAN_POGO = {'CANH': (-8.513, -4.047), 'CANL': (-9.983, -5.880)}


def logic_can_pogo(board):
    path = work(board); b = pcb.LoadBoard(str(path))
    for n in range(1, 5):
        u = b.FindFootprintByReference(f'U_XIAO_{n}').GetPosition()
        for s, (dx, dy) in CAN_POGO.items():
            f = b.FindFootprintByReference(f'POGO_XIAO{n}_{s}'); old = f.Pads()[0].GetPosition(); new = u + v(dx, dy)
            moved = 0
            for tr in b.GetTracks():
                if tr.GetClass() != 'PCB_TRACK' or tr.GetNetCode() != f.Pads()[0].GetNetCode(): continue
                if mm((tr.GetStart() - old).EuclideanNorm()) < 0.005: tr.SetStart(new); moved += 1
                if mm((tr.GetEnd() - old).EuclideanNorm()) < 0.005: tr.SetEnd(new); moved += 1
            f.SetPosition(new)
            print(f'  POGO_XIAO{n}_{s}: ({mm(old.x):.3f}, {mm(old.y):.3f}) -> ({mm(new.x):.3f}, {mm(new.y):.3f}), {moved} track end')
    return save(b, path)


# ---------------------------------------------------------------- item 4: west USB-C plug relief
# HRO TYPE-C-31-M-12 recommended layout (LCSC C165948 sheet): the PCB edge is 5.79 mm from the 0.60 mm locating holes
# toward the mouth, i.e. footprint y = -2.6 + 5.79 = 3.19, so the body front (y 3.65) stands 0.46 mm past the edge and
# the lower half of the plug overmould has no board in front of it. The three west receptacles (x 4.6, rotation 270)
# put that edge at x 1.41; the board edge is x 0, a 1.41 mm lip under the overmould. Moving the receptacles drags
# ~100 track ends, ~600 zone corners and neighbouring parts' pad-connection zones on this dense board. The edge moves
# instead: a notch to x 1.41 in front of each receptacle, 12.4 mm wide for the plug overmould (USB Type-C plug
# overmould at most 12.35 mm wide), inner corners r 0.5 mm for the router. The six +5V_USBC_BANK2 stitching vias that
# sat in the notch area move east to x 2.05 on their own lines, inside the same pour, clear of the shell pads.
USBC_WEST = {'J_USBC_UPSTREAM_DATA': 36.0, 'J_USBC_DATA_15W_2': 54.0, 'J_USBC_DATA_15W_1': 72.0}
NOTCH_X, NOTCH_W, NOTCH_R, VIA_X = 1.41, 12.4, 0.5, 2.05


def logic_usbc_relief(board):
    path = work(board); b = pcb.LoadBoard(str(path))
    west = [d for d in b.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts and d.GetShape() == pcb.SHAPE_T_SEGMENT
            and d.GetStart().x == 0 and d.GetEnd().x == 0]
    assert len(west) == 1; w = west[0]; y_hi, y_lo = mm(w.GetStart().y), mm(w.GetEnd().y)   # (0,109) -> (0,3)
    b.Remove(w)

    def seg(a, c):
        s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_SEGMENT); s.SetLayer(pcb.Edge_Cuts); s.SetWidth(w.GetWidth())
        s.SetStart(v(*a)); s.SetEnd(v(*c)); b.Add(s)

    def arc(a, m, c):
        s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_ARC); s.SetLayer(pcb.Edge_Cuts); s.SetWidth(w.GetWidth())
        s.SetArcGeometry(v(*a), v(*m), v(*c)); b.Add(s)

    y = y_hi; k45 = NOTCH_R * (1 - 0.5 ** 0.5)
    for c in sorted(USBC_WEST.values(), reverse=True):
        y1, y0 = c + NOTCH_W / 2, c - NOTCH_W / 2          # walking toward smaller y, as the old line did
        seg((0, y), (0, y1)); seg((0, y1), (NOTCH_X - NOTCH_R, y1))
        arc((NOTCH_X - NOTCH_R, y1), (NOTCH_X - k45, y1 - k45), (NOTCH_X, y1 - NOTCH_R))
        seg((NOTCH_X, y1 - NOTCH_R), (NOTCH_X, y0 + NOTCH_R))
        arc((NOTCH_X, y0 + NOTCH_R), (NOTCH_X - k45, y0 + k45), (NOTCH_X - NOTCH_R, y0))
        seg((NOTCH_X - NOTCH_R, y0), (0, y0)); y = y0
    seg((0, y), (0, y_lo))
    moved = 0
    for tr in b.GetTracks():
        if tr.GetClass() == 'PCB_VIA' and tr.GetNetname() == '+5V_USBC_BANK2' and mm(tr.GetPosition().x) < VIA_X:
            tr.SetPosition(v(VIA_X, mm(tr.GetPosition().y))); moved += 1
    vias = sorted((tr for tr in b.GetTracks() if tr.GetClass() == 'PCB_VIA' and tr.GetNetname() == '+5V_USBC_BANK2'
                   and abs(mm(tr.GetPosition().x) - VIA_X) < 1e-6), key=lambda q: mm(q.GetPosition().y))
    for a, c in zip(vias, vias[1:]):                       # two that met keep 0.71 mm (0.41 mm between 0.3 mm holes)
        if mm(c.GetPosition().y) - mm(a.GetPosition().y) < 0.71: a.SetPosition(v(VIA_X, mm(c.GetPosition().y) - 0.71))
    print(f'  three notches to x {NOTCH_X}, {NOTCH_W} mm wide; {moved} bank-2 vias to x {VIA_X}')
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    return path


def refill(path):
    """Zone refill in a fresh process: pcbnew's filler misses items moved earlier in the same process."""
    code = ('import sys; sys.path.insert(0, %r); sys.argv = ["x"]; import boards_finish as bf, pcbnew as k; '
            'b = k.LoadBoard(%r); b.BuildConnectivity(); bf.save(b, bf.Path(%r))') % (str(HERE), str(path), str(path))
    subprocess.run([sys.executable, '-c', code], check=True)


# ---------------------------------------------------------------- item 4: J_USBC_SUP unfitted (coordinator, after S1)
# No standard plug can mate with J_USBC_SUP, and the supervisor is flashed through its module's own USB-C from USB 1
# or USB 2. Q_SUP_USB_DM/DP sit only between hub 2 port 2 and that receptacle. All three become populate 0; their
# footprints and copper stay for a later layout. No copper changes, so no refill.
SUP_UNFIT = ('J_USBC_SUP', 'Q_SUP_USB_DM', 'Q_SUP_USB_DP')


def logic_sup_unfit(board):
    src = SRC[board]; rows = rcsv(src / 'parts.csv')
    for r in rows:
        if r['ref'] in SUP_UNFIT: r['populate'] = '0'
    wcsv(src / 'parts.csv', rows, list(rows[0]))
    path = work(board); c = Contract(src); c.out = path.parent; schematic(c)
    b = pcb.LoadBoard(str(path))
    for ref in SUP_UNFIT:
        f = b.FindFootprintByReference(ref); f.SetAttributes(f.GetAttributes() | pcb.FP_DNP); print('  ', ref, 'DNP')
    return save(b, path, refill=False)


# ---------------------------------------------------------------- logic buck loops (coordinator, after check.py)
# RT6243B layout guide (Richtek DS6243B): CBOOT as close to the IC as possible; R1/R2 very close to the FB pin. The two
# banks share the IC and input-capacitor placement, and each already has one arrangement that meets the guide.
# Bank 1 boot capacitor: bank 2's, translated by the IC offset. BOOT (pin 1) is on the IC's south row, so the capacitor
# sits south of C_BUCK5_B1_IN_HF on F.Cu, joined to pin 1 by bank 2's 0.16 mm track and to SW by bank 2's finger
# zone; the In3 route and its two vias go. Bank 1's winding is turned the other way (SW pad north, +5V_SYS south),
# so C_BUCK5_B1_OUT1 moves 2.44 mm south with its +5V_SYS via and bar and gains a GND via beside its ground pad (the
# finger separates that pad from the IC's ground copper), and the GND via in the finger's path moves to bank 2's
# position for it.
# Bank 2 feedback divider: bank 1's, where FB_TOP sits beside the feed-forward capacitor. R_BUCK5_B2_FB_TOP moves from
# beside TP_5V_BANK2 into the +12V pour east of C_BUCK5_B2_FF, its FB_DIV pad joined to C_BUCK5_B2_FF.2 on F.Cu and
# its +5V pad to the In3 +5V_USBC_BANK2 plane by one via; the 18 mm In3 FB_DIV route and its two vias go. The two
# +12V stitching vias under the new pads move clear of them.
B1_OFF = (2.5, 17.7)                                   # U_BUCK_5V_BANK1 - U_BUCK_5V_BANK2


def logic_buck_loops(board):
    path = work(board); b = pcb.LoadBoard(str(path))
    P = lambda x, y: v(x, y)
    def at(item, x, y, tol=0.01): return abs(mm(item.GetPosition().x) - x) < tol and abs(mm(item.GetPosition().y) - y) < tol
    def via(net, x, y):
        t = pcb.PCB_VIA(b); t.SetPosition(P(x, y)); t.SetWidth(nm(0.6)); t.SetDrill(nm(0.3)); t.SetNet(b.FindNet(net)); b.Add(t)
    tracks = list(b.GetTracks())
    # bank 1 boot capacitor
    for t in tracks:
        if t.GetNetname() == 'BUCK5_B1_BOOT': b.Remove(t)
    for t in tracks:
        if t.GetNetname() == 'BUCK5_B2_BOOT':
            s, e = t.GetStart(), t.GetEnd()
            track(b, 'BUCK5_B1_BOOT', [(mm(s.x) + B1_OFF[0], mm(s.y) + B1_OFF[1]), (mm(e.x) + B1_OFF[0], mm(e.y) + B1_OFF[1])], 0.16)
    c2 = b.FindFootprintByReference('C_BUCK5_B2_BOOT'); c1 = b.FindFootprintByReference('C_BUCK5_B1_BOOT')
    c1.SetPosition(c2.GetPosition() + P(*B1_OFF)); c1.SetOrientation(c2.GetOrientation())
    z2 = [z for z in b.Zones() if z.GetNetname() == 'BUCK5_B2_SW' and z.GetAssignedPriority() == 247]
    z1 = [z for z in b.Zones() if z.GetNetname() == 'BUCK5_B1_SW' and z.GetAssignedPriority() == 247]
    assert len(z1) == len(z2) == 1
    o2, o1 = z2[0].Outline(), z1[0].Outline(); assert o1.TotalVertices() == o2.TotalVertices()
    for i in range(o2.TotalVertices()): o1.SetVertex(i, o2.CVertex(i) + P(*B1_OFF))
    for t in tracks:
        if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'LOGIC_GND' and at(t, 25.5, 102.76): t.SetPosition(P(25.1, 101.85))
    dy = 2.44
    out1 = b.FindFootprintByReference('C_BUCK5_B1_OUT1'); out1.Move(P(0, dy))
    for t in tracks:
        if t.GetClass() == 'PCB_VIA' and t.GetNetname() == '+5V_SYS' and at(t, 24.9, 103.8): t.Move(P(0, dy))
    bar = [z for z in b.Zones() if z.GetNetname() == '+5V_SYS' and z.GetAssignedPriority() == 160 and z.GetFirstLayer() == pcb.F_Cu
           and abs(mm(z.GetBoundingBox().GetCenter().y) - 103.8) < 0.2]
    assert len(bar) == 1; bar[0].Move(P(0, dy))
    via('LOGIC_GND', 24.95, 104.4)                     # OUT1's ground pad: the finger now separates it from the IC's
    g = [z for z in b.Zones() if z.GetNetname() == 'LOGIC_GND' and z.GetAssignedPriority() == 111 and z.GetFirstLayer() == pcb.F_Cu
         and abs(mm(z.GetBoundingBox().GetCenter().y) - 100.5) < 0.3]
    assert len(g) == 1                                 # the pocket between the finger and the SW pour is ground, as in bank 2
    g = g[0].Duplicate(); g.SetAssignedPriority(200); o = g.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in ((24.5, 100.2), (27.2, 100.2), (27.2, 102.6), (24.5, 102.6)): o.Append(nm(x), nm(y))
    b.Add(g)
    # bank 2 feedback divider
    for t in tracks:
        if t.GetNetname() != 'BUCK5_B2_FB_DIV': continue
        if t.GetClass() == 'PCB_VIA' or t.GetLayer() != pcb.F_Cu or any(abs(mm(p.x) - 15.1) < 0.01 or abs(mm(p.x) - 11.52) < 0.01
                                                                       for p in (t.GetStart(), t.GetEnd())):
            b.Remove(t)
    top = b.FindFootprintByReference('R_BUCK5_B2_FB_TOP'); top.SetPosition(P(15.9, 75.6)); top.SetOrientationDegrees(90)
    track(b, 'BUCK5_B2_FB_DIV', [(15.9, 74.825), (14.36, 74.49)], 0.16)
    for t in tracks:
        if t.GetClass() == 'PCB_VIA' and t.GetNetname() == '+12V_LOGIC':
            if at(t, 15.66, 74.92): t.SetPosition(P(16.95, 74.45))
            elif at(t, 16.33, 76.0): t.SetPosition(P(16.6, 72.95))
    via('+5V_USBC_BANK2', 16.85, 76.0)
    tmpl = [z for z in b.Zones() if z.GetNetname() == '+5V_USBC_BANK2' and z.GetAssignedPriority() == 241 and z.GetFirstLayer() == pcb.F_Cu
            and abs(mm(z.GetBoundingBox().GetCenter().x) - 12.05) < 0.2]
    assert len(tmpl) == 1
    z = tmpl[0].Duplicate(); z.SetAssignedPriority(300); o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in ((16.1, 75.85), (16.95, 75.85), (16.95, 76.2), (16.1, 76.2)): o.Append(nm(x), nm(y))
    b.Add(z)
    for r in ('C_BUCK5_B1_BOOT', 'C_BUCK5_B1_OUT1', 'R_BUCK5_B2_FB_TOP'):
        f = b.FindFootprintByReference(r); print(f'  {r}: ({mm(f.GetPosition().x):.2f}, {mm(f.GetPosition().y):.2f}) {f.GetOrientationDegrees():.0f}')
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    return path


# ---------------------------------------------------------------- logic USB-C port 1 on bank 2 (owner, 2026-12-09, L79)
# Port 1's TPS25810 input moves from +5V_SYS (bank 1) to +5V_USBC_BANK2 (bank 2), whose 47k/6.2k 0.1 % divider sets
# 5.074-5.223 V: 65 mV over 4.75 V at the receptacle at 3 A, where bank 1 left 8 mV (reviews/precision-adversarial,
# finding 3). Port 1 already sits inside bank 2's In3 plane, beside bank 2's buck; its +5V_SYS copper was an island
# cut out of that plane, fed from bank 1's B.Cu pour by one bottom strip. So the island's zones and vias change net,
# the In3 island goes and the bank-2 plane loses the notch it was cut around, and the bottom strip becomes bank 2 and
# stops at x 20.6, where it overlaps bank 2's B.Cu pour north of it, short of bank 1's pour (x 26). Nothing else moves:
# both buck loops, the RT6243B placement and bank 1's copper stay as they are.
PORT1_PADS = [('U_USBC_PORT_1', str(k)) for k in range(2, 9)] + [('C_USBC1_IN', '1'), ('C_USBC1_IN_HF', '1')]
PORT1_AREA = (0.0, 76.0, 14.0, 89.0)                  # the island: x0, y0, x1, y1
BANK2_IN3_PLANE = ((0.35, 95.0), (37.0, 95.0), (37.0, 27.0), (0.35, 27.0))


def logic_port1_bank2(board):
    src = SRC[board]
    path = work(board); c = Contract(src); c.out = path.parent; schematic(c)
    b = pcb.LoadBoard(str(path)); n2 = b.FindNet('+5V_USBC_BANK2')
    for ref, k in PORT1_PADS:
        assert c.pins[ref, k]['net'] == '+5V_USBC_BANK2', (ref, k)
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == k: p.SetNet(n2)
    x0, y0, x1, y1 = PORT1_AREA; moved = 0
    for t in b.GetTracks():
        if t.GetNetname() == '+5V_SYS' and t.GetClass() == 'PCB_VIA' and x0 < mm(t.GetPosition().x) < x1 and y0 < mm(t.GetPosition().y) < y1:
            t.SetNet(n2); moved += 1
    zones = list(b.Zones()); renamed = 0
    for z in zones:
        name = z.GetZoneName()
        if z.GetNetname() != '+5V_SYS' or not name.startswith('+5V_SYS camera 1'): continue
        if z.GetFirstLayer() == pcb.In3_Cu and z.GetAssignedPriority() == 100:
            b.Remove(z); continue                       # the In3 island: bank 2's plane now covers it
        z.SetNet(n2); z.SetZoneName(name.replace('+5V_SYS', '+5V_USBC_BANK2')); renamed += 1
        if name.endswith('bottom feed'):
            o = z.Outline(); pts = [(mm(o.CVertex(i).x), mm(o.CVertex(i).y)) for i in range(o.TotalVertices())]
            keep = [q for q in pts if q[0] <= 20.7]      # drop the east end that reached bank 1's pour
            o.RemoveAllContours(); o.NewOutline()
            for x, y in keep: o.Append(nm(x), nm(y))
            print('  bottom feed east edge', max(x for x, _ in keep))
    plane = [z for z in b.Zones() if z.GetNetname() == '+5V_USBC_BANK2' and z.GetFirstLayer() == pcb.In3_Cu and z.GetAssignedPriority() == 100]
    assert len(plane) == 1
    o = plane[0].Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in BANK2_IN3_PLANE: o.Append(nm(x), nm(y))
    print(f'  {len(PORT1_PADS)} pads, {moved} vias and {renamed} zones to +5V_USBC_BANK2; In3 island removed')
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    return path


# ---------------------------------------------------------------- umbilical polarity (Neon pin review pdn2 E1 / logic E1)
# The 12 V umbilical had + on the contact Amass moulds - beside, at both ends (pdn2 XT30PW-F, logic XT30PW-M), so a
# straight lead worked but carried +12 V on its black wire, the umbilical outlet beside the 12V EXT outlet (same
# female part) had the opposite polarity, and a bench XT30 lead into the logic board reversed its supply. Both ends
# now follow the moulded marks: pdn2's two outlets share one XT30PW-F (+ at +x), logic's inlet XT30PW-M has + at -x.
# pdn2: the +12V_LOGIC pours on F.Cu and B.Cu move east over the new + contact; below the connector they keep the
#   eFuse OUT pins and the four stitching vias. The -x contact, now GND, joins the F/B ground pours and the planes.
# logic: the + contact is now the -x one (x 6.1), right above the +12V_LOGIC band and its vias on F.Cu and B.Cu;
#   a priority-400 +12V_LOGIC patch on each outer layer joins it to that band. The +x contact (x 11.1), now
#   LOGIC_GND, joins the full In1 and In4 ground planes (solid connection, as before).
def swap_pads(f, lib):
    want = {p.GetNumber(): p for p in lib.Pads() if p.GetNumber() in ('1', '2')}
    for pd in f.Pads():
        if pd.GetNumber() in want:
            w = want[pd.GetNumber()]
            pd.SetFPRelativePosition(w.GetFPRelativePosition()); pd.SetShape(w.GetShape()); pd.SetSize(w.GetSize())
    sign = {g.GetText(): g for g in lib.GraphicalItems() if g.GetClass() == 'PCB_TEXT' and g.GetText() in ('+', '-')}
    for g in f.GraphicalItems():
        if g.GetClass() == 'PCB_TEXT' and g.GetText() in sign: g.SetFPRelativePosition(sign[g.GetText()].GetFPRelativePosition())
    for pd in f.Pads(): print(' ', f.GetReference(), 'pad', pd.GetNumber(), pd.GetNetname(), round(mm(pd.GetPosition().x), 3), round(mm(pd.GetPosition().y), 3))


def outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))


def umbilical_polarity(board):
    src = SRC[board]; rows = rcsv(src / 'parts.csv')
    for r in rows:
        if r['footprint'] == 'board:XT30PW-F_EXT': r['footprint'] = 'board:XT30PW-F'
    wcsv(src / 'parts.csv', rows, list(rows[0]))
    path = work(board); c = Contract(src); c.out = path.parent
    schematic(c)
    b = pcb.LoadBoard(str(path))
    if board == 'pdn2':
        lib = pcb.FootprintLoad(str(src / 'lib.pretty'), 'XT30PW-F')
        for ref in ('J_UMBILICAL_PDN', 'J_PDN_EXT_XT30'):
            f = b.FindFootprintByReference(ref); f.SetFPID(pcb.LIB_ID('board', 'XT30PW-F'))
            if ref == 'J_UMBILICAL_PDN': swap_pads(f, lib)
        for z in b.Zones():
            if z.GetNetname() != '+12V_LOGIC' or z.GetIsRuleArea(): continue
            if z.IsOnLayer(pcb.F_Cu):
                # x > 91.2 below y 17.6 stays ground: TP_GND (92.22, 20.2) is an F.Cu pad fed by the ground pour from the north
                outline(z, [(86.6, 12.5), (93.6, 12.5), (93.6, 17.6), (91.2, 17.6), (91.2, 19.95), (97.6, 19.95), (97.6, 25.3),
                            (89.9, 25.3), (89.9, 19.95), (83.8, 19.95), (83.8, 17.6), (86.6, 17.6)])
            else:
                outline(z, [(86.6, 12.5), (93.6, 12.5), (93.6, 18.9), (83.8, 18.9), (83.8, 17.6), (86.6, 17.6)])
    else:
        f = b.FindFootprintByReference('J_UMBILICAL_LOGIC')
        swap_pads(f, pcb.FootprintLoad(str(src / 'lib.pretty'), 'XT30PW-M'))
        model = next(z for z in b.Zones() if z.GetNetname() == '+12V_LOGIC' and z.IsOnLayer(pcb.F_Cu) and not z.GetIsRuleArea())
        for layer in (pcb.F_Cu, pcb.B_Cu):
            z = pcb.ZONE(b); z.SetNet(model.GetNet()); z.SetLayer(layer); z.SetAssignedPriority(400)
            z.SetLocalClearance(model.GetLocalClearance()); z.SetMinThickness(model.GetMinThickness())
            z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(model.GetIslandRemovalMode())
            z.SetZoneName('umbilical +12V'); outline(z, [(0.8, 9.8), (8.6, 9.8), (8.6, 15.8), (0.8, 15.8)]); b.Add(z)
        # A third ground plane for the - contact's return (up to the pdn2 eFuse limit, about 11 A): on In2 it sits at
        # the edge of the LOGIC_GND region to its west; a patch joins it.
        gnd = next(z for z in b.Zones() if z.GetNetname() == 'LOGIC_GND' and z.IsOnLayer(pcb.In2_Cu) and not z.GetIsRuleArea())
        z = pcb.ZONE(b); z.SetNet(gnd.GetNet()); z.SetLayer(pcb.In2_Cu); z.SetAssignedPriority(400)
        z.SetLocalClearance(gnd.GetLocalClearance()); z.SetMinThickness(gnd.GetMinThickness())
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(gnd.GetIslandRemovalMode())
        z.SetZoneName('umbilical GND'); outline(z, [(8.9, 10.4), (13.0, 10.4), (13.0, 14.7), (8.9, 14.7)]); b.Add(z)
    return save(b, path)


def logic_fan_peg_holes(board):
    # Molex SD-47053-001 rev C4 p. 1 specifies a 1.25 ±0.05 mm locator hole.
    path = work(board)
    footprint = 'FanPinHeader_1x04_P2.54mm_Vertical'
    library = pcb.FootprintLoad(str(SRC[board] / 'lib.pretty'), footprint)
    locator, = [p for p in library.Pads() if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH]
    b = pcb.LoadBoard(str(path))
    for ref in ('J_FAN_1', 'J_FAN_2'):
        header = b.FindFootprintByReference(ref)
        assert str(header.GetFPID().GetLibItemName()) == footprint, ref
        pad, = [p for p in header.Pads() if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH]
        pad.SetDrillSize(locator.GetDrillSize())
        pad.SetSize(locator.GetSize())
    return save(b, path)


def pdn2_input_dampers(board):
    path = work(board)
    c = Contract(SRC[board])
    c.out = path.parent
    land = c.footprint(c.byref['R_BUCK_DAMP_1'])
    lands = {p.GetNumber(): p for p in land.Pads()}
    b = pcb.LoadBoard(str(path))
    def outlines(footprint):
        return sorted((g for g in footprint.GraphicalItems() if g.GetClass() == 'PCB_SHAPE'),
                      key=lambda g: (g.GetLayer(), g.GetStartY()))
    reference = outlines(land)
    for ref in ('R_BUCK_DAMP_1', 'R_BUCK_DAMP_2'):
        footprint = b.FindFootprintByReference(ref)
        footprint.SetFPID(pcb.LIB_ID('board', 'WSL2512'))
        footprint.SetValue(c.byref[ref]['value'])
        footprint.SetLibDescription(land.GetLibDescription())
        angle = footprint.GetOrientationDegrees()
        footprint.SetOrientationDegrees(0)
        for pad in footprint.Pads():
            model = lands[pad.GetNumber()]
            pad.SetFPRelativePosition(model.GetFPRelativePosition())
            pad.SetSize(model.GetSize())
            pad.SetShape(model.GetShape())
        for shape, model in zip(outlines(footprint), reference, strict=True):
            assert (shape.GetLayer(), shape.GetShape()) == (model.GetLayer(), model.GetShape()), ref
            shape.SetStart(model.GetStart() + footprint.GetPosition())
            shape.SetEnd(model.GetEnd() + footprint.GetPosition())
        footprint.SetOrientationDegrees(angle)

    # Pad 1 of R_BUCK_DAMP_1 now reaches x=4.51 and y=22.68.
    # Move the 0.35 mm trace west of the pad and bend it below the lower-left corner.
    old_route = [(4.8, 16.55), (4.25, 17.1), (4.25, 22.6), (5.3, 23.65), (6.7, 23.65)]
    new_route = [(4.8, 16.55), (4.05, 17.3), (4.05, 22.85), (4.85, 23.65), (6.7, 23.65)]
    junctions = dict(zip(old_route, new_route))
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK' or t.GetNetname() != 'BUCK_DAMP_A' or t.GetLayer() != pcb.F_Cu:
            continue
        start, end = mm(t.GetStart()), mm(t.GetEnd())
        if start in junctions and end in junctions:
            t.SetStart(v(*junctions[start]))
            t.SetEnd(v(*junctions[end]))
    return save(b, path, regenerate=c)


def pdn2_link_clamp(board):
    ref = 'D_LINK_CLAMP'
    part = dict(ref=ref, value='SM6T12A', mpn='SM6T12A', lcsc='C133698', footprint='board:SMB_ST',
                subsystem='POWER', populate='1', notes='P47 core 5 V link clamp', **{'class': 'Extended'})
    pins = [(ref, '1', 'K', '+5V_LINK'), (ref, '2', 'A', 'GND')]
    b, path = add_parts(board, [part], pins, [(ref, 27.15, 14.95, 0)], HERE / 'pdn2/positions.csv')

    # Branch from the connector stub before its signal via, west of the bus transistors.
    track(b, '+5V_LINK', [(27.2, 6.0), (26.0, 7.2), (24.75, 7.2), (23.85, 8.1),
                          (23.85, 13.76), (25.04, 14.95)], w=0.6)
    # Land immediately in both ground planes. Keep the drills out of the paste opening.
    for x in (28.86, 29.66):
        p = (x, 16.35)
        track(b, 'GND', [(x, 14.95), p], w=0.6)
        ground = pcb.PCB_VIA(b)
        ground.SetPosition(v(*p))
        ground.SetWidth(nm(0.6))
        ground.SetDrill(nm(0.3))
        ground.SetNet(b.FindNet('GND'))
        b.Add(ground)
    return save(b, path)


EDITS = {
    'pdn2-link-clamp': (['pdn2'], pdn2_link_clamp),
    'pdn2-input-dampers': (['pdn2'], pdn2_input_dampers),
    'logic-fan-peg-holes': (['logic'], logic_fan_peg_holes),
    'logic-port1-bank2': (['logic'], lambda bd: refill(logic_port1_bank2(bd))),
    'logic-buck-loops': (['logic'], lambda bd: refill(logic_buck_loops(bd))),
    'logic-sup-unfit': (['logic'], logic_sup_unfit),
    'logic-usbc-relief': (['logic'], lambda bd: refill(logic_usbc_relief(bd))),
    'logic-can-pogo': (['logic'], logic_can_pogo),
    'logic-rvc-paste': (['logic'], logic_rvc_paste),
    'breakout6-post-silk': (['breakout6'], breakout6_post_silk),
    'pdn2-ext-polarity': (['pdn2'], pdn2_ext_polarity),
    'pdn2-testpads': (['pdn2'], pdn2_testpads),
    'xt30-holes': (['pdn2', 'breakout6'], xt30_holes),
    'umbilical-polarity': (['pdn2', 'logic'], umbilical_polarity),
}

if __name__ == '__main__':
    name = sys.argv[1]; boards, fn = EDITS[name]
    for bd in boards:
        adopt(bd, name) if '--adopt' in sys.argv else fn(bd)
