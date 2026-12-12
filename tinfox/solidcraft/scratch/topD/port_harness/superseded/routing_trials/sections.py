import numpy as np
from PIL import Image,ImageDraw,ImageFont
from installed import *
from port_routes import harness
from terminal_verify import mesh_parts

def section():
    kin,_,obs=installation()
    for p in harness(kin)[0]:
        v,f=mesh_parts(p);obs[p.name]=(0,v,f)
    img=Image.new("RGB",(1400,1020),"white");d=ImageDraw.Draw(img)
    views=[(0,x) for x in (54,80,106,-80)]+[(1,y) for y in (0,16,40,68)]
    for i,(ax,s) in enumerate(views):
        bx,by=(i%2)*700,(i//2)*255
        keep=[k for k in range(3) if k!=ax];k1,k2=keep
        scale=2.45 if ax==0 else 2.4
        def pixel(x,y):return (bx+350+x*scale,by+186-y*scale)
        for tick in range(-120,121,20):
            d.line([pixel(tick,-22),pixel(tick,65)],fill='#e9ebeb')
            d.text(pixel(tick-2,-21),str(tick),fill='#797979')
        for z in (0,20,40,60):
            d.line([pixel(-128,z),pixel(128,z)],fill='#e9ebeb');d.text(pixel(-132,z+1),str(z),fill='gray')
        for n,(_,v,f) in obs.items():
            if n.startswith(('Fixed','Mate','PdnLink','Boot','Port','UnderCup','Race','HipCAN')):continue
            if n.startswith(('Thigh','Input','Pushrod','Knee','Foot','Shin','Carrier','RollRet','RollStock')):continue
            h=v[:,ax]-s
            if min(h)>0 or max(h)<0:continue
            tf=h[f]; mask=np.logical_and(tf.min(1)<0,tf.max(1)>=0)
            faces=f[mask]
            if not len(faces):continue
            hs=h[faces];a=faces;b=np.roll(faces,-1,axis=1);m=(hs<0)!=(np.roll(hs,-1,axis=1)<0)
            aa=a[m];bb=b[m]; vv=v[aa]+(v[bb]-v[aa])*(h[aa]/(h[aa]-h[bb]))[:,None]
            color='#d34849' if n.startswith('LogicTo') else '#987126' if n.startswith(('Brake','EndFrame','TwinPack')) else '#27917d' if n.startswith('DF') else '#4b4f58' if n.startswith(('Crown','Extended','PrintBay','HeadCradle','ServiceRack')) else '#8195b0'
            for lp,rp in vv.reshape(-1,2,3):
                if abs(lp[k1])<135 and -20<lp[k2]<69 and abs(rp[k1])<135 and -20<rp[k2]<69:d.line([pixel(lp[k1],lp[k2]),pixel(rp[k1],rp[k2])],fill=color,width=2)
        d.text((bx+6,by+5),('X' if ax==0 else 'Y')+' = '+str(s)+' mm',fill='black')
    img.save(DIR/'routing-sections.png')
if __name__=='__main__':section()
