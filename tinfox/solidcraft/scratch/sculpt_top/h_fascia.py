"""Sensor fascia, bezel and camera stand-ins (body frame, in place)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import C, P
from h_cradle import HEAD_IF
def fascia(stage="all", o=None):
    o = o or {}
    g = lambda k, d: o.get(k, d)
    c = list(HEAD_IF) + [
        P("fs_hw", "100 mm"), P("fs_hh", "35 mm"), P("fs_er", g("er", "24 mm")), P("fs_tc", g("tc", "20 mm")),
        P("fs_cv", g("cv", "10 mm")), P("fs_ch", g("ch", "8 mm")), P("fs_t", "3 mm"), P("fs_pr", g("pr", "4 mm")),
        P("fs_a", "(fs_hh^2 + fs_cv^2)/(2*fs_cv)"), P("fs_rh", "(fs_hw^2 + fs_ch^2)/(2*fs_ch)"),
        P("fs_ax", "hd_fx + fs_tc - fs_rh"), P("fs_tx", "hd_fx + fs_tc - fs_a"),
        P("fs_boss_d", "12 mm"), P("fs_ins_d", "5.6 mm"), P("fs_ins_h", "10 mm"),
        P("bz_hw", "89 mm"), P("bz_hh", "20 mm"), P("bz_r", "8 mm"), P("bz_t", "3 mm"), P("bz_gap", "0.2 mm"),
        P("wn_hw", "84 mm"), P("wn_hh", "16 mm"), P("wn_r", "6 mm"),
        P("cam_y", "60 mm"), P("cam_d", "22 mm"),
    ]
    def crowned(tag, inset, body, minor):
        # outline inset from the fascia outline, extruded forward, intersected with the crown torus
        cm = [C("sketch.create", plane="YZ", offset=f"hd_fx - 1 mm" if inset != "0 mm" else "hd_fx", name=f"{tag}Outline"),
              C("sketch.rectangle.rounded", p0=[f"-(fs_hw - {inset})", f"-(fs_hh - {inset})"],
                p1=[f"fs_hw - {inset}", f"fs_hh - {inset}"], radius=f"fs_er - {inset}"),
              C("sketch.finish"),
              C("solid.extrude", distance="fs_tc + 6 mm", operation="new", body_name=body, name=f"{tag}Block"),
              C("sketch.create", plane="XZ", name=f"{tag}Crown"),
              C("sketch.circle.center", center=["fs_tx", "0 mm"], radius=minor),
              C("sketch.finish"),
              C("solid.revolve", sketch=f"{tag}Crown", axis={"origin": ["fs_ax", 0, 0], "dir": [0, 0, 1]}, angle="40 deg",
                direction="symmetric", operation="intersect", targets=[body], name=f"{tag}CrownCut")]
        return cm
    c += crowned("Fs", "0 mm", "SensorFascia", "fs_a")
    c += [C("solid.fillet", edges=[[274.4 + 20 - 66.25 + 56.25, 0, 35]], radius="fs_pr", body="SensorFascia", name="FsPerimeterRound")]
    if stage == "outer": return c
    c += crowned("Cv", "fs_t", "FsCavity", "fs_a - fs_t")
    c += [C("solid.fillet", edges=[[274.4 + 20 - 66.25 + 53.13, 0, 32]], radius="fs_pr - fs_t", body="FsCavity", name="CvRound")]
    # screw bosses: taken out of the cavity, so they run from the back plane into the front wall
    for t, z in (("T", "hd_sz"), ("B", "-hd_sz")):
        c += [C("solid.cylinder", diameter="fs_boss_d", height="fs_tc + 8 mm", base=["hd_fx - 2 mm", 0, z], axis="X",
                operation="cut", targets=["FsCavity"], name=f"Boss{t}")]
    c += [C("solid.combine", target="SensorFascia", tools=["FsCavity"], operation="cut", name="Hollow")]
    if stage == "shell": return c
    # M4 heat-set insert holes from the back plane
    for t, z in (("T", "hd_sz"), ("B", "-hd_sz")):
        c += [C("solid.cylinder", diameter="fs_ins_d", height="fs_ins_h + 1 mm", base=["hd_fx - 1 mm", 0, z], axis="X",
                operation="cut", targets=["SensorFascia"], name=f"Insert{t}")]
    # sensor window through the front wall
    c += [C("sketch.create", plane="YZ", offset="hd_fx + 2 mm", name="WindowSketch"),
          C("sketch.rectangle.rounded", p0=["-wn_hw", "-wn_hh"], p1=["wn_hw", "wn_hh"], radius="wn_r"),
          C("sketch.finish"),
          C("solid.extrude", distance="fs_tc + 6 mm", operation="cut", targets=["SensorFascia"], name="Window")]
    # hip-bolt key ports: 5 mm along X at Y +-15, Z +-25 (key lines stay open with the fascia fitted)
    c += [C("solid.cylinder", diameter="5 mm", height="fs_tc + 6 mm", base=["hd_fx - 1 mm", "15 mm", "25 mm"], axis="X",
            operation="cut", targets=["SensorFascia"], name="KeyPort"),
          C("solid.pattern.rectangular", features=["KeyPort"], dir1=[0, -1, 0], count1=2, spacing1="30 mm",
            dir2=[0, 0, -1], count2=2, spacing2="50 mm", name="KeyPorts")]
    # bezel: 3 mm plate following the inside of the front wall, a rib back to the leg land
    c += [C("sketch.create", plane="YZ", offset="hd_fx + bz_gap", name="BezelSketch"),
          C("sketch.rectangle.rounded", p0=["-bz_hw", "-bz_hh"], p1=["bz_hw", "bz_hh"], radius="bz_r"),
          C("sketch.finish"),
          C("solid.extrude", distance="fs_tc + 6 mm", operation="new", body_name="SensorBezel", name="BezelBlock"),
          C("sketch.create", plane="XZ", name="BezelFront"),
          C("sketch.circle.center", center=["fs_tx", "0 mm"], radius="fs_a - fs_t - bz_gap"),
          C("sketch.finish"),
          C("solid.revolve", sketch="BezelFront", axis={"origin": ["fs_ax", 0, 0], "dir": [0, 0, 1]}, angle="40 deg",
            direction="symmetric", operation="intersect", targets=["SensorBezel"], name="BezelCrown"),
          C("sketch.create", plane="XZ", name="BezelBack"),
          C("sketch.circle.center", center=["fs_tx", "0 mm"], radius="fs_a - fs_t - bz_gap - bz_t"),
          C("sketch.finish"),
          C("solid.revolve", sketch="BezelBack", axis={"origin": ["fs_ax", 0, 0], "dir": [0, 0, 1]}, angle="40 deg",
            direction="symmetric", operation="cut", targets=["SensorBezel"], name="BezelBackCut"),
          C("solid.box", corner=["hd_fx + 0.1 mm", "-8 mm", "-bz_hh + 2 mm"], length="fs_tc - fs_t - bz_t - 2 mm",
            width="16 mm", height="2*bz_hh - 4 mm", operation="join", targets=["SensorBezel"], name="BezelRib")]
    for n, y, d in (("CamHoleL", "cam_y", "cam_d + 0.4 mm"), ("CamHoleR", "-cam_y", "cam_d + 0.4 mm"), ("CentreHole", "0 mm", "8.4 mm")):
        c += [C("solid.cylinder", diameter=d, height="fs_tc + 8 mm", base=["hd_fx - 1 mm", y, 0], axis="X",
                operation="cut", targets=["SensorBezel"], name=n)]
    # camera stand-ins, faces 2.3 mm behind the bezel front
    for b, y, d in (("CamL", "cam_y", "cam_d"), ("CamR", "-cam_y", "cam_d"), ("CamCentre", "0 mm", "8 mm")):
        c += [C("solid.cylinder", diameter=d, height=f"fs_ax + sqrt((fs_rh - fs_t - bz_gap)^2 - ({y})^2) - 2.3 mm - hd_fx - 2 mm",
                base=["hd_fx + 2 mm", y, 0], axis="X", operation="new", body_name=b, name=f"{b}Barrel")]
    c += [C("browser.visibility", visible=False, items=["FsOutline", "FsCrown", "CvOutline", "CvCrown", "WindowSketch",
                                                         "BezelSketch", "BezelFront", "BezelBack"]),
          C("material.assign", bodies=["SensorFascia", "SensorBezel"], material="PLA"),
          C("appearance.assign", bodies=["SensorFascia"], color="#e9e2d0"),
          C("appearance.assign", bodies=["SensorBezel"], color="#12201f"),
          C("appearance.assign", bodies=["CamL", "CamR", "CamCentre"], color="#111111")]
    return c
if __name__ == "__main__":
    import json
    from lab import run, measure, summ
    st = sys.argv[1]
    ok, out, dt, r = run(fascia(st), save=f"h_fs_{st}.sc", name=f"h_fs_{st}")
    if ok:
        print(json.dumps(summ(measure(f"h_fs_{st}.sc"))))
        print([(t['command'], round(t['ms'])) for t in out.get('timings', []) if t['ms'] > 30], out.get('total_ms'))
