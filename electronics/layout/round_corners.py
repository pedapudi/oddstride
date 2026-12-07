#!/usr/bin/env python3
"""Rounded outline corners on the routed core (pdn), pdn2, logic and breakout6 boards, 2026-12-07.

Owner: "Have you implemented rounded corners on the PCBs and metal plates?" The outlines were square. A rounded corner
is for handling (no sharp corner against hands or cable insulation) and for the fit inside the rounded body skin.

Each board's radii are a named value per corner, corner_radius_mm, beside size_mm in the board config
(tools/out/<board>/layout.json; logic/placement_notes.md for logic; layout/breakout6/geometry.py CORNER_R, which
place_breakout.py writes to layout.json). tools/common.py rounded_outline() draws the outline from them, and the
generators that draw outlines use it (tools/gen.py, layout/breakout6/build_copper.py, layout/pdn2/replace_150w.py), so
a rebuild keeps the corners. This script applies the same outline to the committed routed boards: it replaces the
Edge.Cuts rectangle with the rounded one of the same size (no part, hole, track or via moves), refills the pours so
they pull back to the new edge, and runs KiCad DRC with schematic parity before and after.

It also measures, per corner, the largest radius that keeps
  pads     0.5 mm inside the edge, or no closer than they already are to the straight edge where that is less
           (a plug pad that already sits 0.4 mm from its edge must not get closer);
  copper   tracks, vias and copper graphics at the 0.3 mm copper-to-edge rule (likewise);
  courtyard  courtyard area that is on the board now stays on it. Reported, not gating: plug courtyards at a mating
           edge already cross it by design (D103), and the XT30 footprints carry hand room in their courtyards.
A corner fails if its radius exceeds the pad or copper limit.

usage (from electronics/): tools/.venv/bin/python layout/round_corners.py pdn pdn2 logic breakout6 [--adopt]
  (none)    build each board in tools/out/<board>/corners-work/ with DRC before and after, and corners.json
  --adopt   copy the work board into tools/out/<board>/ (needs DRC 0/0/0 and no failing corner); the previous board,
            renders, DRC record and manifest go to tools/out/<board>/superseded/before-round-corners/
"""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, dump, shape, pad_shape, mm, render, rect_outline, corner_radii, rounded_outline, CORNERS
from shapely.geometry import box, Point

SRC = {'pdn': E / 'pdn', 'pdn2': E / 'pdn2', 'logic': E / 'logic', 'breakout6': E / 'pdn' / 'breakout6'}
DRC_RECORD = {'pdn': 'checks-drc.json', 'pdn2': 'routing-drc.json'}   # boards that keep their DRC report in tools/out
RADII_FILE = {'logic': 'placement_notes.md'}                          # manifest key of the file holding corner_radius_mm
PAD_EDGE, COPPER_EDGE = .5, .3
RMAX = 15.0


def drc(path, tag):
    report = path.parent / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(path)], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def kinds(rep):
    out = {}
    for v in rep['violations']: out[v['type']] = out.get(v['type'], 0) + 1
    return out


def refill(path):
    b = pcb.LoadBoard(str(path)); pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(path), b)


def items(b):
    """(kind, rule mm, name, geometry) for every pad, track, via, copper graphic and courtyard."""
    cu = list(b.GetEnabledLayers().CuStack()); out = []
    def poly(x, layer):
        ps = pcb.SHAPE_POLY_SET(); x.TransformShapeToPolygon(ps, layer, 0, 2000, pcb.ERROR_OUTSIDE); return shape(ps)
    for f in b.GetFootprints():
        r = f.GetReference()
        for p in f.Pads():
            for l in cu:
                if p.IsOnLayer(l): out.append(('pad', PAD_EDGE, f'{r} pad {p.GetNumber()}', pad_shape(p, l)))
            if p.GetDrillSizeX():
                out.append(('pad', PAD_EDGE, f'{r} hole {p.GetNumber()}',
                            Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(p.GetDrillSizeX()) / 2, 64)))
        f.BuildCourtyardCaches()
        for l in (pcb.F_CrtYd, pcb.B_CrtYd):
            g = shape(f.GetCourtyard(l))
            if not g.is_empty: out.append(('courtyard', 0, f'{r} courtyard', g))
        for g in f.GraphicalItems():
            for l in cu:
                if g.IsOnLayer(l): out.append(('copper', COPPER_EDGE, f'{r} copper graphic', poly(g, l)))
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            out.append(('copper', COPPER_EDGE, f'via {t.GetNetname()}',
                        Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2, 64)))
        else: out.append(('copper', COPPER_EDGE, f'track {t.GetNetname()} {b.GetLayerName(t.GetLayer())}', poly(t, t.GetLayer())))
    for d in b.GetDrawings():
        for l in cu:
            if d.IsOnLayer(l): out.append(('copper', COPPER_EDGE, 'board copper graphic', poly(d, l)))
    return out


def corner_limits(b, rect):
    """Per corner and kind: the largest radius the items allow (to 0.01 mm, capped at RMAX) and the limiting items."""
    x0, y0, x1, y1 = rect; sq = box(*rect); its = items(b); res = {}
    where = {'top_left': ((x0, y0), (1, 1)), 'top_right': ((x1, y0), (-1, 1)),
             'bottom_left': ((x0, y1), (1, -1)), 'bottom_right': ((x1, y1), (-1, -1))}
    for name in CORNERS:
        (cx, cy), (sx, sy) = where[name]
        near = [i for i in its if i[3].distance(Point(cx, cy)) < 1.5 * RMAX]
        def cut(R):   # board removed by a radius-R arc: the R x R corner square outside the arc's circle
            return box(min(cx, cx + sx * R), min(cy, cy + sy * R), max(cx, cx + sx * R), max(cy, cy + sy * R)).difference(
                Point(cx + sx * R, cy + sy * R).buffer(R, 256))
        def bad(R, kind):
            k = cut(R); hit = []
            for kd, rule, n, g in near:
                if kd != kind: continue
                if kd == 'courtyard': fail = g.intersection(sq).intersection(k).area > 1e-6
                else: fail = g.distance(k) < min(rule, sq.exterior.distance(g) if sq.contains(g) else 0) - 1e-6
                if fail: hit.append(n)
            return hit
        res[name] = {}
        for kind in ('pad', 'copper', 'courtyard'):
            lo, hi = 0.0, RMAX
            if not bad(hi, kind): res[name][kind] = dict(max_mm=RMAX, by=[]); continue
            while hi - lo > .005:
                m = (lo + hi) / 2
                if bad(m, kind): hi = m
                else: lo = m
            res[name][kind] = dict(max_mm=round(lo, 2), by=sorted(set(bad(hi, kind)))[:4])
    return res


def build(name):
    c = Contract(SRC[name]); out = c.out; work = out / 'corners-work'
    work.mkdir(exist_ok=True)
    for f in [f'{name}.kicad_pro', f'{name}.kicad_dru', 'fp-lib-table', *[p.name for p in out.glob('*.kicad_sch')]]:
        shutil.copy2(out / f, work / f)
    if (work / 'lib.pretty').exists(): shutil.rmtree(work / 'lib.pretty')
    shutil.copytree(out / 'lib.pretty', work / 'lib.pretty')
    before, after = work / f'{name}-before.kicad_pcb', work / f'{name}.kicad_pcb'
    shutil.copy2(out / f'{name}.kicad_pcb', before)
    shutil.copy2(out / f'{name}.kicad_sch', work / f'{name}-before.kicad_sch')   # root sheet; the sub-sheets are shared
    shutil.copy2(work / f'{name}.kicad_pro', work / f'{name}-before.kicad_pro')
    shutil.copy2(work / f'{name}.kicad_dru', work / f'{name}-before.kicad_dru')
    refill(before); rep0 = drc(before, 'before')

    rect, radii = rect_outline(c.config), corner_radii(c.config)
    b = pcb.LoadBoard(str(before))
    edge = [d for d in b.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]
    xs = [mm(v) for d in edge for v in (d.GetStart().x, d.GetEnd().x)]; ys = [mm(v) for d in edge for v in (d.GetStart().y, d.GetEnd().y)]
    if (min(xs), min(ys), max(xs), max(ys)) != tuple(map(float, rect)):
        raise SystemExit(f'{name}: committed outline {min(xs), min(ys), max(xs), max(ys)} is not the config rectangle {rect}')
    width = mm(edge[0].GetWidth())
    limits = corner_limits(b, rect)
    for d in edge: b.RemoveNative(d)
    rounded_outline(b, rect, radii, width=width)
    pcb.SaveBoard(str(after), b)
    refill(after)    # from a fresh load, as layout/pdn/hand_fit.py does
    rep = drc(after, 'final')
    failing = {k: v for k, v in radii.items() if v > min(limits[k]['pad']['max_mm'], limits[k]['copper']['max_mm']) + 1e-9}
    k0, k1 = kinds(rep0), kinds(rep)
    result = dict(board=name, outline_mm=rect, radius_mm=radii, limits=limits, failing_corners=failing,
                  drc_before=dict(zip(('errors', 'unconnected', 'parity', 'warnings'), summary(rep0))),
                  drc_after=dict(zip(('errors', 'unconnected', 'parity', 'warnings'), summary(rep))),
                  drc_types_changed={t: [k0.get(t, 0), k1.get(t, 0)] for t in sorted(set(k0) | set(k1)) if k0.get(t, 0) != k1.get(t, 0)})
    dump(work / 'corners.json', result)
    print(f'== {name} {rect}  DRC before {summary(rep0)}  after {summary(rep)}  changed types {result["drc_types_changed"]}')
    for k in CORNERS:
        L = limits[k]
        print(f'  {k:12s} R {radii[k]:4g}   pad <= {L["pad"]["max_mm"]:5.2f} {L["pad"]["by"][:2]}   copper <= {L["copper"]["max_mm"]:5.2f} '
              f'{L["copper"]["by"][:2]}   courtyard <= {L["courtyard"]["max_mm"]:5.2f} {L["courtyard"]["by"][:2]}')
    for v in rep['violations']:
        if v['severity'] == 'error': print('  ERROR', v['type'], v['description'], [i['description'] for i in v['items']])
    if failing: print('  FAILING corners', failing)


def adopt(name):
    c = Contract(SRC[name]); out = c.out; work = out / 'corners-work'
    res = json.loads((work / 'corners.json').read_text())
    if tuple(res['drc_after'][k] for k in ('errors', 'unconnected', 'parity')) != (0, 0, 0) or res['failing_corners']:
        raise SystemExit(f'{name} not adopted: {res["drc_after"]} {res["failing_corners"]}')
    keep = out / 'superseded' / 'before-round-corners'; keep.mkdir(parents=True, exist_ok=True)
    olds = [f'{name}.kicad_pcb', 'manifest.json', *[f'{s}.{e}' for s in ('top', 'bottom', 'assembly') for e in ('svg', 'png')]]
    if name in DRC_RECORD: olds.append(DRC_RECORD[name])
    for f in olds:
        if (out / f).exists(): shutil.copy2(out / f, keep / f)
    shutil.copy2(work / f'{name}.kicad_pcb', out / f'{name}.kicad_pcb')
    shutil.copy2(work / 'corners.json', out / 'corners.json')
    if name in DRC_RECORD: shutil.copy2(work / 'drc-final.json', out / DRC_RECORD[name])
    # The corner radii are an input. Refresh that file's hash only when every other input is current, so a manifest
    # that was already stale stays visibly stale.
    m = json.loads(c.manifest.read_text()); key = RADII_FILE.get(name, 'tools/layout.json'); now = c.input_hashes()
    if all(m['inputs'].get(k) == v for k, v in now.items() if k != key) and set(m['inputs']) == set(now):
        m['inputs'][key] = now[key]; dump(c.manifest, m)
    else: print(name, 'manifest was already stale before this change; left as it was')
    render(c)
    print(name, 'adopted')


if __name__ == '__main__':
    boards = [a for a in sys.argv[1:] if not a.startswith('--')] or list(SRC)
    for n in boards: adopt(n) if '--adopt' in sys.argv else build(n)
