#!/usr/bin/env python3
"""Place subsystem groups, apply persistent manual positions, and render review images."""
from __future__ import annotations
import math
from common import *


def footprint_nets(fp): return {p.GetNetname() for p in fp.Pads() if p.GetNetname()}

def domain_ok(c,fp):
    for gap,g in zip(c.gaps,c.config.get('isolation',[])):
        domains=g.get('domains',[])
        if len(domains)!=2: continue
        nets=footprint_nets(fp)
        side=[]
        for patterns in domains: side.append(any(fnmatch.fnmatchcase(n,pat) for n in nets for pat in patterns))
        if sum(side)==1:
            xmin,ymin,xmax,ymax=gap.bounds
            copper=unary_union([pad_shape(p) for p in fp.Pads()])
            if copper.is_empty or copper.bounds[3]<ymin or copper.bounds[1]>ymax: continue
            if side[0] and copper.bounds[2]>xmin: return False
            if side[1] and copper.bounds[0]<xmax: return False
    return True


def rigid_xy(parent,offset):
    dx,dy=offset
    if parent.IsFlipped(): dy=-dy
    angle=math.radians(parent.GetOrientationDegrees())
    return (mm(parent.GetPosition().x)+math.cos(angle)*dx+math.sin(angle)*dy,
            mm(parent.GetPosition().y)-math.sin(angle)*dx+math.cos(angle)*dy)


def attach_rigid(c,fps,manual=(),only=None):
    for parent,children in c.config.get('rigid',{}).items():
        if only is not None and parent not in only: continue
        host=fps[parent]
        for ref,offset in children.items():
            if ref in manual: continue
            fp=fps[ref]
            if fp.IsFlipped()!=host.IsFlipped(): fp.Flip(fp.GetPosition(),False)
            fp.SetPosition(vec(*rigid_xy(host,offset)));fp.SetOrientationDegrees(host.GetOrientationDegrees())


def initial(c,b):
    w,h=c.config['size_mm']; fps={f.GetReference():f for f in b.GetFootprints()}
    placed=[]; report=[]
    children={ref for group in c.config.get('rigid',{}).values() for ref in group}
    placed_refs=set()
    subs=sorted(c.subsystems,key=lambda s:s['edge']=='C')
    centers={}
    for i,s in enumerate(subs):
        edge=s['edge']; count=len(subs)
        center={'N':(w*(i+1)/(count+1),h*.16),'S':(w*(i+1)/(count+1),h*.84),
                'W':(w*.16,h*(i+1)/(count+1)),'E':(w*.84,h*(i+1)/(count+1))}.get(edge,(w*(.25+.5*(i%2)),h*(.3+.4*((i//2)%2))))
        neighbor=[centers[n] for n in s['neighbors'].split() if n in centers]
        if neighbor and edge=='C': center=(sum(p[0] for p in neighbor)/len(neighbor),sum(p[1] for p in neighbor)/len(neighbor))
        centers[s['subsystem']]=center
        parts=[p for p in c.parts if p['subsystem']==s['subsystem'] and p['ref'] not in children]
        # ICs and connectors establish the group; passive parts then follow their pins.
        parts.sort(key=lambda p:(not p['ref'].startswith(('J','U')), -courtyard(fps[p['ref']]).area,p['ref']))
        local=[]
        for part in parts:
            fp=fps[part['ref']]; fp.SetPosition(vec(0,0))
            group=[fp]+[fps[r] for r in c.config.get('rigid',{}).get(part['ref'],{})]
            near=[a for a in local if footprint_nets(a)&footprint_nets(fp)]
            target=center
            if near:
                host=max(near,key=lambda f:len(list(f.Pads())))
                pads=[p for p in host.Pads() if p.GetNetname() in footprint_nets(fp)]
                if pads: target=(sum(mm(p.GetPosition().x) for p in pads)/len(pads),sum(mm(p.GetPosition().y) for p in pads)/len(pads))
            for rule in c.config.get('close',[]):
                if rule['ref']==part['ref'] and rule['target'] in placed_refs:
                    pads=[p for p in fps[rule['target']].Pads() if p.GetNumber()==str(rule['pad'])]
                    if pads: target=(mm(pads[0].GetPosition().x),mm(pads[0].GetPosition().y))
            is_connector=part['ref'].startswith('J') and s['edge'] in 'NSEW'
            options=[]
            # Global fallback lets a group grow when the local neighborhood is full.
            for y in range(2,math.ceil(h)-1,2):
                for x in range(2,math.ceil(w)-1,2):
                    score=math.hypot(x-target[0],y-target[1])
                    if is_connector:
                        score+=10*{'N':y,'S':h-y,'W':x,'E':w-x}[s['edge']]
                    options.append((score,x,y))
            found=False
            for _,x,y in sorted(options):
                fp.SetPosition(vec(x,y));attach_rigid(c,fps,only={part['ref']})
                cy=unary_union([courtyard(f) for f in group])
                if not box(.3,.3,w-.3,h-.3).covers(cy): continue
                if any(courtyard(f).intersects(g) for f in group if f.GetReference() not in c.config.get('bridges',[]) for g in c.gaps): continue
                if any(not domain_ok(c,f) or any(pad_shape(p).intersection(g).area>1e-7 for p in f.Pads() for g in c.gaps) for f in group): continue
                if any(cy.intersection(p).area>1e-6 for p in placed): continue
                found=True; break
            if not found: report.append(f"no legal automatic placement for {part['ref']}")
            placed.extend(courtyard(f) for f in group);local.extend(group);placed_refs.update(f.GetReference() for f in group)
    return report


def apply_positions(c,b):
    path=c.out/'positions.csv'
    if not path.exists():
        source=c.src/'positions.csv'
        if source.exists(): output(path).write_bytes(source.read_bytes())
        else: write_csv(path,['ref','x','y','rotation','side'],[])
    fps={f.GetReference():f for f in b.GetFootprints()}
    seen=set()
    for p in rows(path):
        ref=p['ref']
        if ref in seen or ref not in fps: raise ValueError(f'invalid or duplicate position reference {ref}')
        seen.add(ref); fp=fps[ref]
        side=p['side'].lower()
        if side not in ('top','bottom'): raise ValueError(f'{ref}: side must be top or bottom')
        if fp.IsFlipped() != (side=='bottom'): fp.Flip(fp.GetPosition(),False)
        fp.SetPosition(vec(float(p['x']),float(p['y']))); fp.SetOrientationDegrees(float(p['rotation']))
    attach_rigid(c,fps,seen)
    return len(seen)


FACE_PAST_EDGE_MM=1.0   # screening bound, not a maker figure: the right-angle plugs put the face 0.5 mm out, plus outline tolerance


def edge_connector(fp,cy_,w,h):
    """A right-angle connector overhangs by design: its body (F.Fab, drawn from the maker's drawing) runs from its
    contacts to its mating face, and the face sits at the board edge. Its courtyard may then cross only the edge that
    face points to, with every pad on the board and the face at most FACE_PAST_EDGE_MM past the edge."""
    if not fp.GetReference().startswith('J_'): return False
    pads=[(mm(p.GetPosition().x),mm(p.GetPosition().y)) for p in fp.Pads()]
    if not pads or not all(0<=x<=w and 0<=y<=h for x,y in pads): return False
    fab=pcb.B_Fab if fp.IsFlipped() else pcb.F_Fab;xs=[];ys=[]
    for d in fp.GraphicalItems():
        if d.GetLayer()==fab and d.GetClass() not in ('PCB_TEXT','PCB_FIELD'):
            r=d.GetBoundingBox();xs+=[mm(r.GetLeft()),mm(r.GetRight())];ys+=[mm(r.GetTop()),mm(r.GetBottom())]
    if not xs: return False
    dx=(min(xs)+max(xs))/2-sum(x for x,_ in pads)/len(pads);dy=(min(ys)+max(ys))/2-sum(y for _,y in pads)/len(pads)
    if max(abs(dx),abs(dy))<.5: return False   # body centred on its contacts: not a right-angle edge part
    face=('E' if dx>0 else 'W') if abs(dx)>=abs(dy) else ('S' if dy>0 else 'N')
    x0,y0,x1,y1=cy_.bounds
    if {k for k,v in {'W':-x0,'N':-y0,'E':x1-w,'S':y1-h}.items() if v>1e-6}!={face}: return False
    return {'W':-min(xs),'N':-min(ys),'E':max(xs)-w,'S':max(ys)-h}[face]<=FACE_PAST_EDGE_MM+1e-6


def evaluate(c,b):
    errors=[]; w,h=c.config['size_mm']; wire=0
    if re.search(r'isolation|moat|galvanic',c.notes,re.I) and not c.gaps:
        errors.append('isolation is required by placement notes but its geometry is unspecified')
    bynet={}
    for fp in b.GetFootprints():
        cy_=courtyard(fp)
        if cy_.is_empty:   # a body with no pads and no courtyard (e.g. a fuse blade in clips): its outline must still lie on the board
            bb_=fp.GetBoundingBox(False); cy_=box(mm(bb_.GetLeft()),mm(bb_.GetTop()),mm(bb_.GetRight()),mm(bb_.GetBottom()))
        if not box(0,0,w,h).covers(cy_) and not edge_connector(fp,cy_,w,h): errors.append(f'{fp.GetReference()}: courtyard outside board')
        if not domain_ok(c,fp): errors.append(f'{fp.GetReference()}: wrong isolation domain')
        if fp.GetReference() not in c.config.get('bridges',[]) and any(courtyard(fp).intersection(g).area>1e-6 for g in c.gaps):
            errors.append(f'{fp.GetReference()}: courtyard intersects isolation gap')
        for pad in fp.Pads():
            if pad.GetNetname(): bynet.setdefault(pad.GetNetname(),[]).append((mm(pad.GetPosition().x),mm(pad.GetPosition().y)))
    for a,bref in overlaps(b): errors.append(f'courtyard overlap {a} / {bref}')
    for name,pts in bynet.items():
        if not pts: continue
        tree=[pts.pop(0)]
        while pts:
            length,i=min((min(math.dist(p,q) for q in tree),i) for i,p in enumerate(pts))
            wire+=length; tree.append(pts.pop(i))
    close=[]; fps={f.GetReference():f for f in b.GetFootprints()}
    for rule in c.config.get('close',[]):
        a=fps[rule['ref']]; host=fps[rule['target']]
        pads=[p for p in host.Pads() if p.GetNumber()==str(rule['pad'])]
        if not pads: errors.append(f'close rule has no target pad: {rule}'); continue
        # A close rule keeps a connection short, so it measures the copper gap from the part's pad on the target pin's
        # net to that pin; a rule whose part has no pad on that net names the wrong pin.
        mine=[q for q in a.Pads() if q.GetNetname()==pads[0].GetNetname()]
        if not mine: errors.append(f"close rule {rule['ref']} -> {rule['target']}.{rule['pad']}: the part has no pad on {pads[0].GetNetname()}"); continue
        length=min(pad_shape(q).distance(pad_shape(p)) for q in mine for p in pads)
        close.append(dict(ref=rule['ref'],target=rule['target'],gap_mm=round(length,3),max_mm=rule['max_mm']))
        if length>rule['max_mm']: errors.append(f"{rule['ref']}: {length:.2f} mm of copper gap to {rule['target']}.{rule['pad']}, over {rule['max_mm']} mm")
    for loop in c.config.get('hot_loops',[]):
        pts=[fps[r].GetPosition() for r in loop['refs']]
        span=max(math.hypot(mm(p.x-q.x),mm(p.y-q.y)) for p in pts for q in pts)
        if span>loop['max_span_mm']: errors.append(f'hot loop {loop["refs"]}: {span:.2f} mm span')
    for parent,children in c.config.get('rigid',{}).items():
        host=fps[parent]
        for ref,offset in children.items():
            fp=fps[ref];expected=rigid_xy(host,offset)
            delta=math.dist(expected,(mm(fp.GetPosition().x),mm(fp.GetPosition().y)))
            if delta>.02 or abs(fp.GetOrientationDegrees()-host.GetOrientationDegrees())>.001 or fp.IsFlipped()!=host.IsFlipped():
                errors.append(f'rigid placement {ref} relative to {parent}: {delta:.3f} mm position error')
    for rule in c.config.get('separate',[]):
        a=fps[rule['refs'][0]];d=fps[rule['refs'][1]]
        distance=courtyard(a).distance(courtyard(d))
        if distance<rule['min_mm']: errors.append(f'separation {rule["refs"]}: {distance:.3f} mm < {rule["min_mm"]} mm')
    return dict(ok=not errors,wire_length_mst_mm=round(wire,3),errors=errors,close=close)


def main():
    p=load_arg(__doc__); p.add_argument('--no-auto',action='store_true',help='apply positions to the current board only')
    a=p.parse_args(); c=Contract(a.board); b=c.board()
    for t in list(b.GetTracks()): b.RemoveNative(t)
    auto_errors=[] if a.no_auto else initial(c,b)
    write_csv(c.out/'auto-positions.csv',['ref','x','y','rotation','side'],[
        [f.GetReference(),mm(f.GetPosition().x),mm(f.GetPosition().y),f.GetOrientationDegrees(),'bottom' if f.IsFlipped() else 'top'] for f in b.GetFootprints()])
    manual=apply_positions(c,b); result=evaluate(c,b); result.update(manual_positions=manual,automatic_placement_warnings=auto_errors)
    pcb.SaveBoard(str(output(c.pcb)),b); dump(c.out/'placement.json',result); render(c)
    print(f'{c.name}: {manual} manual positions; wire score {result["wire_length_mst_mm"]} mm; {len(result["errors"])} errors')
    if result['errors']: print('\n'.join(result['errors'])); return 1
    return 0

if __name__=='__main__': sys.exit(main())
