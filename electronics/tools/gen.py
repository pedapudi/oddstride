#!/usr/bin/env python3
"""Generate a six-layer KiCad project from the board data contract."""
from __future__ import annotations
import json, re, shutil, sys
import xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as pcb
from common import *


def symbol_definition(part,pins):
    name='Part_'+part['ref']; h=max(5.08,(len(pins)+1)*2.54)
    text=f'''(symbol {q(name)} (pin_names (offset 0.5)) (in_bom yes) (on_board yes)
    (property "Reference" {q(part['ref'])} (at 0 3.81 0) (effects (font (size 1.27 1.27))))
    (property "Value" {q(part['value'])} (at 0 1.27 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" {q(part['footprint'])} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol {q(name+'_0_1')} (rectangle (start 0 0) (end 20.32 {-h})
      (stroke (width 0.254) (type default)) (fill (type background))))
    (symbol {q(name+'_1_1')}'''
    for i,pin in enumerate(pins):
        y=-(i+1)*2.54
        text+=f'''(pin {'passive' if pin['net'] else 'no_connect'} line (at -5.08 {y} 0) (length 5.08)
            (name {q(pin['pin_name'] or pin['pad'] or 'mechanical')} (effects (font (size 1.0 1.0))))
            (number {q(pin['pad'])} (effects (font (size 1.0 1.0)))))'''
    return text+'))',h


def schematic(c):
    root_uuid=uid(c.name+'/root'); metadata={}; sheets=[]
    for index,sub in enumerate(c.subsystems):
        parts=[p for p in c.parts if p['subsystem']==sub['subsystem']]
        if not parts: continue
        suid=uid(c.name+'/sheet/'+sub['subsystem']); fn=f'sheet_{index+1}.kicad_sch'
        defs=[]; instances=[]; others=[]
        # A custom sheet grows to keep every pin and name legible.
        y=20; x=45; maxy=40
        for part in parts:
            pins=[p for p in c.netlist if p['ref']==part['ref']]
            sym,h=symbol_definition(part,pins); defs.append(sym)
            if y+h>270: x+=90; y=20
            puid=uid(c.name+'/part/'+part['ref']); metadata[part['ref']]=dict(sheet=suid,uuid=puid)
            instances.append(f'''(symbol (lib_id {q('Part_'+part['ref'])}) (at {x} {y} 0) (unit 1)
                (in_bom {'no' if c.config.get('bom_from_footprint') and c.footprint(part).GetAttributes() & pcb.FP_EXCLUDE_FROM_BOM else 'yes'}) (on_board yes) (dnp {'yes' if part['populate']=='0' else 'no'}) (uuid {q(puid)})
                (property "Reference" {q(part['ref'])} (at {x+10.16} {y-4} 0) (effects (font (size 1.27 1.27))))
                (property "Value" {q(part['value'])} (at {x+10.16} {y-1.5} 0) (effects (font (size 1.0 1.0))))
                (property "Footprint" {q(part['footprint'])} (at {x} {y} 0) (effects (font (size 1.0 1.0)) hide))
                (instances (project {q(c.name)} (path {q('/'+root_uuid+'/'+suid)} (reference {q(part['ref'])}) (unit 1)))))''')
            for i,pin in enumerate(pins):
                px=x-5.08; py=y+(i+1)*2.54
                if pin['net']:
                    # Global labels retain exact contract names across subsystem sheets.
                    others.append(f'''(global_label {q(pin['net'])} (shape passive) (at {px} {py} 0)
                      (effects (font (size 0.9 0.9)) (justify right)) (uuid {q(uid(puid+'/label/'+pin['pad']))})
                      (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {px} {py} 0) (effects (font (size 1 1)) hide)))''')
                else:
                    nc_uuid=uid(puid+"/nc/"+pin["pad"])
                    others.append(f'(no_connect (at {px} {py}) (uuid {q(nc_uuid)}))')
            maxy=max(maxy,y+h+15); y+=h+15
        child=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid {q(suid)})
          (paper "User" {max(297,x+70)} {max(297,maxy)}) (title_block (title {q(sub['title'])}))
          (lib_symbols {''.join(defs)}) {''.join(instances)} {''.join(others)})'''
        output(c.out/fn).write_text(child)
        sx=20+(index%3)*85; sy=25+(index//3)*45
        sheets.append(f'''(sheet (at {sx} {sy}) (size 70 30) (stroke (width 0.1524) (type default))
            (fill (color 0 0 0 0)) (uuid {q(suid)})
            (property "Sheetname" {q(sub['title'])} (at {sx} {sy-1} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
            (property "Sheetfile" {q(fn)} (at {sx} {sy+31} 0) (effects (font (size 1.0 1.0)) (justify left top)))
            (instances (project {q(c.name)} (path {q('/'+root_uuid)} (page {q(index+2)})))))''')
    output(c.out/f'{c.name}.kicad_sch').write_text(f'''(kicad_sch (version 20250114) (generator "eeschema")
        (uuid {q(root_uuid)}) (paper "A3") (lib_symbols) {''.join(sheets)} (sheet_instances (path "/" (page "1"))))''')
    verify_schematic(c)
    return root_uuid,metadata


def verify_schematic(c):
    path=c.out/'schematic.net'
    run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',output(path),c.out/f'{c.name}.kicad_sch'])
    root=ET.parse(path).getroot(); actual={}; components={};nc_names={};node_types={}
    for comp in root.findall('./components/comp'): components[comp.get('ref')]=comp
    if set(components)!=set(c.byref): raise ValueError('schematic reference set differs from parts.csv')
    for net in root.findall('./nets/net'):
        for node in net.findall('node'):
            key=(node.get('ref'),node.get('pin'))
            if key in actual: raise ValueError(f'schematic duplicate pin {key}')
            actual[key]=net.get('name');node_types[key]=node.get('pintype','')
    errors=[]
    # KiCad exports explicit NC pins as unconnected-(...) singleton nets.
    for key,pin in c.pins.items():
        got=actual.pop(key,None)
        if pin['net']:
            if got!=pin['net']: errors.append([*key,pin['net'],got])
        else:
            if got is None or not got.startswith('unconnected-') or 'no_connect' not in node_types.get(key,''):
                errors.append([*key,'intentional no-connect',got])
            else: nc_names[key]=got
    if actual: errors.append(['extra exported pins',sorted(actual)])
    # Pin names and numbers must also survive the schematic library export.
    for part in c.parts:
        libpart=root.find(f"./libparts/libpart[@part='Part_{part['ref']}']")
        if libpart is None: errors.append([part['ref'],'missing symbol definition']); continue
        got={p.get('num'):p.get('name') for p in libpart.findall('./pins/pin')}
        want={p['pad']:p['pin_name'] or p['pad'] or 'mechanical' for p in c.netlist if p['ref']==part['ref']}
        if got!=want: errors.append([part['ref'],'pin names differ',got,want])
    c.nc_names=nc_names
    dump(c.out/'nc-map.json',[dict(ref=key[0],pad=key[1],kicad_net=net) for key,net in sorted(nc_names.items())])
    output(path).write_text(path.read_text().replace(str(c.out)+'/', ''))
    dump(c.out/'schematic-check.json',dict(ok=not errors,pins=len(c.pins),nets=len(c.nets),errors=errors))
    if errors: raise ValueError(f'schematic parity failed: {errors[:8]}')


def project(c):
    classes={}
    for nc in c.classes.values(): classes[nc['name']]=nc
    netclasses=[]
    for name,nc in {'Default':dict(width=.16,clearance=.16,via=.6,drill=.3),**classes}.items():
        netclasses.append(dict(name=name,clearance=nc['clearance'],track_width=nc['width'],via_diameter=nc['via'],via_drill=nc['drill'],
            diff_pair_width=nc['width'],diff_pair_gap=.2,diff_pair_via_gap=.25,wire_width=6,bus_width=12,schematic_color=[0,0,0,0],pcb_color=[0,0,0,0]))
    rules=dict(min_track_width=.16,min_clearance=.16,min_via_diameter=.6,min_through_hole_diameter=.3,
        min_via_annular_width=.15,min_hole_clearance=.3,min_hole_to_hole=.25,min_copper_edge_clearance=.3,
        solder_mask_clearance=0,solder_mask_min_width=.20)
    pro={'meta':{'filename':f'{c.name}.kicad_pro','version':1},'board':{'design_settings':{'rules':rules,'drc_exclusions':[]}},
        'net_settings':{'classes':netclasses,'netclass_patterns':[{'netclass':v['name'],'pattern':n} for n,v in c.classes.items()]}}
    dump(c.out/f'{c.name}.kicad_pro',pro)
    dru='(version 1)\n'
    dru+='(rule "JLC conservative 2oz minimum" (constraint track_width (min 0.16mm)) (constraint clearance (min 0.16mm)))\n'
    for n,nc in c.classes.items():
        dru+=f'''(rule {q('class '+n)} (condition {q("A.NetName == '"+n.replace("'","\\'")+"'")})
          (constraint track_width (min {nc['width']}mm)) (constraint clearance (min {nc['clearance']}mm)))\n'''
    for pair in c.pairs:
        for net in pair['nets']:
            dru+=f'''(rule {q('pair '+net)} (condition {q("A.NetName == '"+net+"'")})
                (constraint diff_pair_gap (min {pair.get('gap_mm',.2)}mm) (max {pair.get('gap_mm',.2)+.02}mm)))\n'''
    for rule in c.config.get('extra_rules',[]): dru+=rule+'\n'   # board-specific KiCad rules from layout.json, appended last
    output(c.out/f'{c.name}.kicad_dru').write_text(dru)


def add_zone(board, net, layer, rectangle, nc, name):
    z=pcb.ZONE(board); z.SetLayer(layer); z.SetNet(board.FindNet(net)); z.SetZoneName(name)
    x0,y0,x1,y1=rectangle; poly=z.Outline(); poly.NewOutline()
    for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]: poly.Append(nm(x),nm(y))
    z.SetLocalClearance(nm(nc['clearance'])); z.SetMinThickness(nm(max(.16,nc['width'])))
    z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)


def pcb_board(c,root_uuid,metadata):
    b=pcb.BOARD(); b.SetCopperLayerCount(6)
    props=b.GetProperties();props['Stackup']='JLC06161H-7628; requested 2 oz outer / 1 oz inner; verify dielectric build with fabricator';b.SetProperties(props)
    ds=b.GetDesignSettings()
    ds.SetBoardThickness(nm(1.6))
    ds.m_TrackMinWidth=nm(.16); ds.m_MinClearance=nm(.16); ds.m_CopperEdgeClearance=nm(.3)
    ds.m_ViasMinSize=nm(.6); ds.m_MinThroughDrill=nm(.3); ds.m_ViasMinAnnularWidth=nm(.15)
    ds.m_HoleClearance=nm(.3); ds.m_HoleToHoleMin=nm(.25)
    for net in c.nets: b.Add(pcb.NETINFO_ITEM(b,net))
    ns=ds.m_NetSettings
    for n,nc in c.classes.items():
        cls=pcb.NETCLASS(nc['name']); cls.SetTrackWidth(nm(nc['width'])); cls.SetClearance(nm(nc['clearance']))
        cls.SetViaDiameter(nm(nc['via'])); cls.SetViaDrill(nm(nc['drill']))
        ns.SetNetclass(nc['name'],cls); ns.SetNetclassPatternAssignment(n,nc['name'])
    b.SynchronizeNetsAndNetClasses(True)
    for index,part in enumerate(c.parts):
        fp=c.footprint(part); b.Add(fp)
        fp.SetPosition(vec(5+(index%15)*6,5+(index//15)*6))
        fp.SetPath(pcb.KIID_PATH('/'+root_uuid+'/'+metadata[part['ref']]['sheet']+'/'+metadata[part['ref']]['uuid']))
        if part['populate']=='0': fp.SetAttributes(fp.GetAttributes() | pcb.FP_DNP)
        nc_ordinals={}
        pad_counts={}
        for pad in fp.Pads(): pad_counts[pad.GetNumber()]=pad_counts.get(pad.GetNumber(),0)+1
        for p in fp.Pads():
            row=c.pins[part['ref'],p.GetNumber()]; p.SetPinFunction(row['pin_name']); p.SetPinType('passive' if row['net'] else 'no_connect')
            net=row['net']
            if not electrical_pad(p):
                if net: raise ValueError(f'{part["ref"]}: non-electrical mechanical pad cannot have a net')
                continue
            if not net:
                num=p.GetNumber();nc_ordinals[num]=nc_ordinals.get(num,0)+1
                net=c.nc_names[(part['ref'],num)]+(f'_{nc_ordinals[num]}' if pad_counts[num]>1 else '')
                if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b,net))
            p.SetNet(b.FindNet(net))
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    w,h=c.config['size_mm']
    rect,radii=rect_outline(c.config),corner_radii(c.config)
    if rect is not None: rounded_outline(b,rect,radii)
    else:
        if any(radii.values()): raise ValueError('corner_radius_mm needs a rectangular outline')
        pts=c.config['outline_mm']
        for a,d in zip(pts,pts[1:]+pts[:1]):
            line=pcb.PCB_SHAPE(b); line.SetShape(pcb.SHAPE_T_SEGMENT); line.SetStart(vec(*a)); line.SetEnd(vec(*d))
            line.SetLayer(pcb.Edge_Cuts); line.SetWidth(nm(.05)); b.Add(line)
    for i,gap in enumerate(c.gaps):
        z=pcb.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(f'Isolation {i+1}')
        ls=pcb.LSET()
        for l in LAYERS: ls.AddLayer(l)
        z.SetLayerSet(ls); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
        poly=z.Outline(); poly.NewOutline()
        for x,y in list(gap.exterior.coords)[:-1]: poly.Append(nm(x),nm(y))
        b.Add(z)
    for i,rule in enumerate(c.config.get('keepouts',[])):
        z=pcb.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName(rule.get('name',f'Keepout {i+1}'))
        ls=pcb.LSET()
        for layer in rule.get('layers',LAYER_NAMES): ls.AddLayer(LAYERS[LAYER_NAMES.index(layer)])
        z.SetLayerSet(ls);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowCopperPour(True)
        poly=z.Outline();poly.NewOutline();x0,y0,x1,y1=rule['rect_mm']
        for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:poly.Append(nm(x),nm(y))
        b.Add(z)
    # Explicit zone geometry wins. Otherwise allocate separate regions to each power net.
    zones=c.config.get('zones')
    if zones is None:
        zones=[]
        for layer in [1,2,3,4,0,5]:
            candidates=[n for n,v in c.classes.items() if v['method']=='plane' and layer in (1,4) or v['method']=='pour' and layer in (0,2,3,5)]
            for i,n in enumerate(candidates):
                zones.append(dict(net=n,layer=LAYER_NAMES[layer],rect_mm=[.5+i*(w-1)/len(candidates),.5,.5+(i+1)*(w-1)/len(candidates)-.2,h-.5]))
    for i,z in enumerate(zones):
        if z['net'] not in c.classes: raise ValueError(f"unknown zone net {z['net']}")
        add_zone(b,z['net'],LAYERS[LAYER_NAMES.index(z['layer'])],z['rect_mm'],c.classes[z['net']],f"{z['net']} {i+1}")
    pcb.SaveBoard(str(output(c.pcb)),b)
    # KiCad's Python stackup bindings are incomplete. Insert the native stackup S-expression.
    text=c.pcb.read_text(); start=text.index('(setup'); at=start+len('(setup')
    copper=[.07,.035,.035,.035,.035,.07]
    # JLC06161H-7628 topology; 2/1oz request totals 1.6 mm using adjusted prepreg.
    die=[.180,.400,.140,.400,.180]
    stack='\n(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))'
    for i,l in enumerate(LAYER_NAMES):
        stack+=f'(layer {q(l)} (type "copper") (thickness {copper[i]}))'
        if i<5: stack+=f'(layer "dielectric {i+1}" (type "{"core" if i in (1,3) else "prepreg"}") (thickness {die[i]}) (material "{"FR4" if i in (1,3) else "7628"}") (epsilon_r 4.4) (loss_tangent 0.02))'
    stack+='(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01)) (layer "B.SilkS" (type "Bottom Silk Screen")) (copper_finish "ENIG") (dielectric_constraints no))\n'
    output(c.pcb).write_text(text[:at]+stack+text[at:])
    # Project-local libraries preserve board: paths and avoid global table writes.
    lib=c.out/'lib.pretty'; lib.mkdir(exist_ok=True)
    for f in (c.src/'lib.pretty').glob('*.kicad_mod'): shutil.copyfile(f,output(lib/f.name))
    used={p['footprint'].split(':',1)[0] for p in c.parts}
    table='(fp_lib_table\n'
    for name in sorted(used):
        uri='${KIPRJMOD}/lib.pretty' if name=='board' else f'/usr/share/kicad/footprints/{name}.pretty'
        table+=f'(lib (name {q(name)}) (type KiCad) (uri {q(uri)}) (options "") (descr ""))\n'
    output(c.out/'fp-lib-table').write_text(table+')\n')


def main():
    c=Contract(load_arg(__doc__).parse_args().board)
    project(c); root,meta=schematic(c); pcb_board(c,root,meta)
    dump(c.manifest,dict(inputs=c.input_hashes(),parts=len(c.parts),nets=len(c.nets),pins=len(c.pins),
        stackup='JLC06161H-7628, requested 2oz outer / 1oz inner; adjusted dielectric thickness requires fabricator confirmation',
        cli_version=run(['kicad-cli','version']).strip()))
    print(f'{c.pcb.relative_to(ROOT)}: {len(c.parts)} parts, {len(c.nets)} nets; schematic export verified')

if __name__=='__main__': main()
