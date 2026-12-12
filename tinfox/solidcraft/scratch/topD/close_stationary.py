"""Measure installed materials and check stationary wire fit."""
import json

from study import HERE, build, cmd, ins


def main():
    src=HERE/"CloseInstalled.sc"
    build("CloseStationaryNames",[cmd("inspect.measure",names_only=True)],
          src,keep=False,results=True)
    names=[b["name"] for b in json.loads((HERE/"CloseStationaryNames_out.json").read_text())[-1]["bodies"]]

    def group(patterns):
        return [n for n in names if n.startswith(patterns)]

    pieces=group(("EndFrame","Brake","TwinPackReceiver","ServiceRack",
                   "CrownWithTail","PrintBay","HeadCradle","ExtendedPan","RailCatch","PivotPin"))
    obstacles=group(("EndFrame","Brake","CrownWithTail","ExtendedPan","PrintBay",
                     "HeadCradle","ServiceRack","DFCore","DFLogic","DFComputerPower","RS02"))
    board=group(("DFCore","DFLogic"))
    checks=[cmd("inspect.measure",bodies=pieces),
            cmd("inspect.interference",bodies=group(("Fixed","PdnLinkFixed")),
                against=obstacles,budget_s=20),
            cmd("inspect.interference",bodies=board,
                against=group(("EndFrame","Brake","CrownWithTail","ServiceRack")),budget_s=20)]
    build("CloseStationaryFit",checks,src,keep=False,results=True)

    # Tails are real standing CAD pipes. Detect terminal and bridge
    # collisions before treating the model as a released harness.
    new=[ins(HERE/"CloseNominalTails.sc","NominalTails"),cmd("inspect.measure",names_only=True)]
    build("CloseStandingTailNames",new,src,results=True)
    data=json.loads((HERE/"CloseStandingTailNames_out.json").read_text())[-1]["bodies"]
    tails=[b["name"] for b in data if b["name"].startswith("Tail")]
    p=[cmd("inspect.interference",bodies=tails,against=obstacles+group(("Carrier","Thigh")),
           budget_s=25)]
    build("CloseStandingTailFit",p,HERE/"CloseStandingTailNames.sc",keep=False,results=True)


if __name__=="__main__":
    main()
