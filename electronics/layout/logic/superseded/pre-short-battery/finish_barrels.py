"""Size the individual barrel transitions against their measured current."""
from finish_fields import *
def main():
    b=pcb.LoadBoard(str(PROJECT/'logic.kicad_pcb'));a=Apertures(b);d=a.d;r=Rack(b)
    def take(n,points):
        for t in list(b.GetTracks()):
            if t.Type()==pcb.PCB_VIA_T and t.GetNetname()==n and any(math.dist(xy(t),pt)<.13 for pt in points):b.RemoveNative(t)
    take(VIN,[(21,57.075)])
    a.lands(VIN,box(19,55.3,22,60),1.05,[(21,57.075)])
    # Move the ground transfer out from the switch node as the two PGND
    # fingers widen. The new 1.38 mm hole can pass 1.84 A with the imbalance factor.
    take(GND,[(22.086,80.945),(22.78,82.08),(22.45,83.0)])
    pt=a.lands(GND,box(21.6,80.65,23.2,83.65),1.38,[(22.18,81.50)])
    if pt:d.reserve(GND,F,band(1.35,(21.45,80.60),pt[0],(23.47,83.03)),333)
    take(B2,[(6.98,70.356),(12.943,69.858)])
    for z in list(b.Zones()):
        if z.GetNetname()==B2 and z.GetAssignedPriority()==330:b.RemoveNative(z)
    pts=a.lands(B2,box(10,66,14,72),1.04,[(12.94,69.86)])
    for l in (B,P):
        for q in pts:d.reserve(B2,l,band(1.5,(11.41,68.16),q),333)
    # The battery trace goes around the new inlet via field at its outside edge.
    n='LIPO_UPS_VBAT_BUS'
    d.connect(n,P,(31.3,74.7),(36.2,61.3),1.05,334,solid=True)
    for t in b.GetTracks():
        if t.Type()!=pcb.PCB_VIA_T and t.GetNetname()==n and t.GetLayer()==P and mm(t.GetWidth())>=1.0:
            d.fields.pour(n,P,objshape(t).buffer(.70),334)
    d.fields.write()
if __name__=='__main__':main()
