#!/usr/bin/env python3
"""Run unfiltered KiCad DRC with schematic parity and engineering cross-checks."""
from __future__ import annotations
import collections, math
from common import *
from gen import verify_schematic
from place import evaluate


def track_shape(t,layer):
    poly=pcb.SHAPE_POLY_SET()
    t.TransformShapeToPolygon(poly,layer,0,nm(.002),pcb.ERROR_OUTSIDE)
    return shape(poly)


def copper_items(b):
    for fp in b.GetFootprints():
        for p in fp.Pads():
            for li,l in enumerate(LAYERS):
                if p.IsOnLayer(l):
                    yield li,p.GetNetname(),pad_shape(p,l),f'{fp.GetReference()}.{p.GetNumber()}'
    for t in b.GetTracks():
        for li,l in enumerate(LAYERS):
            if t.IsOnLayer(l): yield li,t.GetNetname(),track_shape(t,l),str(t.m_Uuid.AsString())
    for z in b.Zones():
        if not z.GetIsRuleArea():
            for li,l in enumerate(LAYERS):
                if z.IsOnLayer(l): yield li,z.GetNetname(),shape(z.GetFilledPolysList(l)),z.GetZoneName()


def isolation(c,b):
    errors=[];measurements=[];items=list(copper_items(b))
    for i,(gap,rule) in enumerate(zip(c.gaps,c.config.get('isolation',[]))):
        for li,n,geom,label in items:
            if not geom.is_empty and geom.intersection(gap.buffer(-.00001)).area>1e-7:
                errors.append(f'isolation gap {i+1}: copper {label} ({n}) on {LAYER_NAMES[li]}')
        domains=rule.get('domains',[])
        if len(domains)!=2:
            errors.append(f'isolation gap {i+1}: missing two explicit net domain pattern lists');continue
        for li in range(6):
            polys=[unary_union([geom for layer,n,geom,label in items if layer==li and n and any(fnmatch.fnmatchcase(n,p) for p in patterns)]) for patterns in domains]
            distance=polys[0].distance(polys[1]) if all(not p.is_empty for p in polys) else None
            measurements.append(dict(gap=i+1,layer=LAYER_NAMES[li],distance_mm=distance,required_mm=rule.get('min_mm',2.5)))
            if distance is not None and distance<rule.get('min_mm',2.5)-.00001:
                errors.append(f'isolation domain spacing {LAYER_NAMES[li]}: {distance:.4f} mm')
    return errors,measurements


def ipc_width(amps,oz,inner=False,temp=20):
    # IPC-2221 screening formula; not an IPC-2152 thermal or fault-energy qualification.
    if amps<=0: return 0
    k=.024 if inner else .048
    area=(amps/(k*temp**.44))**(1/.725)
    return area/(oz*1.378)*.0254


def currents(c,b):
    errors=[];measurements=[];outer,inner=copper_oz(c.config)
    for name,nc in c.classes.items():
        if nc['current']<=0: continue
        paths=[]
        for t in b.GetTracks():
            if t.GetNetname()!=name: continue
            if t.Type()==pcb.PCB_VIA_T:
                # Barrel area is evaluated independently; current sharing is not assumed.
                area=math.pi*mm(t.GetDrillValue())*.025 # 25 um plating assumption
                capacity=area*10 # conservative 10 A/mm^2 screening bound
                if nc['current']>capacity:
                    errors.append(f'{name}: via barrel screening capacity {capacity:.2f} A < {nc["current"]} A; specify and verify parallel current vias')
                continue
            li=LAYERS.index(t.GetLayer());required=max(.16,ipc_width(nc['current'],outer if li in (0,5) else inner,li not in (0,5)))
            width=mm(t.GetWidth());paths.append(dict(kind='track',layer=LAYER_NAMES[li],width_mm=width,required_mm=required))
            if width<required-1e-6: errors.append(f'{name}: track {width:.3f} mm < current-screening width {required:.3f} mm')
        if nc['method'] in ('pour','plane'):
            zones=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()==name]
            if not zones: errors.append(f'{name}: no requested {nc["method"]}')
            for z in zones:
                for li,l in enumerate(LAYERS):
                    if not z.IsOnLayer(l):continue
                    required=max(.16,ipc_width(nc['current'],outer if li in (0,5) else inner,li not in (0,5)))
                    geom=shape(z.GetFilledPolysList(l));declared=mm(z.GetMinThickness())
                    # A nonempty eroded region is necessary; KiCad's minimum thickness also removes narrower necks.
                    eroded=geom.buffer(-required/2+.00001)
                    paths.append(dict(kind='pour',layer=LAYER_NAMES[li],minimum_width_mm=declared,required_mm=required,area_mm2=geom.area))
                    if geom.is_empty or eroded.is_empty: errors.append(f'{name}: empty or too narrow filled pour on {LAYER_NAMES[li]}')
                    if declared<required-1e-6: errors.append(f'{name}: pour minimum width {declared:.3f} mm < {required:.3f} mm on {LAYER_NAMES[li]}')
        measurements.append(dict(net=name,current_a=nc['current'],paths=paths))
    return errors,measurements


def pad_parity(c,b):
    errors=[];actual={};electrical=set()
    for fp in b.GetFootprints():
        if fp.GetReference() not in c.byref: errors.append(f'extra footprint {fp.GetReference()}')
        for p in fp.Pads():
            key=(fp.GetReference(),p.GetNumber())
            actual.setdefault(key,[]).append(p.GetNetname())
            if electrical_pad(p): electrical.add(key)
    expected_counts={}
    for part in c.parts:
        fp=c.footprint(part)
        for pad in fp.Pads():
            key=(part['ref'],pad.GetNumber());expected_counts[key]=expected_counts.get(key,0)+1
    nc_values=set()
    for key,p in c.pins.items():
        got=actual.pop(key,[]);count=expected_counts.get(key,0)
        expected=p['net']
        if not expected and key not in electrical:
            if len(got)!=count or any(got): errors.append(f'pad parity {key}: mechanical pad must have an empty net')
        elif not expected:
            base=c.nc_names.get(key,'')
            wanted=[base] if count==1 else [base+f'_{i}' for i in range(1,count+1)]
            nc_values.update(wanted)
            if not base or sorted(got)!=sorted(wanted): errors.append(f'pad parity {key}: expected intentional no-connect {wanted!r}, got {got!r}')
        elif len(got)!=count or any(n!=expected for n in got):
            errors.append(f'pad parity {key}: expected {expected!r} on {count} physical pads, got {got!r}')
    if actual: errors.append(f'extra pads {list(actual)}')
    counts=collections.Counter(p.GetNetname() for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() in nc_values)
    for net in nc_values:
        if counts[net]!=1: errors.append(f'intentional no-connect {net}: must belong to exactly one physical pad')
    for t in list(b.GetTracks())+list(b.Zones()):
        if t.GetNetname() in nc_values: errors.append(f'intentional no-connect has routed copper: {t.GetNetname()}')
        elif not (hasattr(t,'GetIsRuleArea') and t.GetIsRuleArea()) and t.GetNetname() not in c.classes:
            errors.append(f'copper item has a net absent from the contract: {t.GetNetname()!r}')

    return errors


def process(c,b):
    errors=[]
    if b.GetCopperLayerCount()!=6: errors.append('not a six-layer board')
    for t in b.GetTracks():
        if t.Type()==pcb.PCB_VIA_T:
            dia=mm(t.GetWidth(pcb.F_Cu));drill=mm(t.GetDrillValue())
            if dia<.6-1e-6 or drill<.3-1e-6 or (dia-drill)/2<.15-1e-6: errors.append('via below 0.60/0.30 mm with 0.15 mm annular ring')
        elif mm(t.GetWidth())<.16-1e-6: errors.append(f'track below conservative 0.16 mm minimum on {t.GetNetname()}')
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute()==pcb.PAD_ATTRIB_PTH:
                ring=(min(mm(p.GetSize().x),mm(p.GetSize().y))-max(mm(p.GetDrillSize().x),mm(p.GetDrillSize().y)))/2
                if ring<.254-1e-6: errors.append(f'{fp.GetReference()}.{p.GetNumber()}: PTH ring {ring:.3f} mm below 2oz recommendation 0.254 mm')
    return errors


def pair_checks(c,b):
    errors=[];results=[]
    for pair in c.pairs:
        lines=[];lengths=[];layer_sets=[]
        for net in pair['nets']:
            tracks=[t for t in b.GetTracks() if t.GetNetname()==net]
            lengths.append(sum(mm(t.GetLength()) if t.Type()!=pcb.PCB_VIA_T else 1.6 for t in tracks))
            layer_sets.append(sorted({b.GetLayerName(t.GetLayer()) for t in tracks if t.Type()!=pcb.PCB_VIA_T}))
            shapes=[]
            for t in tracks:
                if t.Type()==pcb.PCB_VIA_T: continue
                a=t.GetStart();d=t.GetEnd()
                shapes.append(LineString([(mm(a.x),mm(a.y)),(mm(d.x),mm(d.y))]))
            lines.append(unary_union(shapes))
        skew=abs(lengths[0]-lengths[1]);tolerance=pair.get('tolerance_mm',.1)
        if any(p.is_empty for p in lines): errors.append(f'{pair["nets"]}: missing pair route')
        gap=lines[0].distance(lines[1])-c.classes[pair['nets'][0]]['width'] if all(not p.is_empty for p in lines) else None
        if skew>tolerance+1e-6: errors.append(f'{pair["nets"]}: skew {skew:.3f} mm > {tolerance:.3f} mm')
        if gap is not None and gap<pair.get('gap_mm',.2)-.002: errors.append(f'{pair["nets"]}: gap {gap:.4f} mm too small')
        if layer_sets[0]!=layer_sets[1]: errors.append(f'{pair["nets"]}: different routing layers')
        results.append(dict(nets=pair['nets'],lengths_mm=lengths,skew_mm=skew,minimum_gap_mm=gap,layers=layer_sets))
    return errors,results


def check(c,path=None,report_name='checks'):
    c.require_fresh();path=path or c.pcb;b=pcb.LoadBoard(str(path));errors=[]
    verify_schematic(c)
    rpt=output(c.out/(report_name+'-drc.json'))
    run(['kicad-cli','pcb','drc','--format','json','--schematic-parity','--all-track-errors','--severity-all','-o',rpt,path])
    data=json.loads(rpt.read_text())
    # Keep every reported violation; store portable paths in the public artifacts.
    data['source']=Path(data.get('source',path)).name;dump(rpt,data)
    counts=collections.Counter((v['severity'],v['type']) for v in data['violations'])
    drc_errors=sum(v['severity']=='error' for v in data['violations'])
    drc_warnings=sum(v['severity']=='warning' for v in data['violations'])
    unconnected=len(data.get('unconnected_items',[]));parity=len(data.get('schematic_parity',[]))
    if drc_errors: errors.append(f'{drc_errors} KiCad DRC errors')
    if unconnected: errors.append(f'{unconnected} unconnected items')
    if parity: errors.append(f'{parity} schematic parity issues')
    errors+=pad_parity(c,b);errors+=process(c,b)
    placement=evaluate(c,b);errors+=placement['errors']
    isolation_errors,isolation_result=isolation(c,b);errors+=isolation_errors
    current_errors,current_result=currents(c,b);errors+=current_errors
    pair_errors,pair_result=pair_checks(c,b);errors+=pair_errors
    pro=json.loads((c.out/f'{c.name}.kicad_pro').read_text())
    if pro.get('board',{}).get('design_settings',{}).get('drc_exclusions'): errors.append('project has DRC exclusions')
    # Prose cannot define a geometric barrier safely; unresolved isolation blocks release.
    if re.search(r'isolation|moat|galvanic',c.notes,re.I) and not c.config.get('isolation'):
        errors.append('isolation mentioned in placement notes but no machine-readable isolation geometry')
    result=dict(ok=not errors,board_sha256=hashfile(path),parts=len(c.parts),nets=len(c.nets),pins=len(c.pins),
        drc_errors=drc_errors,drc_warnings=drc_warnings,unconnected=unconnected,schematic_parity_issues=parity,
        drc_counts={f'{s}:{t}':v for (s,t),v in counts.items()},errors=errors,
        placement=placement,isolation=isolation_result,current_screening=current_result,pairs=pair_result,
        fabrication=dict(capabilities_url=CAP_URL,copper_guide_url=COPPER_URL,checked_date='2026-12-02',
            conservative_track_gap_mm=.16,thermal_model='IPC-2221, 20 C rise; via plating assumed 25 um, 10 A/mm2; no thermal qualification'))
    dump(c.out/(report_name+'.json'),result)
    print(f'{c.name}: DRC {drc_errors} errors, {drc_warnings} warnings; {unconnected} unconnected; {parity} parity issues; {len(errors)} check failures')
    for error in errors: print('FAIL:',error)
    return result


def main():
    p=load_arg(__doc__);p.add_argument('--pcb',type=Path,help='check an output-folder copy for fault-injection tests');p.add_argument('--report',default='checks')
    a=p.parse_args();c=Contract(a.board)
    if a.pcb: output(a.pcb)
    return 0 if check(c,a.pcb,a.report)['ok'] else 1

if __name__=='__main__': sys.exit(main())
