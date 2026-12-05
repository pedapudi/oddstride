#!/usr/bin/env python3
"""Write the remaining-open and power-case inventories and measure the two gap sections."""
from __future__ import annotations

from collections import Counter
import csv
import json
import math
import re

from shapely.geometry import box
from shapely.ops import unary_union, nearest_points

from route_cuts import E, OUT, RESULT, HIGH_SPEED, Contract, pcb, position, copper_items, min_vias
import post
import sys
sys.path.insert(0,str(E/"logic"))
import power_check


def csv_out(path, fields, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fields,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def all_opens(c, b, report, collector):
    objects=copper_items(b)
    inventory={r['pin']:r for r in collector}
    copper=[(pad,fp.GetReference()) for fp in b.GetFootprints()
            for pad in fp.Pads() if pad.IsOnLayer(pcb.F_Cu)]
    by_loc={}
    def describe(a,d,n):
        cls=c.classes.get(n,{})
        if isinstance(a,pcb.ZONE) or isinstance(d,pcb.ZONE):
            net_method=cls.get('method','')
            for item in (a,d):
                if isinstance(item,pcb.PAD):
                    ref=item.GetParentFootprint().GetReference()
                    z=inventory.get(f'{ref}.{item.GetNumber()}')
                    if z and z['placed']<z['required']:
                        return (f"collector has {z['placed']}/{z['required']} planned vias",
                                f"Give {ref} an unobstructed collector on the plane side of pin {item.GetNumber()}.")
                    if net_method in ('plane','pour'):
                        return ('terminal lacks a connection to the filled rail',
                                f'Give {ref} a plane-side land with room for a via or a top drop at pad {item.GetNumber()}.')
            return ('separate copper islands on the same rail',
                    'Leave a continuous same-net collector or via corridor across the plane break.')
        if n in HIGH_SPEED:
            return ('fixed 480 Mbit/s lane has a missing launch',
                    'Clear the lane at both launches. Reorient the receiving hub if the pin order forces a crossover.')
        pads=[z for z in (a,d) if isinstance(z,pcb.PAD)]
        if not pads:
            return ('same-net copper endpoints remain on different islands',
                    'Clear a track or via channel at the listed coordinates without cutting the reference plane.')
        p=min(pads,key=lambda p:min(p.GetSize().x,p.GetSize().y))
        ref=p.GetParentFootprint().GetReference()
        key=(p.m_Uuid.AsString(),n)
        if key not in by_loc:
            xy=position(p)
            different = ((math.dist(xy,position(other)),r,other.GetNumber()) for other,r in copper
                         if other.GetNetname()!=n and other.GetPosition()!=p.GetPosition())
            by_loc[key]=min(different)
        distance,near,number=by_loc[key]
        if ref==near:
            reason=f'pin-row escape near {near}.{number}, {distance:.2f} mm centre spacing'
            change=f'Increase escape room outside {ref} pad {p.GetNumber()} and move adjacent passives out of its via row.'
        else:
            reason=f'local escape beside {near}.{number}, {distance:.2f} mm centre spacing'
            change=f'Clear the {ref} pad {p.GetNumber()} launch on the side facing {near}; move the neighboring passive if movable.'
        return reason,change

    rows=[]
    for i,v in enumerate(report['unconnected_items'],1):
        entries=v['items']
        uv=[objects.get(r['uuid']) for r in entries]
        net=next((item.GetNetname() for item in uv if item is not None and hasattr(item,'GetNetname')), '')
        if not net:
            m=re.search(r'\[([^\]]+)\]',entries[0]['description'])
            net=m[1] if m else ''
        reason,change=describe(*uv,net) if len(uv)==2 else ('unresolved copper endpoint','Clear local channel shown in DRC.')
        row=dict(number=i,net=net,cause=reason,geometry_change=change)
        for j,entry in enumerate(entries,1):
            row[f'endpoint_{j}']=entry['description']
            loc=entry.get('pos',{})
            row[f'xy_{j}_mm']=f"{loc.get('x','')} {loc.get('y','')}"
        rows.append(row)
    fields=['number','net','endpoint_1','xy_1_mm','endpoint_2','xy_2_mm','cause','geometry_change']
    csv_out(RESULT/'open-connections.csv',fields,rows)
    return len(rows)


def power_inventory():
    path=RESULT/'power.json'
    if not path.exists():
        return
    model={(case,net):sum(loads.values()) for case,net,_,loads,*_ in power_check.CASES}
    rows=[]
    for r in json.loads(path.read_text()):
        amps=model[r['case'],r['net']]
        via=r.get('via',{})
        rows.append(dict(case=r['case'],net=r['net'],amps=f'{amps:.4f}',
                         full_transition_min_vias=min_vias(amps),drop_mV=r.get('drop_mV',''),
                         rise_C=r.get('rise_C',''),via=json.dumps(via,separators=(',',':')),
                         result='FAIL' if r['fail'] else 'PASS',evidence=' | '.join(r['fail'])))
    csv_out(RESULT/'power-cases.csv',list(rows[0]),rows)


def gap_sections(path):
    spec=json.loads((E/'layout/logic/post-spec.json').read_text())
    b=post.Board(path,.2)
    rows=[]
    for rule in spec['isolation']:
        lo=rule['rect_mm'][1]
        hi=rule['rect_mm'][3]
        region=box(0,lo+.00001,110,hi-.00001)
        gap=box(*rule['rect_mm']).buffer(-1e-5)
        per=[]
        full=[]
        north=rule['min_mm']==8.0
        for li,items in enumerate(b.items):
            a=unary_union([g.intersection(region) for n,g,_,_ in items if n in rule['a']])
            d=unary_union([g.intersection(region) for n,g,_,_ in items if n in rule['b']])
            if not a.is_empty and not d.is_empty:
                pa,pd=nearest_points(a,d)
                per.append(dict(layer=post.LAYER_NAMES[li],distance_mm=a.distance(d),
                                a_xy=[pa.x,pa.y],b_xy=[pd.x,pd.y]))
            occupied=[name for _,g,name,_ in items if g.intersection(gap).area>1e-7]
            full.extend((post.LAYER_NAMES[li],label) for label in occupied)
        closest=min(per,key=lambda r:r['distance_mm']) if per else {}
        rows.append(dict(section='upper' if north else 'south',minimum=closest,
                         required_mm=rule['min_mm'],copper_in_gap=full,layers=per))
    return rows


def main():
    c=Contract(E/'logic')
    report=json.loads((RESULT/'final-drc.json').read_text())
    board=OUT/'logic.kicad_pcb'
    collectors=json.loads((RESULT/'fanout.json').read_text())['collectors']
    opens=all_opens(c,pcb.LoadBoard(str(board)),report,collectors)
    power_inventory()
    gap=gap_sections(board)
    (RESULT/'gap-sections.json').write_text(json.dumps(gap,indent=2)+'\n')
    print(opens,'open rows;',Counter(v['severity'] for v in report['violations']),
          'parity',len(report.get('schematic_parity',[])),
          'physical gap',[(r['section'],r['minimum'].get('distance_mm'),len(r['copper_in_gap'])) for r in gap])


if __name__ == '__main__':
    main()
