from finish_views import *
def render_pose(tag):
    c=body()
    c += [q for q in legs() if q['params']['name'].endswith('rollfixed')]
    moves=[q for q in read(D/'static_positions.json') if q['params'].get('name','').startswith(tag+'_')]
    c+=moves
    path=save('view_'+tag,c)
    cam=dict(target=[5,0,-10],distance=2200,yaw=-.55,pitch=.29,fov=.34)
    cli('view_'+tag,['snapshot',path,'--out',D/(tag+'.png'),'--camera',json.dumps(cam),'--width',810,'--height',470,'--no-grid','--no-axes','--quality','coarse'])
def draw():
    order=[('stand-62','Standing, −62°','Clear'),('stand62','Standing, +62°','Front thigh against neck and carrier'),('tuck-62','Tucked, −62°','Front thigh penetrates pack'),('tuck62','Tucked, +62°','Front thigh and shin enter body')]
    with ThreadPoolExecutor(2) as ex:list(ex.map(render_pose,[o[0] for o in order]))
    side_overlay();p=ROOT/'renders/body2_side.png';base=Image.open(p).convert('RGB');w,h=base.size
    im=Image.new('RGB',(w,h+551),'#edf2f4');im.paste(base);d=ImageDraw.Draw(im)
    for i,(name,title,status) in enumerate(order):
        x=i*810
        d.text((x+20,h+8),title,font=font(22,True),fill='#263843')
        d.text((x+20,h+40),status,font=font(18),fill='#944e2a' if i else '#356256')
        im.paste(Image.open(D/(name+'.png')),(x,h+80))
        if i:d.line((x,h,x,h+550),fill='#a5b4be',width=2)
    d.line((0,h,w,h),fill='#a5b4be',width=2);im.save(p)
if __name__=='__main__':draw()
