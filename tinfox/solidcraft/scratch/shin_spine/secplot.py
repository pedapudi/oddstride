"""usage: secplot.py OUT.png a.stl,b.stl z1,z2,...  -- section outlines (x right, y up) drawn with PIL, 1 grid line per 5 mm"""
import sys, numpy as np, trimesh
from PIL import Image, ImageDraw
ms=[trimesh.load(f) for f in sys.argv[2].split(',')]
zs=[float(z) for z in sys.argv[3].split(',')]
S=7; W,H=50*S,40*S; img=Image.new('RGB',(W*len(zs),H+20),'white'); d=ImageDraw.Draw(img)
cols=[(0,90,200),(220,90,0),(0,150,0),(150,0,150)]
for k,z in enumerate(zs):
    ox=k*W
    for gx in range(-25,26,5):
        X=ox+(gx+25)*S; d.line([(X,0),(X,H)],fill=(225,225,225) if gx else (160,160,160))
    for gy in range(51,92,5):
        Y=H-(gy-51)*S; d.line([(ox,Y),(ox+W,Y)],fill=(225,225,225) if gy!=71 else (160,160,160))
    for m,c in zip(ms,cols):
        s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
        if s is None: continue
        for e in s.discrete:
            d.line([(ox+(x+25)*S,H-(y-51)*S) for x,y,_ in e],fill=c,width=1)
    d.text((ox+5,H+4),f'z {z}',fill='black'); d.line([(ox+W-1,0),(ox+W-1,H+20)],fill='black')
img.save(sys.argv[1])
