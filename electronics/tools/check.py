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


def ipc_amps(area_mm2,inner=True,temp=20):
    # The same IPC-2221 curve, read the other way: current for a conductor cross-section.
    return (.024 if inner else .048)*temp**.44*(area_mm2/.0254**2)**.725


# Field-solve screen for nets carried in planes and pours. The IPC-2221 curve is for an isolated track; it cannot judge
# a plane fed through via fields, so those nets are judged by tools/post.py on the board's declared load cases.
LAMINATE_C=130     # OUR working limit for board copper, not a laminate rating: it sits below the Tg 135-140 C that JLC
                   # gives for its standard FR-4 (pdn P53) and matches the usual UL RTI of FR-4; JLC publishes no RTI
# D92 electronics ambient ceilings (DECISIONS.md, layout/logic/airflow.md). breakout6 has none of its own; it is fed from the
# motor core and is taken to share the core's air (assumption). The solves use 40 C bay air; the rise is moved to the ceiling.
CEILING_C={'logic':55.5,'pdn':51.4,'pdn2':50.3,'breakout6':51.4}
VIA_PLATING_MM=.018   # hole-wall copper, as the post.py specs assume; not checked against JLC's stated minimum


def field_solves(c,path):
    """The board's load cases are layout/<board>/post-spec*.json. A post.py result counts only for the board file and
    the spec it was run on: post.py records both sha256 hashes."""
    lay=ROOT.parent/'layout'/c.name;board=hashfile(path)
    specs={hashfile(p):p for p in sorted(lay.glob('post-spec*.json'))};found={}
    for f in sorted({*lay.glob('**/post*.json'),*c.out.glob('**/post*.json')}):
        if f.name.startswith('post-spec') or 'superseded' in f.parts: continue
        try: d=json.loads(f.read_text())
        except Exception: continue
        if isinstance(d,dict) and d.get('board_sha256')==board and d.get('spec_sha256') in specs: found[specs[d['spec_sha256']]]=(f,d)
    return list(specs.values()),found


def currents(c,b,path):
    errors=[];measurements=[];cases=[];outer,inner=copper_oz(c.config)
    specs,found=field_solves(c,path);solved=set();ceiling=CEILING_C.get(c.name,max(CEILING_C.values()))
    for sp in specs:
        solved|={x['net'] for x in json.loads(sp.read_text()).get('dc',[])}
        cmd=f'tools/post.py {c.src.relative_to(ROOT.parent)} --spec {sp.relative_to(ROOT.parent)} --out tools/out/{c.name}/post/{sp.stem.replace("post-spec","post")}.json'
        if sp not in found: errors.append(f'field solve {sp.name}: no result for this board file; run {cmd}');continue
        f,d=found[sp];t=d.get('thermal') or {}
        errors+=[f'field solve {sp.name}: {x["net"]}: {e}' for x in d['dc'] for e in x['errors']]
        errors+=[f'field solve {sp.name}: {p["name"]}: {p["error"]}' for x in d['dc'] for p in x['paths'] if 'error' in p]
        if 'peak_rise_c' not in t: errors.append(f'field solve {sp.name}: no thermal model in the spec, so no temperature to judge');continue
        # Judged: the copper's own heating, which the IPC curve stood in for. With the parts' heat as well (reported, not
        # judged here) the figure depends on each board's cooling, which its own thermal work and verify.py hold.
        # A result from before post.py split the two carries only the total, which is used: it is the higher.
        rise=t.get('copper_peak_rise_c',t['peak_rise_c']);hot=ceiling+rise
        if hot>LAMINATE_C: errors.append(f'field solve {sp.name}: copper heats to {hot:.1f} C at {t.get("copper_at_mm",t["at_mm"])} in {ceiling} C air, over our {LAMINATE_C} C working limit (below JLC FR-4 Tg 135-140 C)')
        cases.append(dict(spec=sp.name,result=str(f.relative_to(ROOT.parent)),copper_rise_c=rise,copper_at_mm=t.get('copper_at_mm',t['at_mm']),
            copper_hot_at_ceiling_c=round(hot,1),ceiling_c=ceiling,with_parts_rise_c=t['peak_rise_c'],with_parts_at_mm=t['at_mm'],
            busiest_via_a=max((x['vias']['max_a'] for x in d['dc']),default=0)))
    # Tracks are held to the same limit as the planes: the IPC-2221 curve at the rise from the ceiling to our working
    # limit, not the curve's customary 20 K (a sizing habit, not a bound). The external curve is used on every layer:
    # IPC-2221's internal chart was the external one halved without test data, and IPC-2152's measurements found
    # inner conductors in a board with planes run no hotter than outer ones of the same section (from memory of
    # IPC-2152, not re-read here; moderately sure).
    rise_ok=LAMINATE_C-ceiling
    for name,nc in c.classes.items():
        if nc['current']<=0: continue
        if name in solved: measurements.append(dict(net=name,current_a=nc['current'],judged_by='field solve'));continue
        if nc['method'] in ('pour','plane'):
            errors.append(f'{name}: {nc["current"]} A {nc["method"]} net is in no field-solve load case (layout/{c.name}/post-spec*.json)');continue
        paths=[]
        for t in b.GetTracks():
            if t.GetNetname()!=name: continue
            if t.Type()==pcb.PCB_VIA_T:
                # One barrel carries the net's whole current (no sharing assumed), rated as a conductor of
                # circumference x plating by the same curve as the tracks.
                capacity=ipc_amps(math.pi*mm(t.GetDrillValue())*VIA_PLATING_MM,inner=False,temp=rise_ok)
                if nc['current']>capacity: errors.append(f'{name}: via {mm(t.GetDrillValue()):.2f} mm barrel {capacity:.2f} A < {nc["current"]} A (IPC-2221, {rise_ok:.0f} K to {LAMINATE_C} C)')
                continue
            li=LAYERS.index(t.GetLayer());required=max(.16,ipc_width(nc['current'],outer if li in (0,5) else inner,False,temp=rise_ok))
            width=mm(t.GetWidth());paths.append(dict(kind='track',layer=LAYER_NAMES[li],width_mm=width,required_mm=required))
            if width<required-1e-6: errors.append(f'{name}: track {width:.3f} mm < {required:.3f} mm for {nc["current"]} A (IPC-2221, {rise_ok:.0f} K to {LAMINATE_C} C)')
        measurements.append(dict(net=name,current_a=nc['current'],judged_by='IPC-2221',paths=paths))
    return errors,dict(field_solves=cases,nets=measurements)


def pad_parity(c,b):
    errors=[];actual={};electrical=set();onboard={}
    for fp in b.GetFootprints():
        onboard[fp.GetReference()]=fp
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
    nc_values={}   # intentional no-connect net -> its pads: touching pads of one pin share a net (common.nc_net_names)
    for key,p in c.pins.items():
        got=actual.pop(key,[]);count=expected_counts.get(key,0)
        expected=p['net']
        if not expected and key not in electrical:
            if len(got)!=count or any(got): errors.append(f'pad parity {key}: mechanical pad must have an empty net')
        elif not expected:
            base=c.nc_names.get(key,'')
            fp_=onboard.get(key[0]);wanted=nc_net_names(fp_,key[1],base) if fp_ else [base]*count
            for w_ in wanted: nc_values[w_]=nc_values.get(w_,0)+1
            if not base or sorted(got)!=sorted(wanted): errors.append(f'pad parity {key}: expected intentional no-connect {wanted!r}, got {got!r}')
        elif len(got)!=count or any(n!=expected for n in got):
            errors.append(f'pad parity {key}: expected {expected!r} on {count} physical pads, got {got!r}')
    if actual: errors.append(f'extra pads {list(actual)}')
    counts=collections.Counter(p.GetNetname() for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() in nc_values)
    for net,count in nc_values.items():
        if counts[net]!=count: errors.append(f'intentional no-connect {net}: must belong to exactly its own pads')
    for t in list(b.GetTracks())+list(b.Zones()):
        if t.GetNetname() in nc_values: errors.append(f'intentional no-connect has routed copper: {t.GetNetname()}')
        elif not (hasattr(t,'GetIsRuleArea') and t.GetIsRuleArea()) and t.GetNetname() not in c.classes:
            errors.append(f'copper item has a net absent from the contract: {t.GetNetname()!r}')

    return errors


def process(c,b):
    errors=[]
    want=c.config.get('copper_layers',6)   # the contract's stackup; six unless the board says otherwise
    if b.GetCopperLayerCount()!=want: errors.append(f'{b.GetCopperLayerCount()} copper layers; the contract says {want}')
    for t in b.GetTracks():
        if t.Type()==pcb.PCB_VIA_T:
            dia=mm(t.GetWidth(pcb.F_Cu));drill=mm(t.GetDrillValue())
            if dia<.6-1e-6 or drill<.3-1e-6 or (dia-drill)/2<.15-1e-6: errors.append('via below 0.60/0.30 mm with 0.15 mm annular ring')
        elif mm(t.GetWidth())<.16-1e-6: errors.append(f'track below conservative 0.16 mm minimum on {t.GetNetname()}')
    # JLC capabilities (CAP_URL, read 2026-12-08), multilayer PTH annular ring: 1 oz "absolute minimum 0.15 mm"
    # (0.20 recommended); 2 oz "0.254 mm or above". Judged at the outer copper weight, where the ring is etched.
    outer,_=copper_oz(c.config);need=.254 if outer>=2 else .15
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute()==pcb.PAD_ATTRIB_PTH:
                # a slot's ring is measured along each axis of the slot and its pad
                ring=min(mm(p.GetSize().x)-mm(p.GetDrillSize().x),mm(p.GetSize().y)-mm(p.GetDrillSize().y))/2
                if ring<need-1e-6: errors.append(f'{fp.GetReference()}.{p.GetNumber()}: PTH ring {ring:.3f} mm below JLC {need} mm at {outer:g} oz')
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
    current_errors,current_result=currents(c,b,path);errors+=current_errors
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
            conservative_track_gap_mm=.16,thermal_model=f'plane and pour nets: post.py field solve, the copper heating alone at the D92 ceiling against our {LAMINATE_C} C working limit (below JLC FR-4 Tg 135-140 C); tracks and their vias: IPC-2221 at the rise from the D92 ceiling to the same working limit, via plating {VIA_PLATING_MM*1000:.0f} um'))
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
