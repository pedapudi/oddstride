"""Crown relief and open, reinforced pan cable races for the stock-leg build."""
from fixed_design import export_one
from port_layout import DIR, HERE, cmd, make, study


def pan():
    name = "MotionMachinedPan"
    tools = []
    operations = []
    # Along each comb approach the uncut floor supports both ribs.
    # Long roots distribute the local handling load into the screw lands.
    for side, hand in ((-1, "Right"), (1, "Left")):
        rails = ((62.,17.8,20.6),(62.,24.,26.8),(96.6,27.6,33.2))
        for j, (start, inner, outer) in enumerate(rails, 1):
            lo, hi = sorted((side*inner, side*outer))
            rib = f"{hand}RaceRib{j}"
            tools.append(rib)
            operations.extend(study.rounded(rib, "XY", -66.65, [start, lo],
                                            [119., hi], .85, 8.2))
    operations.append(cmd("solid.combine", target=name, tools=tools, operation="join"))
    make("ReleasePan", operations, DIR/"MotionPortPanClear.sc")
    export_one("ReleasePan")


def crown():
    ops = []
    tools = []
    # The shell intersects the grown sweep in the lower front wings.
    # Open the edge at the pad and retain the roof above the window.
    for sy, side in ((-1., "Right"), (1., "Left")):
        name = side + "RaisedCrownEdge"
        tools.append(name)
        depth = sorted((-9.*-sy, 17.2*-sy))
        ops += [
            cmd("sketch.create", name=name+"Profile", plane=dict(
                origin=[0.,sy*105.5,0.],x_dir=[1.,0.,0.],y_dir=[0.,0.,-sy])),
            cmd("sketch.rectangle.rounded",p0=[66.5,depth[0]],p1=[109.,depth[1]],radius=3.2),
            cmd("sketch.finish"),
            cmd("solid.extrude",body_name=name,distance=20.,operation="new"),
        ]
    ops.append(cmd("solid.combine",target="CrownWithTail",tools=tools,operation="cut"))
    make("ReleaseCrownTrim",ops,DIR/"SegmentPortCrownClear.sc")
    # The original lower door screw pad sits in the trimmed shoulder.
    # Carry it into the shell above the envelope and leave its pilot clear.
    jamb = [study.box("DoorJambSupport",[62.3,109.4,15.8],[71.5,112.6,22.]),
            cmd("solid.combine",target="CrownWithTail",
                tools=["CrownWithTail (1)","DoorJambSupport"],operation="join"),
            cmd("solid.remove",bodies=["CrownWithTail (2)"])]
    make("ReleaseCrown",jamb,DIR/"ReleaseCrownTrim.sc")
    export_one("ReleaseCrown")


if __name__ == "__main__":
    study.ENV["TINFOX_ASM_TAG"] = "mechanical_release"
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=("pan","crown"), nargs="?", default="pan")
    {"pan":pan,"crown":crown}[parser.parse_args().part]()
