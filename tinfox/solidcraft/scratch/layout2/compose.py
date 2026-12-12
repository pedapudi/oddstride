"""Compose the shared-camera comparison and the two service details."""
import math
from PIL import Image, ImageDraw, ImageFont
from model import D, ROOT, CAMERA, SIZE

INK = "#203039"
MUTED = "#526270"
BG = "#f5f7f8"
LINE = "#d5dee3"
ORANGE = "#ad542b"
W,H = SIZE
PAD = 36

def font(size, bold=False):
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)

def projection(point):
    yaw,pitch = CAMERA["yaw"],CAMERA["pitch"]
    sy,cy,sp,cp = math.sin(yaw),math.cos(yaw),math.sin(pitch),math.cos(pitch)
    eye,right,up = (-sy*cp,-cy*cp,sp),(cy,-sy,0),(sy*sp,cy*sp,cp)
    r = [a-b for a,b in zip(point,CAMERA["target"])]
    dot = lambda v: sum(a*b for a,b in zip(v,r))
    scale = H/(2*math.tan(CAMERA["fov"]/2)*(CAMERA["distance"]-dot(eye)))
    return round(W/2+scale*dot(right)),round(H/2-scale*dot(up))

def scene(image, draw, x, key, lab, marker=None):
    y = 118
    with Image.open(D/f"{key}.png") as src:
        image.paste(src.convert("RGB"),(x,y))
    draw.text((x+24,y+24),lab,font=font(32,True),fill=INK)
    draw.text((x+24,y+67),"H 0 mm",font=font(24),fill=MUTED)
    if marker:
        mx,my=projection(marker)
        left,top=x+W-269,y+H-95
        dest=(x+mx,y+my)
        draw.line([(left+12,top+15),(left-35,top+15),dest],fill=ORANGE,width=3)
        draw.ellipse((dest[0]-6,dest[1]-6,dest[0]+6,dest[1]+6),fill=ORANGE,outline=BG,width=2)
        draw.rounded_rectangle((left,top,left+217,top+39),radius=6,fill=BG,outline=LINE,width=1)
        draw.text((left+11,top+19),"Breakout guard",anchor="lm",font=font(23),fill=INK)

def main():
    gap=14
    width=3*W+2*PAD+2*gap
    bottom=1322
    frame=Image.new("RGB",(width,bottom),BG)
    draw=ImageDraw.Draw(frame)
    draw.text((PAD,33),"Breakout placement",font=font(40,True),fill=INK)
    draw.text((width-PAD,48),"Frame B   /   Standing",anchor="rm",font=font(24),fill=MUTED)
    scene(frame,draw,PAD,"today","Today")
    scene(frame,draw,PAD+W+gap,"ends","1  End walls",(182,0,-110))
    scene(frame,draw,PAD+2*(W+gap),"belly","2  Under the floor",(47,-38,-84))
    draw.line((PAD,939,width-PAD,939),fill=LINE,width=2)
    draw.text((PAD,966),"Fuse access",font=font(33,True),fill=INK)
    draw.text((PAD,1018),"Lift off each guard from outside",font=font(24),fill=MUTED)
    draw.text((PAD,1053),"with the top cover in place.",font=font(24),fill=MUTED)
    for i,(tag,heading,action) in enumerate((("ends","End-wall board","Pull fuses along the body’s X axis"),
                                                  ("belly","Under-floor board","Pull fuses down along −Z"))):
        x=PAD+(i+1)*(W+gap)
        with Image.open(D/f"open_{tag}.png") as detail:
            frame.paste(detail.convert("RGB"),(x+160,970))
        draw.text((x+14,985),heading,font=font(24,True),fill=INK)
        draw.text((x+14,1269),action,font=font(24),fill=INK)
    frame.save(ROOT/"renders/layout2_options.png",optimize=True)

if __name__=="__main__":
    main()
