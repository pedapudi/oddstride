"""Native checks for the belly fuse stroke and fixed cable sections."""
import json

from dfma_service import BOARDS
from study import HERE, box, build, cmd, ins
from working_boards import mechanical


def run():
    assy = HERE/"HarnessRacewayFit.sc"
    b = []
    for key in ("Front","Rear"):
        bd = BOARDS[key]
        for p in mechanical("breakout6")[3].values():
            if p.ref.startswith("F_X30_"):
                x,y,z = bd.point(p.x,p.y,20.6)
                # Include the blade body and insulated puller jaws with
                # 40 mm straight under-face withdrawal.
                b += [box("FuseStroke"+key+p.ref,[x-10.6,y-4.9,z-40.],
                          [x+10.6,y+4.9,z-.07])]
    build("HarnessFuseStrokes", b)
    build("HarnessServiceNames", [ins(HERE/"HarnessFuseStrokes.sc","FuseServiceStroke"),
                                  cmd("inspect.measure",names_only=True)],
          assy, results=True)
    names = [b["name"] for b in json.loads((HERE/"HarnessServiceNames_out.json").read_text())[-1]["bodies"]]
    def group(prefix):
        return [n for n in names if n.startswith(prefix)]
    b = [cmd("inspect.clearance",bodies=group(("FixedFL","FixedFR","FixedRL","FixedRR")),
             against=group(("ExtendedPan","Brake","RS02","EndFrame","CrownWithTail")),clearance=2,nearest=1),
         cmd("inspect.clearance",bodies=group("PdnLinkFixed"),
             against=group(("CrownWithTail","PrintBay","ServiceRack","DFCore","DFComputerPower",
                            "DFLogic","HeadCradle","EndFrame","RS02")),clearance=2,nearest=1),
         cmd("inspect.interference",bodies=group("FuseStroke"),against=group((
             "Fixed","Boot","LinkMate","PdnLink","Brake","EndFrame",
             "CrownWithTail","HeadCradle","RS02")),budget_s=15)]
    build("HarnessServiceChecks",b,HERE/"HarnessServiceNames.sc",keep=False,results=True)


if __name__ == "__main__":
    run()
