"""Three roll angles at each requested pitch pose, looking at the front-left hip."""
from concurrent.futures import ThreadPoolExecutor
import math

from PIL import Image, ImageDraw, ImageFont
import numpy as np

from overhang_bounds import read_parts
from study import HERE,ROOT,build
from working_views import capture,existing
from working_harness import moving_loop,roll_curve

POSE_NAMES=("Stand","Sit","Tuck")
ANGLES=(-62,0,62)
SIZE=(565,448)


def render(job):
    pose,angle,kin,all_poses=job
    q=all_poses[pose]
    values={l:(angle if l=="FL" else 0,q[l+"_hip"],q[l+"_knee"]) for l in kin.legs}
    transforms=kin.deltas(values)
    named={s.split(":")[0]:transforms[o] for o,s in kin.occ.items() if o in transforms}
    p=[]
    for c in existing():
        v=c["params"]
        key=v.get("name","")
        if key.startswith("FL_") or key in ("EndFrameFront","FullPan","PackCrown"):
            if key in named:
                ref=np.asarray(v.get("matrix",np.eye(4)[:3].ravel()),float).reshape(3,4)
                v["matrix"]=(named[key]@np.vstack((ref,[0,0,0,1])))[:3].ravel().tolist()
            p.append(c)
    p += moving_loop("FL",math.radians(angle))
    tag=f"WorkingRoll_{pose}_{angle:+d}"
    build(tag,p)
    camera=dict(target=[161,53,-27],distance=610,yaw=.42,pitch=-.15,fov=.36)
    capture(f"{tag}_view",tag,camera,SIZE)
    return job[:2],HERE/f"{tag}_view.png"


if __name__=="__main__":
    kin,poses,_=read_parts()
    jobs=[(p,a,kin,poses) for p in POSE_NAMES for a in ANGLES]
    with ThreadPoolExecutor(3) as pool:
        images=dict(pool.map(render,jobs))
    w,h=SIZE
    canvas=Image.new("RGB",(3*w,3*(h+49)+87),"#f2f5f4")
    draw=ImageDraw.Draw(canvas)
    large=ImageFont.truetype("DejaVuSans-Bold.ttf",29)
    small=ImageFont.truetype("DejaVuSans.ttf",20)
    draw.text((23,18),"Front-left hip · rejected roll-loop envelope",font=large,fill="#26393d")
    draw.text((23,56),"The 144 mm bow enters nearby geometry and falls below the wire’s flex bend-radius requirement.",
              font=small,fill="#52676c")
    for i,p in enumerate(POSE_NAMES):
        for j,a in enumerate(ANGLES):
            x,y=j*w,87+i*(h+49)
            draw.text((x+24,y+10),f"{p}   {a:+d}°",font=small,fill="#26393d")
            canvas.paste(Image.open(images[p,a]),(x,y+42))
    canvas.save(ROOT/"renders/chassisD_harness_roll.png")
