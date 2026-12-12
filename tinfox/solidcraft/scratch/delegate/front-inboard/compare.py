from PIL import Image, ImageDraw, ImageFont
R='renders/'; F=lambda s:ImageFont.truetype('DejaVuSans.ttf',s); B=lambda s:ImageFont.truetype('DejaVuSans-Bold.ttf',s)
cols=[('stand','q3','Standing, three-quarter front'),('stand','front','Standing, front'),('tuck62','q3','Tuck +62, three-quarter front'),('tuck62','front','Tuck +62, front')]
rows=[('today','Today, roll axes Y ±68: best inboard attempt (R64) FAILS',
       'Red: FL/FR moving lanes 0.78 mm apart (needs 2); bight in the FL upper hip plug path at standing (-3.0 mm)'),
      ('wide','+10 mm per side, roll axes Y ±78: inboard fold (R70) PASSES',
       'Min gaps, 701 configurations: FR fold 8.8, hip plug 7.8, carrier 8.0, nose 10.9, tucked thigh 31.1 mm; plug-access boxes >= 2.2 mm')]
w,h=550,400; im=Image.new('RGB',(4*w,70+2*(h+90)),'#f1f5f4'); d=ImageDraw.Draw(im)
d.text((20,14),'Front roll crossing: inboard rolling U-fold (magenta), today vs widened roll spacing',font=B(26),fill='#24363b')
for i,(tag,title,sub) in enumerate(rows):
    y=70+i*(h+90); d.text((20,y+4),title,font=B(19),fill='#8a0a2a' if tag=='today' else '#1f5a3a'); d.text((20,y+30),sub,font=F(15),fill='#435c62')
    for j,(pose,cam,lab) in enumerate(cols):
        p=Image.open(f'{R}front_inboard_{tag}_{pose}_{cam}.png').resize((w,int(w*800/1100)))
        im.paste(p,(j*w,y+56)); tw=d.textlength(lab,font=F(15)); d.rectangle((j*w+4,y+58,j*w+16+tw,y+80),fill='#ffffff'); d.text((j*w+10,y+60),lab,font=F(15),fill='#24363b')
im.save(R+'front_inboard_compare.png')
