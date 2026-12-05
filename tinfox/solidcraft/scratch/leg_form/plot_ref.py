import sys, json, numpy as np, trimesh
from PIL import Image, ImageDraw
sys.path.insert(0, 'scratch/leg_form'); from fusion_scene import fl
YSH=3
def mesh(match):
    return trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for n, v, f, T in fl(match)])
thigh = trimesh.util.concatenate([mesh('motor cradle and thigh'), mesh('secondary structural')])
shin = trimesh.util.concatenate([mesh('inner shin'), mesh('outer shin')]); shin.apply_translation([0,0,-170])
foot = mesh('compliant foot'); foot.apply_translation([0,0,-170])
ref = json.load(open('scratch/leg_form/fusion_leg_ref.json'))
S=3; W,H=700,1150; ox,oz=300,60
img=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(img)
P=lambda x,z:(ox+S*x, oz-S*z)
for key,col in [('thigh_side_outline_xz',(196,98,45)),('shin_side_outline_xz',(120,120,120)),('foot_side_outline_xz',(30,30,30))]:
    pts=[P(*p) for p in ref[key]]; d.line(pts+[pts[0]],fill=col,width=2)
for z in range(0,-340,-10): d.line([P(-60,z),P(-55,z)],fill='black')
d.line([P(0,0),P(0,-318)],fill='red')
for c in [(0,0),(0,-170),(0,-318)]: d.ellipse([P(c[0]-2,c[1]+2),P(c[0]+2,c[1]-2)],outline='red')
img.save('scratch/leg_form/ref_side_outline.png')
# sections (segment based): plot each in x-y plane
def segs(m,z):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    return None if s is None else s.vertices[s.vertex_nodes] if hasattr(s,'vertex_nodes') else s
out={}
img2=Image.new('RGB',(1400,900),'white'); d2=ImageDraw.Draw(img2)
stations=[('thigh',thigh,z) for z in (0,-30,-50,-70,-90,-110,-130,-150,-170)]+[('shin',shin,z) for z in (-190,-220,-250,-280,-300)]+[('foot',foot,z) for z in (-305,-318,-330)]
for k,(nm,m,z) in enumerate(stations):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    cx,cy=100+(k%6)*220, 140+(k//6)*280
    d2.text((cx-60,cy-125),f'{nm} z={z}',fill='black')
    d2.line([(cx-100,cy),(cx+100,cy)],fill=(220,220,220))
    if s is None: continue
    for e in s.entities:
        pts=s.vertices[e.points]
        d2.line([(cx+1.6*p[0], cy-1.6*(p[1]+YSH-50)) for p in pts],fill='black',width=1)
    v=s.vertices
    out[z]={'x':[round(v[:,0].min(),1),round(v[:,0].max(),1)],'y':[round(v[:,1].min()+YSH,1),round(v[:,1].max()+YSH,1)]}
img2.save('scratch/leg_form/ref_sections.png')
print(json.dumps(out))
