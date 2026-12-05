"""Cradle command list (body frame, in place)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sculpt_top"))
from lab import C, P
HEAD_IF = [P("hd_h", "63 mm"), P("hd_lx", "165 mm"), P("hd_lz", "100 mm + hd_h"),   # ONE-COVER: hd_h raises the lidar seat, cone top and arm start with the cover (fascia stays at the hips)
            P("hd_fx", "hip_px + 52.5 mm"), P("hd_sz", "28 mm")]
def U(n, e): return P(n, e, unit="")
def cradle(stage="all", o=None):
    o = o or {}
    g = lambda k, d: o.get(k, d)
    c = list(HEAD_IF) + [
        P("hd_foot_x0", "146 mm"), P("hd_foot_t", "9.2 mm"),
        P("hd_ring_ro", "48 mm"), P("hd_ring_ri", "33 mm"), P("hd_lh_r", "41 mm"),
        P("hd_pb", "pad_z1 + hd_foot_t"), P("hd_pr0", g("pr0", "37 mm")), P("hd_ptz", "96 mm + hd_h"), P("hd_ptr", "2 mm"),
        P("hd_root_x", "160 mm"), P("hd_root_y", "28 mm"), P("hd_cb_d", "8.5 mm"), P("hd_cb_depth", "4.4 mm"),
        P("hd_ax0", "hd_lx + 20 mm"), P("hd_az", g("az", "76.5 mm") + " + hd_h"), P("hd_aa", g("aa", "12 deg")), P("hd_r2", g("r2", "34 mm")),
        P("hd_vx", "hd_fx - 6 mm"), P("hd_lb", "-37 mm"), P("hd_blend", "5.5 mm"), P("hd_endr", "3 mm"),
        P("hd_seat", "12 mm"), P("hd_m3seat", "95 mm + hd_h"), P("hd_cable_y", "16 mm"), P("hd_cable_z", "66 mm"), P("hd_floor_t", "4 mm"),
        P("hd_ex", "hd_vx - hd_r2*(1 - sin(hd_aa))"), P("hd_ez", "hd_az - (hd_ex - hd_ax0)*tan(hd_aa)"),
        P("hd_s1x", g("s1x", "hd_ax0 + 40 mm")), P("hd_s2z", g("s2z", "18 mm")),
        P("hd_aw0", g("aw0", "34 mm")), P("hd_ah0", g("ah0", "21 mm")), P("hd_ar0", g("ar0", "18 mm")),
        P("hd_aw1", g("aw1", "18 mm")), P("hd_ah1", g("ah1", "12.5 mm")), P("hd_ar1", g("ar1", "10 mm")),
        P("hd_aw2", g("aw2", "11 mm")), P("hd_ah2", g("ah2", "8.5 mm")), P("hd_ar2", g("ar2", "6 mm")),
        P("hd_aw3", g("aw3", "10 mm")), P("hd_ah3", g("ah3", "8 mm")), P("hd_ar3", g("ar3", "5.5 mm")),
    ]
    # 1 root foot: disc under the pedestal, trimmed to the frame pad X hd_foot_x0 .. pad_x1
    c += [C("solid.cylinder", radius="hd_pr0", height="hd_foot_t", base=["hd_lx", 0, "pad_z1"], axis="Z",
            operation="new", body_name="HeadCradle", name="RootFoot"),
          C("solid.box", corner=["hd_lx - hd_pr0 - 1 mm", "-hd_pr0 - 1 mm", "pad_z1 - 1 mm"],
            length="hd_foot_x0 - hd_lx + hd_pr0 + 1 mm", width="2*hd_pr0 + 2 mm", height="hd_pb - pad_z1 + 1 mm",
            operation="cut", targets=["HeadCradle"], name="FootTrimRear"),
          C("solid.box", corner=["pad_x1", "-hd_pr0 - 1 mm", "pad_z1 - 1 mm"], length="hd_pr0",
            width="2*hd_pr0 + 2 mm", height="hd_pb - pad_z1 + 1 mm", operation="cut", targets=["HeadCradle"], name="FootTrimFront")]
    # 2 lidar pedestal: truncated cone revolve about the lidar axis (XZ sketch: y = -Z)
    c += [C("sketch.create", plane="XZ", name="PedestalProfile"),
          C("sketch.line", points=[["hd_lx", "-hd_pb"], ["hd_lx + hd_pr0", "-hd_pb"], ["hd_lx + hd_ring_ro", "-hd_ptz"]]),
          C("sketch.line", points=["l2.end", ["hd_lx + hd_ring_ro", "-(hd_lz - hd_ptr)"]]),
          C("sketch.arc.center_point", center=["hd_lx + hd_ring_ro - hd_ptr", "-(hd_lz - hd_ptr)"], start="l3.end",
            end=["hd_lx + hd_ring_ro - hd_ptr", "-hd_lz"], clockwise=True),
          C("sketch.line", points=["a1.end", ["hd_lx", "-hd_lz"], "l1.start"]),
          C("sketch.finish"),
          C("solid.revolve", sketch="PedestalProfile", axis={"origin": ["hd_lx", 0, 0], "dir": [0, 0, 1]},
            operation="join", targets=["HeadCradle"], name="Pedestal")]
    # R3 inside corners where the trimmed foot meets the cone underside (cutter along -Z / +-X)
    c += [C("solid.fillet", edges=[[146, 0, 52], [175.5, 0, 52]], radius="3 mm", body="HeadCradle", name="FootCornerR3")]
    if stage == "base": return c
    # 3 arm: loft of four rounded-rectangle sections along a tangent centerline (descending run,
    #   arc, drop): grows out of the pedestal front, tapers early, slim drop leg
    c += [C("sketch.create", plane="XZ", name="ArmPath"),
          C("sketch.line", points=[["hd_ax0", "-hd_az"], ["hd_ex", "-hd_ez"]]),
          C("sketch.arc.center_point", center=["hd_vx - hd_r2", "-(hd_ez - hd_r2*cos(hd_aa))"], start="l1.end",
            end=["hd_vx", "-(hd_ez - hd_r2*cos(hd_aa))"], clockwise=False),
          C("sketch.line", points=["a1.end", ["hd_vx", "-hd_lb"]]),
          C("sketch.finish")]
    # section planes square to the centerline: S0, S1 on the run (tilted), S2, S3 on the drop (XY)
    def tilted(name, x, zc, hw, hh, r):
        # plane through (x, 0, z(x)) with x_dir = Y, y_dir = up-normal of the run line
        return [C("sketch.create", plane={"origin": [x, 0, zc], "x_dir": [0, 1, 0], "y_dir": [0.207912, 0, 0.978148]}, name=name),
                C("sketch.rectangle.rounded", p0=[f"-{hw}", f"-{hh}"], p1=[hw, hh], radius=r), C("sketch.finish")]
    c += tilted("ArmS0", "hd_ax0", "hd_az", "hd_aw0", "hd_ah0", "hd_ar0")
    c += tilted("ArmS1", "hd_s1x", "hd_az - (hd_s1x - hd_ax0)*tan(hd_aa)", "hd_aw1", "hd_ah1", "hd_ar1")
    for n, z, w, h, r in (("ArmS2", "hd_s2z", "hd_aw2", "hd_ah2", "hd_ar2"), ("ArmS3", "hd_lb", "hd_aw3", "hd_ah3", "hd_ar3")):
        c += [C("sketch.create", plane="XY", offset=z, name=n),
              C("sketch.rectangle.rounded", p0=[f"hd_vx - {h}", f"-{w}"], p1=[f"hd_vx + {h}", w], radius=r), C("sketch.finish")]
    c += [C("solid.loft", sections=[{"sketch": n} for n in ("ArmS0", "ArmS1", "ArmS2", "ArmS3")],
            centerline={"sketch": "ArmPath", "curves": ["l1", "a1", "l2"]}, operation="join", targets=["HeadCradle"], name="Arm")]
    # 4 seat bore down to the foot (root screw keys, lidar cable): also clears the arm's start inside it
    c += [C("solid.cylinder", radius="hd_ring_ri", height="hd_lz - pad_z1 - hd_foot_t + 1 mm",
            base=["hd_lx", 0, "pad_z1 + hd_foot_t"], axis="Z", operation="cut", targets=["HeadCradle"], name="SeatBore")]
    # floor: ties the root foot into the whole cone wall (the bore alone left two 4 mm crescents)
    c += [C("solid.cylinder", radius="hd_ring_ri + 0.5 mm", height="hd_floor_t", base=["hd_lx", 0, "pad_z1 + hd_foot_t - 0.01 mm"],
            axis="Z", operation="join", targets=["HeadCradle"], name="BoreFloor"),
          C("solid.fillet", edges=[[132, 0, 56]], radius="3 mm",
            body="HeadCradle", name="FloorCornerR3")]
    if stage == "arm": return c
    # 5 blend the arm into the pedestal (R6 is the largest that builds; picked at the top of the junction)
    c += [C("solid.fillet", edges=[[211.4, 5.5, 126.6]], radius="hd_blend", body="HeadCradle", name="ArmBlend")]
    # 7 round the drop leg's lower end
    c += [C("solid.fillet", edges=[[268.4 if True else 0, 10, -37]], radius="hd_endr", body="HeadCradle", name="LegEndRound")]
    # 6 flat land for the fascia
    c += [C("solid.box", corner=["hd_fx", "-40 mm", "hd_lb - 10 mm"], length="30 mm", width="80 mm",
            height="hd_az + 20 mm - hd_lb", operation="cut", targets=["HeadCradle"], name="FasciaLand")]
    if stage == "shape": return c
    # 8 root screws: M4 clearance + 8.5 x 4.4 counterbore from +Z (key through the seat bore)
    c += [C("solid.cylinder", diameter="m4_clear", height="hd_foot_t + 2 mm", base=["hd_root_x", "hd_root_y", "pad_z1 - 1 mm"],
            axis="Z", operation="cut", targets=["HeadCradle"], name="RootHole"),
          C("solid.cylinder", diameter="hd_cb_d", height="hd_cb_depth + hd_floor_t + 1 mm",
            base=["hd_root_x", "hd_root_y", "pad_z1 + hd_foot_t - hd_cb_depth"], axis="Z", operation="cut",
            targets=["HeadCradle"], name="RootCbore"),
          C("solid.pattern.rectangular", features=["RootHole", "RootCbore"], dir1=[0, -1, 0], count1=2,
            spacing1="2*hd_root_y", name="RootHoles")]
    # 9 lidar: 4 x M3 x 10 from below: 3.4 through the seat, 6.5 key/head pocket open downward
    c += [C("solid.cylinder", diameter="m3_clear", height="hd_lz - hd_m3seat + 1 mm",
            base=["hd_lx + hd_lh_r*cos(45 deg)", "hd_lh_r*sin(45 deg)", "hd_m3seat"], axis="Z",
            operation="cut", targets=["HeadCradle"], name="LidarHole"),
          C("solid.cylinder", diameter="6.5 mm", height="hd_m3seat - pad_z1",
            base=["hd_lx + hd_lh_r*cos(45 deg)", "hd_lh_r*sin(45 deg)", "pad_z1"], axis="Z",
            operation="cut", targets=["HeadCradle"], name="LidarPocket"),
          C("solid.pattern.circular", features=["LidarHole", "LidarPocket"],
            axis={"origin": ["hd_lx", 0, 0], "dir": [0, 0, 1]}, count=4, name="LidarHoles")]
    # 10 fascia: 2 x M4 x 20 from the leg back into heat-set inserts in the fascia bosses
    for t, z in (("T", "hd_sz"), ("B", "-hd_sz")):
        c += [C("solid.cylinder", diameter="m4_clear", height="40 mm", base=["hd_fx - 39 mm", 0, z], axis="X",
                operation="cut", targets=["HeadCradle"], name=f"FasciaHole{t}"),
              C("solid.cylinder", diameter="hd_cb_d", height="28 mm", base=["hd_fx - hd_seat - 28 mm", 0, z], axis="X",
                operation="cut", targets=["HeadCradle"], name=f"FasciaCbore{t}")]
    # 11 lidar cable port through the rear of the pedestal into the bore
    c += [C("solid.cylinder", diameter="14 mm", height="25 mm", base=["hd_lx - hd_ring_ro - 5 mm", "hd_cable_y", "hd_cable_z"],
            axis="X", operation="cut", targets=["HeadCradle"], name="CablePort")]
    c += [C("browser.visibility", visible=False, items=["PedestalProfile", "ArmPath", "ArmS0", "ArmS1", "ArmS2", "ArmS3"]),
          C("material.assign", bodies=["HeadCradle"], material="PLA"),
          C("appearance.assign", bodies=["HeadCradle"], color="#e9e2d0")]
    return c
