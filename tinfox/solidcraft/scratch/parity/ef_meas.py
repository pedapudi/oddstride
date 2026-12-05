from surf_cmp import *
F=fusion(['End frame:1']); S=sc(['end_frame.sc'])
def window_r(m,x=139.0,cy=68.0):
    sec=m.section(plane_origin=[x,0,0],plane_normal=[1,0,0])
    pts=np.vstack(sec.discrete)
    d=np.hypot(pts[:,1]-cy,pts[:,2]); d=d[d<50]
    return round(float(np.median(d)),2),round(float(d.min()),2),round(float(d.max()),2),len(d)
print('window R (median,min,max) F',window_r(F),'S',window_r(S))
# thickness along x of plate away from pad: x-range of vertices with |y|>60 and z< -10
for nm,m in (('F',F),('S',S)):
    v=m.vertices; s=v[(np.abs(v[:,1])<20)&(np.abs(v[:,2])<15)]
    # pad: vertices with z>33.5 and x>150
    p=v[(v[:,2]>33.5)&(v[:,0]>150)]
    print(nm,'pad/lip x max',round(p[:,0].max(),1),'|y| max',round(np.abs(p[:,1]).max(),1),'z range',round(p[:,2].min(),1),round(p[:,2].max(),1))
