import pcbnew,csv
b=pcbnew.LoadBoard('out/pdn2/pdn2.kicad_pcb')
mm=lambda v: round(v/1e6,3)
pads=[(fp.GetReference(),p) for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD and p.GetNumber() and p.IsOnLayer(pcbnew.F_Cu)]
rows=[]
for t in b.GetTracks():
    if t.GetClass()!='PCB_VIA': continue
    c=t.GetPosition(); r=t.GetDrillValue()//2
    for ref,p in pads:
        bb=p.GetBoundingBox(); bb.Inflate(r)
        if not bb.Contains(c): continue
        poly=p.GetEffectivePolygon(pcbnew.F_Cu)
        if poly.Collide(pcbnew.VECTOR2I(c.x,c.y), r):
            rows.append((mm(c.x),mm(c.y),mm(t.GetDrillValue()),mm(t.GetWidth(pcbnew.F_Cu)),t.GetNetname(),ref,p.GetNumber(),p.GetNetname()))
            break
rows.sort()
with open('../layout/pdn2/via-in-pad.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['x_mm','y_mm','drill_mm','pad_dia_mm','via_net','ref','pad','pad_net']); w.writerows(rows)
print(len(rows), 'mismatched nets:', [r for r in rows if r[4]!=r[7]])
import collections
print(collections.Counter(r[5] for r in rows).most_common(12)); print(collections.Counter(r[2] for r in rows))
