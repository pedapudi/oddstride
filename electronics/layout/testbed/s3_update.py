#!/usr/bin/env python3
"""Test board, P62: bring the routed board up to the S3 stage of the core's precise guards without re-routing the rest.

Starts from the routed board before P62 (tools/out/testbed/superseded/before-p62/testbed.kicad_pcb, main's d758a21),
and from gen.py's board for the current contract (parts, nets and schematic paths):
  1. parts that left (D_TOPB, D_TOPC, R_REF) go; new parts are added; every part takes its schematic path and pad
     nets from the contract; new and moved parts sit where build.py's table puts them;
  2. copper goes where it no longer fits: nets whose pads changed (except the shared rails, which only lose their
     dangling ends), and other-net copper over a new or moved pad;
  3. the ground pours come off while routing (as in build.py, they are added after it), the routing keep-outs go on,
     and Freerouting routes only what is open, keeping the existing tracks;
  4. ground pours back with build.py's stitching grids, fill, silk labels.
usage (from electronics/): tools/.venv/bin/python layout/testbed/s3_update.py
"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
import build as B                                    # noqa: E402
from common import pcb, nm, mm, vec, fill, Contract, pad_shape, render   # noqa: E402
from shapely.geometry import box, LineString, Point   # noqa: E402

BEFORE = B.OUT / 'superseded' / 'before-p62' / 'testbed.kicad_pcb'
SHARED = {'GND', 'VIN_HS', 'VOUT_HS', '+5V_USB', '+3V3', 'BAT_MID_IN', 'MID_IN'}   # rails other sections use too
POURED = set(B.POWER)   # F.Cu pours build.py adds around the routing; ground tracks stay, as in build.py (they tie pour islands)


def geom(t):
    if t.Type() == pcb.PCB_VIA_T: return Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    return LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)


def prune(b, nets):
    """Tracks and vias of nets with an end that touches nothing of their net, removed until none is left."""
    while True:
        gone = 0
        for t in list(b.GetTracks()):
            n = t.GetNetname()
            if n not in nets: continue
            others = [geom(u) for u in b.GetTracks() if u.GetNetname() == n and u is not t]
            others += [pad_shape(q) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == n]
            ends = [Point(mm(t.GetPosition().x), mm(t.GetPosition().y))] if t.Type() == pcb.PCB_VIA_T else \
                   [Point(mm(t.GetStart().x), mm(t.GetStart().y)), Point(mm(t.GetEnd().x), mm(t.GetEnd().y))]
            if t.Type() == pcb.PCB_VIA_T:
                if not any(o.intersects(geom(t)) for o in others): b.RemoveNative(t); gone += 1
            elif any(not any(o.intersects(e.buffer(.01)) for o in others) for e in ends): b.RemoveNative(t); gone += 1
        if not gone: return


def main():
    subprocess.run([sys.executable, str(E / 'tools' / 'gen.py'), str(B.SRC)], check=True, cwd=E / 'tools')
    c = Contract(B.SRC); path = c.pcb
    g = pcb.LoadBoard(str(path)); b = pcb.LoadBoard(str(BEFORE))
    gfp = {f.GetReference(): f for f in g.GetFootprints()}
    old = {}
    for f in b.GetFootprints():
        for q in f.Pads(): old[(f.GetReference(), q.GetNumber())] = q.GetNetname()
    # 1. parts
    swapped = set()
    for f in list(b.GetFootprints()):   # parts that left, or changed footprint (U_REF: LM4040A SOT-23 to REF3425 SOT-23-6)
        r = f.GetReference()
        if r not in gfp: b.RemoveNative(f)
        elif f.GetFPID().GetLibItemName().wx_str() != gfp[r].GetFPID().GetLibItemName().wx_str():
            b.RemoveNative(f); swapped.add(r)
    def net(name):
        n = b.FindNet(name)
        if n is None: n = pcb.NETINFO_ITEM(b, name); b.Add(n)
        return n
    have = {f.GetReference(): f for f in b.GetFootprints()}
    # parts whose site in build.py's table differs from the routed board's
    moved = {r for r, f in have.items() if r in B.P and (abs(mm(f.GetPosition().x) - B.P[r][0]) > 1e-3 or
             abs(mm(f.GetPosition().y) - B.P[r][1]) > 1e-3 or abs((f.GetOrientationDegrees() - B.P[r][2]) % 360) > 1e-3)}
    for ref, gf in gfp.items():
        f = have.get(ref)
        if f is None:
            f = c.footprint(c.byref[ref]); b.Add(f); have[ref] = f
            for q in f.Pads():
                gq = next(p for p in gf.Pads() if p.GetNumber() == q.GetNumber()); q.SetPinFunction(gq.GetPinFunction())
        f.SetPath(gf.GetPath()); f.SetValue(gf.GetValue())
        f.SetAttributes(gf.GetAttributes() & ~pcb.FP_EXCLUDE_FROM_BOM)   # as build.place: gen.py's flags, BOM flag off
        for q in f.Pads():
            gq = [p for p in gf.Pads() if p.GetNumber() == q.GetNumber()]
            if gq: q.SetNet(net(gq[0].GetNetname()))
        if ref in moved or ref in swapped or (ref, next(iter(f.Pads())).GetNumber()) not in old:
            x, y, r = B.P[ref]; f.SetPosition(vec(x, y)); f.SetOrientationDegrees(r)
    new_refs = {r for r in have if (r, next(iter(have[r].Pads())).GetNumber()) not in old} | moved | swapped
    # 2. copper
    members = {}
    for f in b.GetFootprints():
        for q in f.Pads(): members.setdefault(q.GetNetname(), set()).add((f.GetReference(), q.GetNumber()))
    before = {}
    for k, n in old.items(): before.setdefault(n, set()).add(k)
    changed = {n for n, m in members.items() if n and before.get(n) != m}
    rip = changed - SHARED
    for t in list(b.GetTracks()):   # nets that changed, and nets the contract no longer has (rev B's TOP_B, TOP_E, ...)
        if t.GetNetname() in rip or t.GetNetname() not in members: b.RemoveNative(t)
    areas = [(q.GetNetname(), L, pad_shape(q, L).buffer(.25)) for r, f in have.items() for q in f.Pads()
             if r in new_refs or old.get((r, q.GetNumber())) != q.GetNetname()
             for L in (pcb.F_Cu, pcb.B_Cu) if q.IsOnLayer(L)]
    hit = set()
    for t in list(b.GetTracks()):
        gt = geom(t)
        if any(t.GetNetname() != n and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == L) and gt.intersects(a) for n, L, a in areas):
            hit.add(t.GetNetname()); b.RemoveNative(t)
    moved_nets = {q.GetNetname() for r in moved for q in have[r].Pads()}
    prune(b, (changed | hit | moved_nets) - {'GND'})   # copper left hanging where parts were
    print('moved:', sorted(moved))
    print('cut where new pads sit:', sorted(hit))
    print('ripped nets:', sorted(rip))
    # 3. route what is open
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetNetname() == 'GND': b.RemoveNative(z)
    kept = set()
    for t in b.GetTracks():   # the router adds to the routed board; it does not move what is there
        if not t.IsLocked(): t.SetLocked(True); kept.add(t.m_Uuid.AsString())
    B.routing_keepouts(b); fill(b); pcb.SaveBoard(str(path), b)
    work = B.OUT / 'route'; work.mkdir(parents=True, exist_ok=True)
    dsn, ses = work / 'testbed-s3.dsn', work / 'testbed-s3.ses'
    if not pcb.ExportSpecctraDSN(b, str(dsn)): raise RuntimeError('DSN export failed')
    with open(work / 'freerouting-s3.log', 'w') as fh:
        subprocess.run(['java', '-jar', str(B.jar()), '-de', str(dsn), '-do', str(ses), '-mp', '20', '-mt', '8',
                        '--router.optimizer.enabled=false'], stdout=fh, stderr=subprocess.STDOUT, check=True, timeout=3600)
    b = pcb.LoadBoard(str(path))
    if not pcb.ImportSpecctraSES(b, str(ses)): raise RuntimeError('SES import failed')
    B.after_import(b)
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in kept: t.SetLocked(False)
        elif t.GetNetname() in POURED: b.RemoveNative(t)   # the router joins these by track; on the board their pours do
    # 4. ground pours as build.py adds them, fill, labels
    outline = box(0.4, 0.4, B.W - 0.4, B.H - 0.4)
    for layer, name in ((pcb.F_Cu, 'F'), (pcb.B_Cu, 'B')): B.add_zone(b, 'GND', layer, outline, f'GND {name}', 0.3, 0)
    fill(b); B.stitch(b, 2.5); fill(b); B.stitch(b, 0.0)   # build.py's two ground grids; existing vias block their own spots
    fill(b); B.labels(b); fill(b); pcb.SaveBoard(str(path), b); B.restack2(path); render(c)


if __name__ == '__main__':
    main()
