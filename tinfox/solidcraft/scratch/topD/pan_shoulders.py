"""Locate the upper pan's meaningful transitions from the swept solids."""
from belly_bounds import *
def zones():
    zedges=(-46.8,-36,-26,-18,-9,-.4)
    xedges=(72,81,90,97.2,110)
    result={}
    for z0,z1 in zip(zedges,zedges[1:]):
        row={}
        for pose,name,v in in_band(z0,z1,-110,110):
            for s in (-1,1):
                xl,xh=(v[:,0],v[:,1]) if s>0 else (-v[:,1],-v[:,0])
                y=np.maximum(0,np.maximum(v[:,2],-v[:,3]))
                for a,b in zip(xedges,xedges[1:]):
                    sel=(xl<=b+PAD)&(xh>=a-PAD)
                    if sel.any():
                        key=f"{s} {a}..{b}"
                        r=(float(y[sel].min())-PAD,pose,name)
                        row[key]=min(row.get(key,(1e6,)),r)
        result[f"{z0}..{z1}"]=row
    (HERE/"pan_shoulder_support.json").write_text(json.dumps(result,indent=1)+"\n")
    print(json.dumps(result,indent=1))
if __name__=="__main__": zones()
