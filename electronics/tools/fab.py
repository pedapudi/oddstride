#!/usr/bin/env python3
"""Export checked Gerbers, drills, JLCPCB BOM/CPL, and a one-page board summary."""
from __future__ import annotations
import csv, math, zipfile
from common import *
from check import check
import jlc


def selection(c,path):
    """Order-time part swaps for this board from a selection CSV (board,lcsc,alternate,check_done).
    Only alternates recorded in PARTS-ALTERNATIVES.csv are accepted; a non-drop-in one needs check_done filled; unfit is refused."""
    if not path: return {}
    alts=jlc.alternates();swaps={}
    for s in rows(path,'board,lcsc,alternate,check_done'):
        if s['board']!=c.name: continue
        a=next((x for x in alts.get((c.name,s['lcsc']),[]) if x['lcsc']==s['alternate']),None)
        if not a: raise ValueError(f"{c.name} {s['lcsc']}: {s['alternate']} is not a recorded alternate in PARTS-ALTERNATIVES.csv")
        if a['drop_in']=='unfit' or (a['drop_in']!='yes' and s['check_done'].lower() in ('','no','0')):
            raise ValueError(f"{c.name} {s['lcsc']} -> {s['alternate']} refused: drop_in {a['drop_in']}; check: {a['check']}")
        swaps[s['lcsc']]=dict(a,check_done=s['check_done'])
    return swaps


def gerbers(c,folder):
    """Gerbers and drills in KiCad's absolute coordinates (X = x, Y = -y); the CPL uses the same frame."""
    gerber=folder/'gerbers';gerber.mkdir(parents=True,exist_ok=True)
    layers=','.join(LAYER_NAMES)+',F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
    run(['kicad-cli','pcb','export','gerbers','--layers',layers,'--subtract-soldermask','--no-protel-ext','-o',str(gerber)+'/',c.pcb])
    run(['kicad-cli','pcb','export','drill','--format','excellon','--excellon-units','mm','--excellon-separate-th','-o',str(gerber)+'/',c.pcb])
    return gerber


def placements(c,b,swaps={}):
    """CPL rows, BOM groups and the parts whose JLC geometry and rotation are not verified.

    <board>/rotation_offsets.csv (reviews/readiness/write_offsets.py, from data/jlc-rotation.csv) is looked
    up by ref, then MPN, then footprint. offset_deg turns KiCad's rotation into JLC's; dx_mm/dy_mm is JLC's
    package origin in the KiCad footprint frame (mm, Y down). A row counts as verified only with verified 1
    and an evidence entry: a green JLC overlay, or a recorded manual check against the datasheet or JLC's
    placement preview."""
    path=c.src/'rotation_offsets.csv'
    offsets={r['key']:r for r in rows(path)} if path.exists() else {}
    groups={};cpl=[];unverified={};swapped={}
    for fp in b.GetFootprints():
        part=c.byref[fp.GetReference()]
        if part['populate']!='1': continue
        if not part['mpn'] or not re.fullmatch('C[0-9]+',part['lcsc']):
            raise ValueError(f"{part['ref']}: populated part needs MPN and LCSC part number")
        mpn,lcsc=part['mpn'],part['lcsc']
        if lcsc in swaps: swapped.setdefault(lcsc,[]).append(part['ref']);mpn,lcsc=swaps[lcsc]['mpn'],swaps[lcsc]['lcsc']
        key=(part['value'],part['footprint'],mpn,lcsc);groups.setdefault(key,[]).append(part['ref'])
        r=offsets.get(part['ref'],offsets.get(mpn,offsets.get(part['footprint'])))
        if not r: unverified[part['ref']]=f'no rotation_offsets.csv row for {mpn}'
        elif r.get('verified')!='1' or not r.get('evidence'): unverified[part['ref']]=r.get('evidence') or 'not verified'
        r=r or {}
        # CPL in the Gerber frame: X = x, Y = -y. JLC's origin offset turns with the footprint (KiCad: CCW on screen, Y down).
        x,y=mm(fp.GetPosition().x),mm(fp.GetPosition().y)
        dx,dy=float(r.get('dx_mm') or 0),float(r.get('dy_mm') or 0);a=math.radians(fp.GetOrientationDegrees())
        x,y=x+dx*math.cos(a)+dy*math.sin(a),y-dx*math.sin(a)+dy*math.cos(a)
        rot=fp.GetOrientationDegrees(); rot=((180-rot if fp.IsFlipped() else rot)+float(r.get('offset_deg') or 0))%360
        cpl.append([part['ref'],f'{x:.4f}mm',f'{-y:.4f}mm','Bottom' if fp.IsFlipped() else 'Top',f'{rot:.3f}'])
    if set(swaps)-set(swapped): raise ValueError(f'{c.name}: selected parts not fitted on this board: {sorted(set(swaps)-set(swapped))}')
    return sorted(cpl),groups,swapped,unverified


ORIENTATION=Path(__file__).resolve().parent.parent/'reviews'/'readiness'/'data'/'orientation.csv'

def orientation(c,cpl,groups):
    """Refuse order files unless every fitted part's JLC placement proves its orientation for this exact CPL row.

    Pads landing on pads is not proof where a turned part would land as well (two identical pads: the breakout6
    fuse clips, PREORDER-CHECK.md addendum 2026-12-09). reviews/readiness/check_orientation.py writes one
    verdict per part for its CPL point and rotation; a row with another LCSC number, point or rotation is stale."""
    lcsc={r:k[3] for k,refs in groups.items() for r in refs}
    have={(r['board'],r['ref']):r for r in rows(ORIENTATION)} if ORIENTATION.exists() else {}
    bad=[]
    for ref,x,y,_,rot in cpl:
        r=have.get((c.name,ref))
        if not r: bad.append(f'{ref}: no row'); continue
        if (r['lcsc'],r['cpl_x'],r['cpl_y'],r['cpl_rot'])!=(lcsc[ref],x,y,rot): bad.append(f'{ref}: row is for another part or placement'); continue
        if r['verdict'] not in ('shown','irrelevant','manual'): bad.append(f"{ref}: {r['verdict']}: {r['evidence']}")
    if bad:
        raise ValueError(f'{c.name}: order files not written; {len(bad)} placements without orientation proof in {ORIENTATION.name} '
                         f'(rerun reviews/readiness/check_orientation.py {c.name}):\n'+'\n'.join('  '+b for b in sorted(bad)))

def fabrication(c,b,select=None):
    swaps=selection(c,select)  # first, so a refused selection writes nothing
    cpl,groups,swapped,unverified=placements(c,b,swaps)
    if unverified:
        raise ValueError(f'{c.name}: order files not written; {len(unverified)} populated parts lack a verified geometry and rotation row in '
                         f'{c.name}/rotation_offsets.csv:\n'+'\n'.join(f'  {k}: {v}' for k,v in sorted(unverified.items())))
    orientation(c,cpl,groups)
    folder=output(c.out/'fab'/'x').parent;gerber=gerbers(c,folder)
    with zipfile.ZipFile(output(folder/f'{c.name}-gerbers.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(gerber.iterdir()): z.write(f,f.name)
    write_csv(folder/f'{c.name}-bom.csv',['Comment','Designator','Footprint','LCSC Part #','Manufacturer Part #','Quantity'],[
        [value,','.join(sorted(refs)),footprint,lcsc,mpn,len(refs)] for (value,footprint,mpn,lcsc),refs in sorted(groups.items())])
    write_csv(folder/f'{c.name}-cpl.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],cpl)
    result=dict(parts_fitted=len(cpl),bom_lines=len(groups),
                alternates=[dict(primary=k,refs=sorted(swapped[k]),**v) for k,v in sorted(swaps.items())],
                board_sha256=hashfile(c.pcb),gerber_zip_sha256=hashfile(folder/f'{c.name}-gerbers.zip'))
    dump(folder/'manifest.json',result)
    return folder,result


def summary(c,checks,folder,assembly):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    cv=canvas.Canvas(str(output(folder/f'{c.name}-summary.pdf')),pagesize=A4)
    cv.setTitle(f'{c.name} board summary');cv.setAuthor('')
    y=800
    def line(t,size=10):
        nonlocal y
        cv.setFont('Helvetica',size);cv.drawString(40,y,t);y-=19
    line(c.name+' board summary',18);y-=8
    n=int(c.config.get('copper_layers',6)); o,i=copper_oz(c.config)
    # JLC's Economic assembly takes only ENIG on 6 layers; lead-free HASL is the cheaper finish on 4 and 2 (JLC-PRICES.md).
    line(f"Board: {c.config['size_mm'][0]} x {c.config['size_mm'][1]} mm, {n} layers, {'ENIG' if n>=6 else 'lead-free HASL'}")
    line('Stackup request: '+(stack_label(o,i) if n==6 else f"{n} layers, {o:g} oz outer"+(f" / {i:g} oz inner" if n>2 else '')+'; 1.6 mm; tented vias unless a via sits in a pad'))
    line('Adjusted dielectric dimensions require fabricator confirmation before ordering.')
    line(f"Contract: {len(c.parts)} parts, {len(c.nets)} nets; fitted {assembly['parts_fitted']} parts")
    line(f"DRC: {checks['drc_errors']} errors, {checks['drc_warnings']} warnings; unconnected {checks['unconnected']}")
    line(f"Schematic parity issues: {checks['schematic_parity_issues']}; additional checks: {'PASS' if checks['ok'] else 'FAIL'}")
    line('Minimum track/gap: 0.16 mm; through vias: 0.60 / 0.30 mm')
    line('Current checks screen IPC-2221 widths; they do not qualify thermal performance.')
    line(f'Gerber ZIP contains {n} copper layers, mask, paste, legend, outline and drills.')
    line('BOM and placement files use JLCPCB column names; coordinates are in millimeters.')
    line('CPL coordinates are the Gerber coordinates (X = x, Y = -y). Bottom rotations: (180 - KiCad + offset) mod 360.')
    y-=8;line('Board SHA-256:',9);line(checks['board_sha256'],8)
    image=c.out/'top.png'
    if image.exists(): cv.drawImage(str(image),40,85,width=510,height=350,preserveAspectRatio=True,anchor='c')
    cv.showPage();cv.save()


def main():
    p=load_arg(__doc__);p.add_argument('--alternates',type=Path,help='order selection CSV: board,lcsc,alternate,check_done')
    a=p.parse_args();c=Contract(a.board);result=check(c)
    if not result['ok']: raise ValueError('fabrication export blocked by board checks')
    folder,assembly=fabrication(c,c.board(),a.alternates);summary(c,result,folder,assembly)
    for x in assembly['alternates']: print(f"ALTERNATE: {x['primary']} -> {x['lcsc']} {x['mpn']} on {','.join(x['refs'])} (drop_in {x['drop_in']}; {x['check_done'] or 'no check needed'})")
    print(f'{folder.relative_to(ROOT)}: Gerbers, drills, BOM, CPL and one-page summary')

if __name__=='__main__':main()
