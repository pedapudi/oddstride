"""Extract physical copper islands from the filled layers and plated barrels."""
from finish_copper import *
class Islands:
    def __init__(self,b,n):
        self.b=b; self.n=n
        g=[[] for l in LAYERS]; terminals=[];barrels=[]
        self.tracks=[];lookup={}
        for t in b.GetTracks():
            if t.GetNetname()!=n:continue
            s=objshape(t);via=t.Type()==pcb.PCB_VIA_T
            ids=range(6) if via else (LAYERS.index(t.GetLayer()),)
            for i in ids:g[i].append(s)
            if via:barrels.append(xy(t))
            self.tracks.append((t,next(iter(ids)),s.representative_point()))
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname()!=n:continue
                geom=pad_shape(p,F)
                for i,l in enumerate(LAYERS):
                    if p.IsOnLayer(l):
                        gg=pad_shape(p,l)
                        if not gg.is_empty:g[i].append(gg)
                if not geom.is_empty:terminals.append((p,geom.representative_point()))
                if p.GetDrillSize().x:barrels.append(xy(p))
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetname()!=n:continue
            for i,l in enumerate(LAYERS):
                if z.IsOnLayer(l):g[i].append(polys(z.GetFilledPolysList(l)))
        self.shapes=[]; self.trees=[];start=[];self.layer=[]
        for i,geoms in enumerate(g):
            ps=list(polygons(unary_union(geoms)))
            self.trees.append(shapely.STRtree(ps))
            start.append(len(self.shapes));self.shapes.extend(ps);self.layer.extend([i]*len(ps))
        root=list(range(len(self.shapes)))
        def head(i):
            while root[i]!=i:
                root[i]=root[root[i]];i=root[i]
            return i
        def roots(i,pt):
            return [head(start[i]+j) for j in self.trees[i].query(pt,predicate='intersects')]
        for at in barrels:
            hits=[k for i in range(6) for k in roots(i,Point(at))]
            if hits:
                for k in hits[1:]:root[head(k)]=head(hits[0])
        self.root=[head(i) for i in range(len(root))]
        self.key=lambda i,pt:next(iter(roots(i,pt)),-1)
        self.parts=defaultdict(list)
        for p,at in terminals:self.parts[self.key(0,at)].append(p)
        self.groups=defaultdict(lambda:defaultdict(list))
        for i,(l,g) in enumerate(zip(self.layer,self.shapes)):self.groups[self.root[i]][l].append(g)
    def prune(self):
        count=0
        for t,l,at in self.tracks:
            if self.key(l,at) not in self.parts:
                self.b.RemoveNative(t);count+=1
        return count
def dedup(b):
    seen=set()
    for t in list(b.GetTracks()):
        if t.Type()==pcb.PCB_VIA_T:
            key=(t.GetNetname(),xy(t),t.GetWidth(F),t.GetDrillValue())
        else:
            key=(t.GetNetname(),t.GetLayer(),t.GetWidth(),tuple(sorted([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)])))
        if key in seen:b.RemoveNative(t)
        seen.add(key)
def allprune(b):
    nets=sorted({t.GetNetname() for t in b.GetTracks()});count=0
    for n in nets:count+=Islands(b,n).prune()
    print('unattached copper primitives',count,flush=True)
if __name__=='__main__':
    b=pcb.LoadBoard(str(PROJECT/'logic.kicad_pcb'))
    for n in sys.argv[1:]:
        islands=Islands(b,n);print(n,[[p.GetParentFootprint().GetReference()+'.'+p.GetNumber() for p in g][:9] for g in islands.parts.values()])
