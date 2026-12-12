"""Open the printed front raceways around the installed fixed runs."""
from segment_check import installed_segments, station_samples
from segment_model import static_segments
from reliefs import cut_windows
from port_layout import DIR


def build():
    kin,_,_=installed_segments()
    routes={"Comb1ToComb2","Comb2ToRollFixed","Comb2ToRollFanout"}
    runs=[(s.name,s.leg,s.diameter,station_samples(s.sections))
          for s in static_segments(kin) if s.leg.startswith("F") and s.name[2:] in routes]
    cut_windows({"PortPan"},runs,"Motion",
                ("SegmentMachinedPan",DIR/"SegmentPortPanClear.sc"),radial_clearance=.38)


if __name__=="__main__":
    build()
