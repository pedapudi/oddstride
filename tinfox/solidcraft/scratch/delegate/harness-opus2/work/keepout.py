"""Smallest joint-space keep-out for an above-axis front roll fold. For each placement (R, s_F, s_M, window of the
required span inside alpha 0..180) that satisfies the pose-independent rules (body-fixed parts, carrier body, body
seen from the carrier over +-62 roll), list the configurations whose leg occupancy enters the lane/bight cells.
Report placements by number of blocking configurations and the bounding joint box of those configurations."""
import sys, math, numpy as np
leg=sys.argv[1]
d=np.load(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.npz'); sb,ab,rb=d['sb'],d['ab'],d['rb']
K=np.load(f'scratch/delegate/harness-opus2/work/keepout_{leg}.npz'); RS=K['RS']; shp=tuple(K['shape']); n=np.prod(shp)
W=np.array([np.unpackbits(x)[:n].reshape(shp) for x in K['W']]); C=np.array([np.unpackbits(x)[:n].reshape(shp) for x in K['C']])
labels=K['labels']; q=K['q']
h=7.22/2; A_=.35; CL=2.; rho=13.6; land=2.5; na=len(ab)-1
def band(M,r0,r1):
    k=(rb[1:]>r0)&(rb[:-1]<r1); return M[:,:,k].any(2)
def dil(M,deg):
    nn=int(math.ceil(deg/4.)); out=M.copy()
    for k in range(1,nn+1): out|=np.roll(M,k,0)|np.roll(M,-k,0)
    return out
O=d['occ_fixed']; res=[]
for m,R in enumerate(RS):
    span=62+math.degrees((rho+land)/R)+2*math.degrees(h/R); ncell=int(math.ceil(span/4.))
    tube=(R-h+.5,R+h+A_); gap=(R-h-CL-A_,R+h+CL+A_)
    sF=~band(O,*tube); sM=~(band(d['occ_car'],*tube)|dil(band(O,*gap),62)); sB=~(band(O,*gap)|band(d['occ_car'],*gap))
    Wm=W[:,m]; Cm=C[:,m]
    for j in range(len(sb)-1):
        for jM in range(j+14,min(j+30,len(sb)-1)):
            if sb[jM]<164 or sb[j]>174: continue      # moving lane over the carrier arms (s >= 164, as at the rear); fixed lane over body parts
            for i0 in range(na):
                if ab[i0]<0 or ab[i0]+4*ncell>180: continue
                ii=list(range(i0,i0+ncell))
                if not (sF[ii,j].all() and sM[ii,jM].all() and sB[np.ix_(ii,range(j,jM+1))].all()): continue
                blkW=Wm[:,ii][:,:,j:jM+1].any((1,2)); blkC=Cm[:,ii][:,:,j:jM+1].any((1,2))
                blk=blkW|blkC
                # blocking split: body-frame (leg passing the fixed lane / bight) and carrier-frame (thigh at moving lane / bight)
                bwF=Wm[:,ii][:,:,j].any(1); bwB=Wm[:,ii][:,:,j+1:jM].any((1,2)); bcM=Cm[:,ii][:,:,jM].any(1); bcB=Cm[:,ii][:,:,j+1:jM].any((1,2))
                res.append((int(blk.sum()),R,sb[j],sb[jM],ab[i0],ab[i0]+4*ncell,np.flatnonzero(blk),(int(bwF.sum()),int(bwB.sum()),int(bcM.sum()),int(bcB.sum()))))
res.sort(key=lambda x:x[0])
print('placements',len(res))
for r in res[:8]:
    b=r[6]; Q=q[b]
    print(r[7],'blocked %3d | R %.0f s_F %.0f s_M %.0f alpha %.0f..%.0f | roll %s hip %s knee %s | %s'%(r[0],r[1],r[2],r[3],r[4],r[5],
          (Q[:,0].min(),Q[:,0].max()) if len(b) else '-',(Q[:,1].min(),Q[:,1].max()) if len(b) else '-',(Q[:,2].min(),Q[:,2].max()) if len(b) else '-',
          [labels[x] for x in b if not labels[x].isdigit()]))
np.save(f'scratch/delegate/harness-opus2/work/keepout_best_{leg}.npy',np.array(res[0][6]))
import json; json.dump(dict(best=[float(x) for x in res[0][1:6]]),open(f'scratch/delegate/harness-opus2/work/keepout_best_{leg}.json','w'))
