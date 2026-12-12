from scenes import *
from PIL import Image,ImageDraw,ImageFont
WIM,HIM=1080,800
FONTS='/usr/share/fonts/truetype/dejavu/DejaVuSans'
def font(size,bold=False):return ImageFont.truetype(FONTS+('-Bold' if bold else '')+'.ttf',size)
CAMS={'studio':dict(target=[5,0,-84],yaw=-.67,pitch=.29,distance=2300,fov=.30),
      'side':dict(target=[0,0,-88],yaw=0,pitch=0,distance=12000,fov=.057),
      'open':dict(target=[24,0,42],yaw=-.17,pitch=1.29,distance=1550,fov=.37),
      'yz':dict(target=[54,0,25],yaw=-math.pi/2,pitch=0,distance=12000,fov=.025),
      'xz':dict(target=[37,0,25],yaw=0,pitch=0,distance=12000,fov=.04)}
def snap(t):
    view,tag=t;ctrl=[];width,height=(820,590) if view=='yz' else ((820,460) if view=='xz' else (WIM,HIM))
    path={'Today':B/'standing_belly_0.sc','V2':B/'standing_belly_2.sc','Proposal':D/'proposal.sc'}[tag]
    if view=='open':
        path=D/('opened.sc' if tag=='Proposal' else 'today_open.sc')
        if tag=='Proposal':ctrl.append(C('browser.visibility',items=['NoseCradle','LidarPuck'],visible=False))
    if view in ('yz','xz'):
        plane='YZ' if view=='yz' else 'XZ'
        at=(57 if tag=='Proposal' else 51) if view=='yz' else 0
        ctrl.append(C('inspect.section',plane=plane,at=at,slice=.6,hatch=True))
    n=view+'_'+tag
    cli(n,['snapshot',*([save(n,ctrl)] if ctrl else []),'--in',path,'--out',D/(n+'.png'),'--camera',json.dumps(CAMS[view]),'--width',width,'--height',height,'--no-grid','--no-axes','--quality','coarse'])
def proj(p,k,w,h):
    cam=CAMS[k];t=np.array(cam['target']);v=np.array(p)-t;a=cam['yaw'];b=cam['pitch'];sa,ca,sb,cb=math.sin(a),math.cos(a),math.sin(b),math.cos(b)
    eye=np.array([-sa*cb,-ca*cb,sb]);right=np.array([ca,-sa,0]);up=np.array([sa*sb,ca*sb,cb]);s=h/(2*math.tan(cam['fov']/2)*(cam['distance']-v@eye))
    return (int(w/2+s*(v@right)),int(h/2-s*(v@up)))
def pin(d,xy,txt,pos,base=(0,0),small=False):
    px,py=[a+b for a,b in zip(xy,base)]; x,y=[a+b for a,b in zip(pos,base)]
    f=font(15 if small else 18);bb=d.textbbox((x,y),txt,font=f,anchor='lm');l,t,r,b=bb
    edge=(min(max(px,l),r),y)
    d.line([(px,py),edge],fill='#3e515a',width=2)
    d.ellipse((px-3,py-3,px+3,py+3),fill='#d67737',outline='#314755')
    d.rounded_rectangle((l-5,t-4,r+5,b+4),3,fill='#f4f7f8',outline='#bbc8cd')
    d.text((x,y),txt,font=f,anchor='lm',fill='#233742')
def pair(k):
    tags=['Today','Proposal'];head=64
    img=Image.new('RGB',(2*WIM,HIM+head),'#edf2f4');d=ImageDraw.Draw(img)
    for i,tag in enumerate(tags):
        x=i*WIM;img.paste(Image.open(D/(k+'_'+tag+'.png')).convert('RGB'),(x,head))
        title=tag if k!='open' else ('Today  ·  cover off' if not i else 'Proposal  ·  cover and lidar hood removed')
        d.text((x+28,head/2),title,font=font(25,True),fill='#213541',anchor='lm')
        if k=='open':
            if i:
                marks=[('Logic',(-100,-55,101),(160,640)),('Rear breakout',(-95,65,104),(132,105)),('Core',(35,-40,105),(475,670)),('Front breakout',(35,65,103),(520,100)),('Computer power · components below',(172,0,82),(633,625))]
            else:marks=[('Logic',(-83,-25,94),(205,600)),('Core',(38,-15,105),(550,596)),('Bay power · below deck',(-35,-66,0),(140,680))]
            for label,p,where in marks:pin(d,proj(p,k,WIM,HIM),label,where,(x,head))
    d.line((WIM,0,WIM,img.height),fill='#a5b4be',width=2)
    img.save(ROOT/f'renders/body2_{k}.png')
def sections():
    tags=['Today','V2','Proposal'];wid=820;hr=65
    canv=Image.new('RGB',(3*wid,hr+590+48+460),'#edf2f4');d=ImageDraw.Draw(canv)
    for i,tag in enumerate(tags):
        x=i*wid; at=57 if i==2 else 51
        d.text((x+20,31),f'{tag}    ·    YZ at X +{at} mm',anchor='lm',font=font(22,True),fill='#263b46')
        canv.paste(Image.open(D/('yz_'+tag+'.png')),(x,hr))
        d.text((x+20,hr+590+23),f'{tag}    ·    XZ at Y 0 mm',anchor='lm',font=font(21,True),fill='#263b46')
        base=(x,hr+590+48);canv.paste(Image.open(D/('xz_'+tag+'.png')),base)
        for p,lab,pos in [((at,25,-14),'12 Ah case' if i==2 else '8 Ah case',(480,474)),((at,49,53),'Carrier' if i==2 else 'Deck',(560,115))]:
            pin(d,proj(p,'yz',wid,590),lab,pos,(x,hr),True)
        if i:pin(d,proj((at,-98,-5),'yz',wid,590),'Hollow side beam', (40,425),(x,hr),True)
        for s in (-1,1):
            p=(s*at,0,-18);pin(d,proj(p,'xz',wid,460),'Rear pack' if s<0 else 'Front pack',(195 if s<0 else 480,344),base,True)
    for ix in (wid,2*wid):d.line((ix,0,ix,canv.height),fill='#a5b4be',width=2)
    canv.save(ROOT/'renders/body2_sections.png')
if __name__=='__main__':
    m=sys.argv[1];views=['yz','xz'] if m=='sections' else [m]
    tasks=[(k,t) for k in views for t in (['Today','V2','Proposal'] if m=='sections' else ['Today','Proposal'])]
    with ThreadPoolExecutor(3) as ex:list(ex.map(snap,tasks))
    sections() if m=='sections' else pair(m)
