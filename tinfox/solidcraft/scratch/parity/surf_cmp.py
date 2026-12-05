# Surface/outline comparison: Fusion v79 scene mesh (read from numpy cache) vs SolidCraft built part.
# usage: surf_cmp.py   (runs the TARGETS list); one job at a time, run under taskset.
import gzip, json, subprocess, sys, pathlib, numpy as np, trimesh
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
H=pathlib.Path(__file__).resolve().parent; ROOT=H.parents[1]
K='/home/sunil/git/oddstride/tinfox/proposals/sculpted/model/fusion_native/kit/cache/'
head=json.load(gzip.open(K+'scenes/Tinfox@v79-tol0.005.json.gz','rt'))
def fusion(substrs, anti=()):
    ms=[]
    for i in head['instances']:
        k=i['key']
        if all(s in k for s in substrs) and not any(a in k for a in anti):
            z=np.load(K+'meshes/%s.npz'%i['mesh']); T=np.array(i['T'],float).reshape(4,4)
            v=z['v'].astype(float)@T[:3,:3].T+T[:3,3]
            ms.append(trimesh.Trimesh(v,z['f'],process=False))
    assert ms,substrs
    return trimesh.util.concatenate(ms)
def sc(parts, shift=(0,0,0), mirror=False):
    ms=[]
    for p in parts:
        out=H/'stl'/(pathlib.Path(p).stem+'.stl')
        if not out.exists():
            subprocess.run([str(ROOT/'bin'/'sc'),'run','--in',str(ROOT/'build'/p),'--out',str(out),'--quiet'],check=True)
        m=trimesh.load(str(out),force='mesh'); m.apply_translation(shift); ms.append(m)
    return trimesh.util.concatenate(ms)
def outline(m,ax):
    tri=m.vertices[m.faces][:,:,ax]
    a=0.5*np.abs((tri[:,1,0]-tri[:,0,0])*(tri[:,2,1]-tri[:,0,1])-(tri[:,2,0]-tri[:,0,0])*(tri[:,1,1]-tri[:,0,1]))
    P=unary_union([Polygon(t) for t in tri[a>1e-6]]).buffer(0.05).buffer(-0.05)
    return P
def bdist(P,Q,step=0.5):
    # boundary points of P (all rings) distance to Q's boundary, signed + = P outside Q
    pts=[]
    geoms=P.geoms if isinstance(P,MultiPolygon) else [P]
    for g in geoms:
        for r in [g.exterior]:
            n=max(int(r.length/step),20); pts+= [r.interpolate(r.length*i/n) for i in range(n)]
    qb=Q.boundary
    return np.array([ (qb.distance(p)) * (1 if not Q.contains(p) else -1) for p in pts])
def silh(F,S,ax,name):
    PF,PS=outline(F,ax),outline(S,ax)
    d1=bdist(PS,PF); d2=bdist(PF,PS)   # + = this model outside Fusion ; for d2 + = Fusion outside this model
    return dict(view=name,area_F=round(PF.area),area_S=round(PS.area),sym_diff=round(PF.symmetric_difference(PS).area),
        S_outside_max=round(float(max(d1.max(),0)),2),S_inside_max=round(float(max(-d1.min(),0)),2),
        F_outside_max=round(float(max(d2.max(),0)),2),hausdorff=round(float(max(np.abs(d1).max(),np.abs(d2).max())),2))
def surf(F,S,n=30000):
    sf,_=trimesh.sample.sample_surface(F,n); ss,_=trimesh.sample.sample_surface(S,n)
    dFS=cKDTree(S.vertices.tolist() and ss).query(sf)[0]   # Fusion pts -> nearest this-model pt
    dSF=cKDTree(sf).query(ss)[0]
    return dict(F_to_S_max=round(float(dFS.max()),2),F_to_S_p95=round(float(np.percentile(dFS,95)),2),S_to_F_max=round(float(dSF.max()),2),S_to_F_p95=round(float(np.percentile(dSF,95)),2))
def bb(m): return [np.round(m.bounds[0],1).tolist(),np.round(m.bounds[1],1).tolist()]
LEG=(221.9,68.0,0.0)
TARGETS={
 'end_frame':(['End frame:1'],['end_frame.sc'],(0,0,0)),
 'deck':(['Deck plate'],['deck.sc'],(0,0,0)),
 'floor':(['Floor plate'],['floor.sc'],(0,0,0)),
 'cover':(['Coherent shoulder enclosure'],['enclosure_rt.sc'],(0,0,0)),
 'head_cradle_fascia':(['Tinfox - Head'],['head_cradle.sc','sensor_fascia.sc'],(0,0,0)),
}
if __name__=='__main__':
    sel=sys.argv[1:] or list(TARGETS)
    res={}
    for k in sel:
        fs,parts,sh=TARGETS[k]
        F=fusion(fs, anti=('L2 sensor','Rail-mounted','reference') if k=='head_cradle_fascia' else ())
        S=sc(parts,sh)
        r=dict(bboxF=bb(F),bboxS=bb(S),volF=round(F.volume/1000,1) if F.is_watertight else None,volS=round(S.volume/1000,1) if S.is_watertight else None)
        r['surf']=surf(F,S)
        for ax,nm in (([0,2],'side XZ'),([0,1],'top XY'),([1,2],'front YZ')):
            r[nm]=silh(F,S,ax,nm)
        res[k]=r; print(k,json.dumps(r),flush=True)
    json.dump(res,open(H/('surf_cmp_%s.json'%('_'.join(sel))),'w'),indent=1)
