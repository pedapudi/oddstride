"""Straight-brake pack support fingers for a skin-off load path."""
from dfma_body import FORMED, bridge
from study import HERE, box, build, cmd, paint


def build_support():
    p = bridge()
    for side in (-1, 1):
        lo, hi = sorted((side * (54.2 - 23.5), side * (54.2 + 23.5)))
        finger = f"RailSupport{side:+d}"
        # The 0.25 mm overlap joins the new flat stays into the same
        # laser blank. The rolled-up capture tab depends on the pack.
        p += [box(finger, [-82.25, lo, 44.05], [-62.85, hi, 47.225]),
              cmd("solid.combine", target="BrakePackBridge",
                  tools=[finger], operation="join")]
    build("HarnessPackBridge", p + paint("BrakePackBridge", FORMED))
    c = []
    for side in (-1, 1):
        lo, hi = sorted((side * 30.3, side * 78.1))
        c.append(box("ClearanceForBridgeStay", [-82.5, lo, 43.8],
                     [-62.6, hi, 48.], "cut", "CrownWithTail"))
    build("HarnessUpperBridgeClearance", c, HERE/"DfmaUpper.sc")


if __name__ == "__main__":
    build_support()
