import json
C=[]
def add(cmd, **p): C.append({"command":cmd,"params":p})
add("parameters.add", name="ks_y0", expression="knee_motor_face_y + 6.3 mm")
def tube(name, od, idia, base, h):
    add("solid.cylinder", diameter=od, height=h, base=base, axis="Y", operation="new", body_name=name, name=name+"_OD")
    add("solid.cylinder", diameter=idia, height=f"({h}) + 2 mm", base=[base[0], f"({base[1]}) - 1 mm", base[2]], axis="Y", operation="cut", targets=[name], name=name+"_ID")
tube("KneeAxleSleeve","12 mm","8.2 mm",[0,"cheek_in_y1","knee_z"],"cheek_out_y0 - cheek_in_y1")
tube("KneeSpacer","15 mm","12.2 mm",[0,"cheek_in_y1 + knee_shim + knee_brg_w","knee_z"],"cheek_out_y0 - knee_shim - knee_brg_w - (cheek_in_y1 + knee_shim + knee_brg_w)")
tube("PivotSleeveA","pivot_sleeve_od","4.2 mm",["crank_px","ks_y0","crank_pz"],"fork_seat_span")
tube("PivotSleeveB","pivot_sleeve_od","4.2 mm",["crank_px","ks_y0","knee_z + crank_pz"],"fork_seat_span")
B=["KneeAxleSleeve","KneeSpacer","PivotSleeveA","PivotSleeveB"]
add("material.assign", bodies=B, material="Aluminum")
add("appearance.assign", bodies=["KneeAxleSleeve","KneeSpacer"], color="#b8bcc0")
add("appearance.assign", bodies=["PivotSleeveA","PivotSleeveB"], color="#b8bcc0")
meta={"bodies":B,"mirror_y":True,"material":"6061 or steel tube, cut to length (Aluminum assigned)","process":"saw + face (cut stock)","setups":"Cut-to-length tube stock; no machining beyond sawing and facing. Lengths: axle sleeve 34 (y 54..88), spacer 16 (y 63..79), pivot sleeves 18.6 (y 63.7..82.3)."}
json.dump({"meta":meta,"commands":C}, open("parts/knee_stock.json","w"), indent=1)
