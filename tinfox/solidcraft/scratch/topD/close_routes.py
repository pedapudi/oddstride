"""Harness sections through the underside of the front roll bearings."""
from harness_crossings import (Crossing, crossings, outward_bow, pitch_clock_axis,
                               roll_clock_axis)
from study import HERE
from working_harness import LEGS

FRONT_PITCH_CLOCK = 57.5

def routed_crossings(kin, q, transforms):
    for cable in crossings(kin, q, transforms):
        if cable.leg[0] == "R":
            yield cable
            continue
        if cable.joint == "pitch":
            # The 78 mm span clears the inner thigh while meeting the
            # moving bend envelope. The longer radial-terminal study
            # would put the outer two lanes through the inner thigh.
            # Bring the entrance toward the roll anchor. At the saved
            # 30° pitch the rotating guide lies on the motor's lower
            # rear-port radial plane (57.5 + 32.5 = 90 degrees).
            i=("KneePositive","KneeReturn","CAN").index(cable.name.split("Pitch")[1])
            u=kin.J[cable.leg+"_hip"]
            arc=outward_bow(pitch_clock_axis(cable.leg),23.5+3.2*i,78.,51.,
                            FRONT_PITCH_CLOCK,q[cable.leg][1]+2.5,82.5)[0]
            yield Crossing(cable.name,cable.leg,cable.joint,cable.diameter,
                           (arc.transformed(transforms[u["a"]]),))
            continue
        # The bottom lead gate lies beyond |Y|=30 and below Z=-34.
        # The centre of the long bow crosses that gate at the front
        # frame. The inboard turn occurs beyond the housing ear.
        i = ("HipPositive", "HipReturn", "KneePositive",
             "KneeReturn", "CAN").index(cable.name.split("Roll")[1])
        _, side = LEGS[cable.leg]
        travel = q[cable.leg][0] * side
        radius = 53.5
        first = 116. + i * 4.7
        span = 85.
        arc = outward_bow(roll_clock_axis(cable.leg), first,
                          span, radius, -94., travel - 11., 73.)
        yield Crossing(cable.name, cable.leg, cable.joint, cable.diameter, arc)


if __name__ == "__main__":
    import sys
    from harness_clearance import sweep

    small = len(sys.argv) > 1 and sys.argv[1] == "extremes"
    final=HERE/"CloseInstalled.sc"
    wide = "wide" in sys.argv
    sweep(crossing_factory=routed_crossings, tag="CloseFinal" if wide else "Close",
          source=final if final.exists() else None,
          pose_filter=(lambda index: not isinstance(index, int)) if small else None,
          capture=8. if wide else 3.5,
          destination=HERE / ("CloseFinalSweep.json" if wide else
                              "CloseExtremes.json" if small else "CloseHarnessSweep.json"))
