"""Build the shared carrier and a variant with a local lane relief, as STLs for the section check.
Relief: a second turn about the pitch axis, outboard of local y = ca_lane_y0, to radius ca_lane_r.
ca_lane_r = lane centre (cup_r_out + 2 mm rule + D/2 + 0.1 chord) + D/2 + 2 mm rule + 0.1 chord."""
import json,sys,pathlib
sys.path.insert(0,'.')
import build
ROOT=pathlib.Path('.').resolve()
out=ROOT/'scratch/delegate/harness-opus/work/carrier'
src=json.loads((ROOT/'parts/chassis_d_carrier.json').read_text())
cmds=src['commands']
i=next(k for k,c in enumerate(cmds) if c['params'].get('name')=='NeckBlend')
relief=[
 {"command":"parameters.add","params":{"name":"ca_lane_d","expression":"5.67 mm"}},
 {"command":"parameters.add","params":{"name":"ca_lane_c","expression":"cup_r_out + 2 mm + ca_lane_d/2 + 0.1 mm"}},
 {"command":"parameters.add","params":{"name":"ca_lane_r","expression":"ca_lane_c + ca_lane_d/2 + 2 mm + 0.1 mm"}},
 {"command":"parameters.add","params":{"name":"ca_lane_y0","expression":"17 mm"}},
 {"command":"sketch.create","params":{"plane":"XY","name":"LaneReliefSk"}},
 {"command":"sketch.line","params":{"points":[[0,"ca_lane_y0"],["-ca_lane_r","ca_lane_y0"],["-ca_lane_r","cup_flange_t + 40 mm"],[0,"cup_flange_t + 40 mm"]],"closed":True}},
 {"command":"sketch.finish","params":{}},
 {"command":"solid.revolve","params":{"sketch":"LaneReliefSk","axis":"Y","operation":"cut","targets":["Carrier"],"name":"LaneRelief"}}]
for name,c in (('carrier_shared',cmds),('carrier_lane',cmds[:i+1]+relief+cmds[i+1:])):
    r,dt=build.run_script(build.shared_params()+c,outs=[out/f'{name}.stl',out/f'{name}.step'])
    print(name,r.returncode,round(dt,1),r.stderr[-800:])
