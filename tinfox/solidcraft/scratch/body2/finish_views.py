from views import *
from PIL import ImageFilter
def boundary(k):
    # An orthographic silhouette includes every pixel of the robot, including
    # through-openings. Each row's clear left edge supplies its studio backdrop.
    a=np.asarray(Image.open(D/('side_'+k+'.png')).convert('RGB'),dtype=int)
    m=(np.max(abs(a-a[:,:1]),axis=2)>13).astype('uint8')*255
    from scipy import ndimage
    m=Image.fromarray(m); u=np.asarray(m)>0
    return Image.fromarray((u&~ndimage.binary_erosion(u,iterations=2)).astype('uint8')*255)
def side_overlay():
    pair('side');p=ROOT/'renders/body2_side.png';base=Image.open(p).convert('RGB');w,h=base.size
    im=Image.new('RGB',(w+WIM,h),'#f1f4f4');im.paste(base,(0,0));d=ImageDraw.Draw(im)
    d.text((w+28,19),'Full silhouette overlay',font=font(24,True),fill='#213541')
    for tag,col in [('Today','#326780'),('Proposal','#ba5a2a')]:
        m=boundary(tag);im.paste(Image.new('RGB',m.size,col),(w,64),m)
    d.text((w+29,72),'Today',font=font(19),fill='#326780');d.text((w+111,72),'Proposal',font=font(19),fill='#ba5a2a')
    d.line((w,0,w,h),fill='#a5b4be',width=2);im.save(p)
if __name__=='__main__':
    assembly('proposal',body()+legs());assembly('opened',body(False)+legs())
    with ThreadPoolExecutor(2) as ex:list(ex.map(snap,[(k,'Proposal') for k in ('open','side','studio')]))
    pair('studio');pair('open');side_overlay()
