"""One nominal pose check and a silhouette comparison for the D render."""
import json
from PIL import Image, ImageChops, ImageFilter
from study import HERE, ROOT, build, cmd, run

def silhouette():
    path=ROOT/"renders/chassisD_side.png"
    im=Image.open(path).convert("RGB")
    plate=Image.new("RGB",(1000,810),"#e8eeee")
    for x,color in ((0,"#47788a"),(1000,"#875b43")):
        panel=im.crop((x,75,x+1000,885))
        bg=panel.crop((0,0,1,810)).resize(panel.size)
        mask=ImageChops.difference(panel,bg).convert("L").point(lambda g:255 if g>18 else 0)
        edge=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(5)))
        plate.paste(Image.new("RGB",panel.size,color),(0,0),edge)
    plate.save(HERE/"silhouette.png")

def stand():
    path=HERE/"StandingD.sc"
    build("StandNames",[cmd("inspect.measure",names_only=True)],path,keep=False,results=True)
    names=[r["name"] for r in json.loads((HERE/"StandNames_out.json").read_text())[-1]["bodies"]]
    altered=[n for n in names if n.startswith(("RollShell","BayBlank","Pack","Receiver","LidarPuck"))]
    others=[n for n in names if n.startswith((
        "EndFrame","RollHousing","RollRetainer","HeadCradle","SensorFascia",
        "Carrier","Thigh","KneeStator","Shin","Foot","Pushrod","InputCrank","RS02"))]
    build("StandingClearance",[cmd("inspect.clearance",bodies=altered,against=others,
                                   clearance=.2,nearest=1)],path,keep=False,results=True)
    r=json.loads((HERE/"StandingClearance_out.json").read_text())[-1]
    print({"interferences":r["overlaps"],"unchecked":r["unchecked_count"],
           "nearest_mm":min(p["distance_mm"] for v in r["nearest"].values() for p in v)})
    run("ShoulderEdit","run","--in",HERE/"ShellBlank.sc","--param","Shoulder=8.9mm",
        "--save",HERE/"ShoulderEdit.sc","--quiet")

if __name__=="__main__":
    silhouette()
    stand()
