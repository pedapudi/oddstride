"""Open the existing split gland along the revised front-left oblique exit."""
from reliefs import cut_windows
from port_layout import DIR
from segment_check import installed_segments,station_samples
from segment_model import static_segments


def build():
    kin,_,_=installed_segments()
    segment=next(s for s in static_segments(kin,"anchors") if s.name=="FLComb2ToRollFanout")
    spec=[(segment.name,segment.leg,segment.diameter,station_samples(segment.sections))]
    source=DIR/"SegmentFLBottomGlandClear.sc"
    cut_windows({"FLBottomGland"},spec,"Anchor",radial_clearance=.42,
                references={"FLBottomGland":("ExtendedPan",source)})


if __name__=="__main__":
    build()
